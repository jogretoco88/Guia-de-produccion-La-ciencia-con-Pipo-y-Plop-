"""Motor de vectorizacion por piezas anatomicas (Pipo y Plop)."""
import numpy as np, cv2, subprocess, os, re, base64, io, json, tempfile
from scipy import ndimage as ndi
from skimage.segmentation import watershed
from PIL import Image

TMP = tempfile.mkdtemp()

# ---------------------------------------------------------------- basicos
def load(p):
    return np.array(Image.open(p).convert('RGB'))

def lum(img):
    f = img.astype(np.float32)
    return 0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]

def silhouette(img):
    mn = img.min(2).astype(int); mx = img.max(2).astype(int)
    white = (mn > 226) & ((mx - mn) < 28)
    lab, n = ndi.label(white)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    S = ~np.isin(lab, list(border))
    S = ndi.binary_opening(S, iterations=2)
    lab2, n2 = ndi.label(S)
    sizes = ndi.sum(S, lab2, range(1, n2 + 1))
    S = np.isin(lab2, [i + 1 for i, s in enumerate(sizes) if s > 3000])
    return ndi.binary_fill_holes(S)

def disk(shape, cx, cy, r):
    m = np.zeros(shape, np.uint8); cv2.circle(m, (int(cx), int(cy)), int(r), 1, -1); return m > 0

def poly(shape, pts):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m > 0

def ellipse(shape, cx, cy, ax, ay, ang=0):
    m = np.zeros(shape, np.uint8)
    cv2.ellipse(m, (int(cx), int(cy)), (int(ax), int(ay)), ang, 0, 360, 1, -1); return m > 0

def dil(m, r):
    if r <= 0: return m
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    return cv2.dilate(m.astype(np.uint8), k) > 0

def ero(m, r):
    if r <= 0: return m
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    return cv2.erode(m.astype(np.uint8), k) > 0

def bbox(m, pad=0, shape=None):
    ys, xs = np.where(m)
    if len(xs) == 0: return None
    H, W = shape if shape else m.shape
    return (max(0, xs.min() - pad), max(0, ys.min() - pad), min(W, xs.max() + 1 + pad), min(H, ys.max() + 1 + pad))

def largest(m):
    lab, n = ndi.label(m)
    if n == 0: return m
    s = ndi.sum(m, lab, range(1, n + 1)); return lab == (np.argmax(s) + 1)

def smooth_mask(m, s=1.5):
    if s <= 0: return m
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s) > 0.5

def gblur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)

def fill(img, known, region, sig=(1.5, 3, 6, 12, 24, 48, 96, 192)):
    """Relleno por convolucion normalizada multiescala (push-pull)."""
    out = img.astype(np.float32).copy()
    done = known.copy()
    kf = known.astype(np.float32)
    v = img.astype(np.float32) * kf[..., None]
    if kf.sum() == 0:
        return out
    mean = v.reshape(-1, 3).sum(0) / kf.sum()
    for s in sig:
        if not (region & ~done).any(): break
        w = gblur(kf, s); vv = gblur(v, s)
        est = vv / np.maximum(w, 1e-6)[..., None]
        m = region & ~done & (w > 2e-3)
        out[m] = est[m]; done |= m
    rest = region & ~done
    out[rest] = mean
    return out

# ---------------------------------------------------------------- potrace
_num = re.compile(r'[MmLlCcZz]|-?\d+(?:\.\d+)?')

def trace(mask, turd=12, alpha=1.0, opt=0.35):
    bb = bbox(mask, 3)
    if bb is None: return ''
    x0, y0, x1, y1 = bb
    sub = mask[y0:y1, x0:x1]
    h, w = sub.shape
    pbm = os.path.join(TMP, 't.pbm'); svg = os.path.join(TMP, 't.svg')
    Image.fromarray(np.where(sub, 0, 255).astype(np.uint8)).convert('1').save(pbm)
    subprocess.run(['potrace', pbm, '-s', '-o', svg, '-t', str(turd), '-a', str(alpha), '-O', str(opt), '-u', '10', '--flat'], check=True)
    txt = open(svg).read()
    mt = re.search(r'translate\(([-\d.]+),([-\d.]+)\) scale\(([-\d.]+),([-\d.]+)\)', txt)
    tx, ty, sx, sy = map(float, mt.groups())
    out = []
    for d in re.findall(r' d="([^"]+)"', txt):
        toks = _num.findall(d); i = 0; cmd = None; cx = cy = 0.0; stx = sty = 0.0
        def P(x, y):
            return f'{x * sx + tx + x0:.1f} {y * sy + ty + y0:.1f}'
        while i < len(toks):
            t = toks[i]
            if t in 'MmLlCcZz':
                cmd = t; i += 1
                if t in 'Zz':
                    out.append('Z'); cx, cy = stx, sty
                continue
            if cmd in 'Mm':
                x, y = float(toks[i]), float(toks[i + 1]); i += 2
                if cmd == 'm': x += cx; y += cy
                cx, cy = x, y; stx, sty = x, y; out.append('M' + P(x, y))
                cmd = 'l' if cmd == 'm' else 'L'
            elif cmd in 'Ll':
                x, y = float(toks[i]), float(toks[i + 1]); i += 2
                if cmd == 'l': x += cx; y += cy
                cx, cy = x, y; out.append('L' + P(x, y))
            elif cmd in 'Cc':
                v = list(map(float, toks[i:i + 6])); i += 6
                if cmd == 'c':
                    v = [v[0] + cx, v[1] + cy, v[2] + cx, v[3] + cy, v[4] + cx, v[5] + cy]
                cx, cy = v[4], v[5]
                out.append('C' + P(v[0], v[1]) + ' ' + P(v[2], v[3]) + ' ' + P(v[4], v[5]))
            else:
                i += 1
    return ''.join(out)

def hexc(c):
    c = np.clip(np.round(c), 0, 255).astype(int); return '#%02x%02x%02x' % tuple(c)

def png_b64(arr, mode):
    b = io.BytesIO(); Image.fromarray(arr, mode).save(b, 'PNG', optimize=True)
    return base64.b64encode(b.getvalue()).decode()

def node_count(d):
    return len(re.findall(r'[MLC]', d))
