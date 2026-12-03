"""Animacion corta en bucle: Pipo saluda, Plop le responde; respiracion, cabeza, mirada, orejas/antenas.
Uso (tras segment.py y build.py de ambos): python3 anim.py <dir_salida> [fps] [segundos] [ancho_render]
       python3 anim.py --test <png>   (pose extrema del saludo, para revisar)"""
import sys, os, time, subprocess, multiprocessing as mp, numpy as np
from PIL import Image, ImageDraw, ImageFilter
import pickle
import build as B
from engine import TMP
from finalize import chain_mats, render

TWO = 2 * np.pi
FR = os.path.join(TMP, 'anim_frames')

def load(which):
    """Personaje ya construido (necesita <which>_seg.pkl y <which>_build.pkl en la carpeta actual)."""
    c = B.Char(which); c.out = pickle.load(open(f'{which}_build.pkl', 'rb'))['out']; return c

def ease(x):          # 0 -> 1 -> 0 en [0,1)
    return 0.5 - 0.5 * np.cos(TWO * x)

def plateau(x):       # subida, meseta y bajada suaves
    e = np.clip(1.7 * ease(x) - 0.35, 0, 1)
    return e * e * (3 - 2 * e)

def local(which, t, c, force_env=None):
    """t en [0,1). Pipo saluda en la mitad del bucle; Plop al principio/final (alternan)."""
    L = {}
    me = 0.0 if which == 'pipo' else 0.5
    env = plateau((t + me) % 1) if force_env is None else force_env          # mi saludo
    oth = plateau((t + 0.5 - me) % 1) if force_env is None else 0.0           # saludo del otro
    W = 'D' if which == 'pipo' else 'I'                                       # brazo que saluda (hacia fuera del cuadro)
    look = 1 if which == 'pipo' else -1                                       # Pipo a la izquierda mira a la derecha
    for s, sg in (('D', 1), ('I', -1)):
        idle = np.sin(TWO * t + (0 if s == 'D' else np.pi))
        if s == W:
            wv = np.sin(TWO * 6 * t)
            L[f'brazo_superior_{s}'] = (sg * (3 * idle * (1 - env) + 52 * env),)
            L[f'antebrazo_{s}'] = (sg * (48 * env + 16 * env * wv),)
            L[f'mano_{s}'] = (sg * (10 * env * np.sin(TWO * 6 * t - 0.9)),)
            L[f'pulgar_{s}'] = (sg * 10 * env,)
            for i, a in zip((1, 2, 3), (-6, 0, 7)):
                L[f'dedo_{i}_{s}'] = (sg * a * env,)
        else:
            L[f'brazo_superior_{s}'] = (sg * (3 * idle - 4 * oth),)
            L[f'antebrazo_{s}'] = (sg * (-4 * idle - 6 * oth),)
            L[f'mano_{s}'] = (sg * (-3 * np.sin(TWO * t + 0.8)),)
    # cabeza: leve balanceo + se inclina hacia el que saluda
    L['cabeza'] = (2.5 * np.sin(TWO * t) - look * 4 * oth + look * 3 * env,)
    # mirada: hacia el otro cuando saluda, y un poco hacia el publico cuando saluda uno mismo
    for p in ('pupila_D', 'pupila_I'):
        L[p] = (0, look * (13 * oth - 4 * env) + 3 * np.sin(TWO * 2 * t), -3 * env + 2 * np.sin(TWO * t + 1))
    for nm in c.z:
        if nm.startswith('antena') or nm.startswith('oreja'):
            sd = 1 if nm.endswith('D') else -1
            L[nm] = (sd * (6 * np.sin(TWO * 2 * t - 0.6) + 6 * env),)
    if 'pajarita_nudo' in c.parts:
        L['pajarita_nudo'] = (3 * np.sin(TWO * 2 * t),)
    if 'pajarita_lazo_D' in c.parts:
        L['pajarita_lazo_D'] = (2 * np.sin(TWO * 2 * t - 0.5),)
        L['pajarita_lazo_I'] = (-2 * np.sin(TWO * 2 * t - 0.5),)
    return L

def frame(c, which, t, png, w, force_env=None):
    svg = png[:-4] + '.svg'
    c.layers_svg(svg, transforms=chain_mats(c, local(which, t, c, force_env)))
    render(svg, png, w=w)
    os.remove(svg)

_C = {}
def _init():
    for k in ('pipo', 'plop'): _C[k] = load(k)

def _work(job):
    k, i, n, w = job
    png = os.path.join(FR, f'{k}_{i:04d}.png')
    frame(_C[k], k, i / n, png, w)
    return png

def main(out, fps=24, sec=6, w=900):
    os.makedirs(FR, exist_ok=True); os.makedirs(out, exist_ok=True)
    n = int(fps * sec); t0 = time.time()
    chars = ('pipo', 'plop')
    jobs = [(k, i, n, w) for i in range(n) for k in chars]
    with mp.Pool(4, initializer=_init) as pool:
        for d, _ in enumerate(pool.imap_unordered(_work, jobs)):
            if d % 20 == 0: print(f'fotograma {d}/{len(jobs)}  {time.time() - t0:.0f}s', flush=True)
    # recorte comun por personaje (union de todas las cajas) y composicion
    boxes = {}
    for k in chars:
        bb = None
        for i in range(n):
            b = Image.open(os.path.join(FR, f'{k}_{i:04d}.png')).getbbox()
            bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
        boxes[k] = bb
    pad = 30; gap = 40
    sz = {k: (b[2] - b[0], b[3] - b[1]) for k, b in boxes.items()}
    H = max(s[1] for s in sz.values()) + 2 * pad + 20
    Wt = sz['pipo'][0] + sz['plop'][0] + 2 * pad + gap
    Wt += Wt % 2; H += H % 2
    bg = Image.new('RGB', (Wt, H), (247, 242, 230))
    g = Image.new('L', (1, H)); g.putdata([int(255 * (y / H) ** 1.5) for y in range(H)])
    bg = Image.composite(Image.new('RGB', (Wt, H), (233, 224, 205)), bg, g.resize((Wt, H)))
    xs = {'pipo': pad, 'plop': pad + sz['pipo'][0] + gap}
    for k in chars:  # sombra en el suelo
        sh = Image.new('L', (Wt, H), 0); d = ImageDraw.Draw(sh)
        cx = xs[k] + sz[k][0] / 2; fy = H - pad - 20 - (max(s[1] for s in sz.values()) - sz[k][1]) * 0 + 10
        d.ellipse((cx - sz[k][0] * 0.33, fy - 14, cx + sz[k][0] * 0.33, fy + 14), fill=90)
        bg = Image.composite(Image.new('RGB', (Wt, H), (170, 155, 130)), bg, sh.filter(ImageFilter.GaussianBlur(12)))
    for i in range(n):
        fr = bg.copy().convert('RGBA')
        for k in chars:
            im = Image.open(os.path.join(FR, f'{k}_{i:04d}.png')).convert('RGBA').crop(boxes[k])
            y = H - pad - 10 - sz[k][1]   # pies sobre la misma linea de suelo
            fr.alpha_composite(im, (xs[k], y))
        fr.convert('RGB').save(os.path.join(FR, f'comp_{i:04d}.png'))
    mp4 = os.path.join(out, 'Pipo_y_Plop_animacion.mp4'); gif = os.path.join(out, 'Pipo_y_Plop_animacion.gif')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(FR, 'comp_%04d.png'),
                    '-filter_complex', '[0]loop=1:size=%d,setpts=N/FRAME_RATE/TB' % n,
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', mp4], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(FR, 'comp_%04d.png'),
                    '-vf', 'fps=12,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=200[p];[b][p]paletteuse=dither=sierra2_4a',
                    '-loop', '0', gif], check=True)
    Image.open(os.path.join(FR, f'comp_{n // 4:04d}.png')).save(os.path.join(out, 'Pipo_y_Plop_animacion_fotograma.png'))
    print('ok', mp4, gif, f'{time.time() - t0:.0f}s', flush=True)

if __name__ == '__main__':
    if sys.argv[1] == '--test':
        png = sys.argv[2]; t0 = time.time()
        ims = []
        for k in ('pipo', 'plop'):
            c = load(k)
            for e, t in ((1.0, 0.0), (1.0, 1 / 24)):
                frame(c, k, t, png, 700, force_env=e); ims.append(Image.open(png).convert('RGBA').copy())
        o = Image.new('RGBA', (sum(i.width for i in ims), max(i.height for i in ims)), 'white')
        x = 0
        for i in ims: o.alpha_composite(i, (x, 0)); x += i.width
        o.convert('RGB').save(png); print(f'{time.time() - t0:.1f}s para 4 fotogramas')
    else:
        a = sys.argv[1:]
        main(a[0], *(float(v) if '.' in v else int(v) for v in a[1:]))
