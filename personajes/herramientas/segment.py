import sys, pickle, numpy as np, cv2
from skimage.morphology import skeletonize, convex_hull_image
from engine import *
import specs

def line_through(p, axis, hl):
    ax = np.array(axis, float); ax /= np.linalg.norm(ax)
    n = np.array([-ax[1], ax[0]]); p = np.array(p, float)
    return [tuple((p - n * hl).astype(int)), tuple((p + n * hl).astype(int))]

def fit_robust(pts):
    pts = pts.reshape(-1, 1, 2).astype(np.int32)
    el = cv2.fitEllipse(pts)
    for _ in range(3):
        (cx, cy), (MA, ma), ang = el
        t = np.deg2rad(ang); c, s_ = np.cos(t), np.sin(t)
        q = pts.reshape(-1, 2).astype(float) - (cx, cy)
        u = q[:, 0] * c + q[:, 1] * s_; v = -q[:, 0] * s_ + q[:, 1] * c
        d = np.abs(np.sqrt((u / (MA / 2)) ** 2 + (v / (ma / 2)) ** 2) - 1)
        keep = d <= np.quantile(d, 0.75)
        if keep.sum() < 20: break
        pts = pts[keep]; el = cv2.fitEllipse(pts)
    return el

def fit_lower(m, frac=0.28):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea).reshape(-1, 2)
    y0, y1 = c[:, 1].min(), c[:, 1].max()
    return fit_robust(c[c[:, 1] > y0 + frac * (y1 - y0)])

def ell_mask(sh, el):
    m = np.zeros(sh, np.uint8); cv2.ellipse(m, el, 1, -1); return m > 0

def segment(spec):
    img = load(spec['src']); H, W = img.shape[:2]; sh = (H, W)
    S = silhouette(img); Lm = lum(img)
    dark = (Lm < 88) & S
    solid = cv2.morphologyEx(((Lm < 30) & S).astype(np.uint8), cv2.MORPH_OPEN,
                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))) > 0  # negro puro = pupilas
    L = dark & ~solid
    lab, n = ndi.label(L); sz = ndi.sum(L, lab, range(1, n + 1))
    L = np.isin(lab, [i + 1 for i, s in enumerate(sz) if s >= 20])
    dt = ndi.distance_transform_edt(L); sk = skeletonize(L)
    lw = int(round(2 * np.median(dt[sk]))) + 1
    elev = np.clip(gblur(L.astype(np.float32), 1.5) * 320, 0, 200).astype(np.uint8)  # crestas solo en las lineas
    dtS = ndi.distance_transform_edt(S)
    parts = {p['n']: p for p in spec['parts']}
    names = [p['n'] for p in spec['parts']]
    bars = [list(b) for b in spec['bars']]
    gbars = [list(b) for b in spec['gbars']]
    for j in spec['joints']:
        if j.get('r') is None:
            j['r'] = float(dtS[j['p'][1], j['p'][0]]) * 0.95
        if 'axis' in j:
            gbars.append(line_through(j['p'], j['axis'], j.get('hl', j['r'] * 1.45)))
    # ---------------- pasada 1: grupos ; pasada 2: piezas dentro de cada extremidad
    e1 = elev.copy()
    for b in bars: cv2.polylines(e1, [np.array(b, np.int32)], False, 255, 3)
    grp = {nm: parts[nm].get('grp', nm) for nm in names}
    seeded = [nm for nm in names if parts[nm].get('seeds')]
    gnames = list(dict.fromkeys(grp[nm] for nm in seeded))
    gidx = {g: i + 1 for i, g in enumerate(gnames)}
    mk = np.zeros(sh, np.int32)
    for nm in seeded:
        for sd in parts[nm]['seeds']:
            cv2.polylines(mk, [np.array(sd, np.int32)], False, gidx[grp[nm]], 5)
    mk[dil(L, 1)] = 0; mk[~S] = 0
    ws1 = watershed(e1, mk, mask=S)
    R = {}
    e2 = elev.copy()
    for b in gbars + bars: cv2.polylines(e2, [np.array(b, np.int32)], False, 255, 3)
    for g in gnames:
        members = [nm for nm in seeded if grp[nm] == g]
        G = ws1 == gidx[g]
        if len(members) == 1:
            R[members[0]] = G; continue
        mk2 = np.zeros(sh, np.int32)
        for i, nm in enumerate(members):
            for sd in parts[nm]['seeds']:
                cv2.polylines(mk2, [np.array(sd, np.int32)], False, i + 1, 5)
        mk2[dil(L, 1)] = 0; mk2[~G] = 0
        ws2 = watershed(e2, mk2, mask=G)
        for i, nm in enumerate(members):
            R[nm] = ws2 == i + 1
    bars = bars + gbars
    # ---------------- ojos: expulsar la piel que el watershed metio en el ojo
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(int)
    h0 = int(np.median(hsv[..., 0][R['cabeza'] & (hsv[..., 1] > 60)]))
    dh = np.abs(hsv[..., 0] - h0); dh = np.minimum(dh, 180 - dh)
    skin_like = (hsv[..., 1] > 55) & (dh < 16) & ~solid & ~L
    for nm in seeded:
        if parts[nm].get('eye'):
            r2 = ndi.binary_fill_holes(largest(ero(R[nm] & ~skin_like, 1)))
            r2 = dil(r2, 1) & R[nm]
            R['cabeza'] |= R[nm] & ~r2; R[nm] = r2
    # ---------------- particion limpia: interiores + reparto de lineas por cercania
    Ld = dil(L, 1)
    core = {}
    for nm in seeded:
        c = R[nm] & ~Ld
        lab, n = ndi.label(c)
        if n:
            s_ = ndi.sum(c, lab, range(1, n + 1)); big = s_.max()
            keep = [i + 1 for i, v in enumerate(s_) if v >= max(250, 0.12 * big)] if nm != 'torso' else [i + 1 for i, v in enumerate(s_) if v >= 1500]
            c = np.isin(lab, keep)
        core[nm] = c
    C = np.zeros(sh, np.int32)
    for i, nm in enumerate(seeded): C[core[nm]] = i + 1
    _, (iy, ix) = ndi.distance_transform_edt(C == 0, return_indices=True)
    O = C[iy, ix]; O[~S] = 0
    for i, nm in enumerate(seeded):
        R[nm] = O == i + 1
    vis = {nm: R[nm] | (dil(core[nm], lw + 2) & Ld & S) for nm in seeded}
    # ---------------- pupilas (elipse robusta) y ojos
    eyefit, pupfit = {}, {}
    pupils = np.zeros(sh, bool)
    for nm in names:
        p = parts[nm]
        if p.get('pupil_of'):
            e = p['pupil_of']
            blob = ndi.binary_fill_holes(largest(solid & dil(R[e], 2)))
            E = ell_mask(sh, fit_lower(blob, 0.3))
            inner = ero(E | blob, 7)
            labl, nl = ndi.label(L & dil(E | blob, 3))
            if nl:  # motas grises dentro de la pupila: no son lineas
                outside = ndi.sum(~inner, labl, range(1, nl + 1))
                L = L & ~np.isin(labl, [i + 1 for i, o in enumerate(outside) if o == 0])
            x0_, y0_, x1_, y1_ = bbox(blob, 2)
            hull = np.zeros(sh, bool); hull[y0_:y1_, x0_:x1_] = convex_hull_image(blob[y0_:y1_, x0_:x1_])
            blob = hull & dil(R[e], 3)
            pupfit[nm] = E | blob
            vis[nm] = (E & dil(R[e], 2) & ~L & (Lm < 100)) | blob
            pupils |= vis[nm]
    for nm in names:
        if parts[nm].get('eye'):
            eyefit[nm] = fit_lower(R[nm])
    Ld = dil(L, 1)
    # ---------------- rasgos por zona (parpados, boca, menton)
    head = 'cabeza'; feats = []
    eyes_all = np.zeros(sh, bool)
    for q in names:
        if parts[q].get('eye'): eyes_all |= vis[q]
    labf, nf = ndi.label(L & vis[head])
    fsz = ndi.sum(L & vis[head], labf, range(1, nf + 1)) if nf else []
    taken = np.zeros(sh, bool)
    for nm in names:
        p = parts[nm]
        if 'zone' not in p: continue
        Z = poly(sh, p['zone'])
        fin = ndi.sum(Z, labf, range(1, nf + 1)) if nf else []
        comps = np.isin(labf, [i + 1 for i in range(nf) if fsz[i] > 15 and fin[i] / fsz[i] > 0.55]) & ~taken
        taken |= comps
        if p.get('lid_of'):
            e = p['lid_of']
            m = (Z & (vis[head] | (vis[e] & Ld))) | dil(comps, 2)
            m = m & ~(R[e] & ~Ld) & ~dil(pupils, 1)
            m = smooth_mask(m, 1.0) & S & ~(R[e] & ~Ld) & ~dil(pupils, 1)
        else:
            m = dil(comps, 3) & S & ~eyes_all
        vis[nm] = m; feats.append(nm)
    for nm in feats:
        vis[head] = vis[head] & ~vis[nm]
    hide = {}
    zz = spec['zorder']
    for nm in ('cabeza', 'torso', 'chaleco'):
        if nm not in vis: continue
        m = np.zeros(sh, bool)
        for q in zz[zz.index(nm) + 1:]:
            if parts[q].get('grp') is None: m |= vis[q]
        hide[nm] = m
    K = {nm: vis[nm].copy() for nm in names}
    F = {nm: vis[nm].copy() for nm in names}
    for nm in names:
        if parts[nm].get('pupil_of'):
            K[parts[nm]['pupil_of']] &= ~dil(vis[nm], 1)
    # ---------------- orden z y zonas ocultas
    z = spec['zorder']
    above = {}; acc = np.zeros(sh, bool)
    for nm in reversed(z):
        above[nm] = acc.copy(); acc |= vis[nm]
    extra = {nm: [] for nm in names}
    # ---------------- articulaciones: la pieza superior solapa el interior de la inferior (pixeles originales);
    #                  la inferior recibe una tapa redonda reconstruida bajo la superior
    ov = {nm: np.zeros(sh, bool) for nm in names}
    for j in spec['joints']:
        a, b, p, r = j['a'], j['b'], j['p'], j['r']
        eb = disk(sh, p[0], p[1], r * 0.9) & R[a] & ~dil(L, 3)
        K[b] |= eb; F[b] |= eb; ov[b] |= eb
        extra[a].append(disk(sh, p[0], p[1], r * 1.2))
    # ---------------- reconstrucciones declaradas
    def shape(s, owner):
        t = s[0]
        if t in ('disk', 'cap'):
            r = s[3] if s[3] else float(ndi.distance_transform_edt(R[owner]).max())
            return disk(sh, s[1], s[2], r)
        if t == 'poly': return poly(sh, s[1])
        if t == 'ellipse': return ellipse(sh, *s[1:])
        if t == 'region': return vis[s[1]].copy()
        if t == 'regions':
            m = np.zeros(sh, bool)
            for q in s[1]: m |= vis[q]
            return m
        if t == 'and': return shape(s[1], owner) & shape(s[2], owner)
        if t == 'headbottom':
            # contorno inferior de la cabeza oculto: se interpola el borde visible a ambos lados
            hv = vis[s[1]]; cover = shape(s[2], owner)
            xs = np.where(cover.any(0))[0]; bx0, bx1 = xs.min(), xs.max()
            ybot = np.array([np.where(hv[:, x])[0].max() if hv[:, x].any() else -1 for x in range(W)])
            sel = [x for x in list(range(bx0 - 200, bx0 - 15)) + list(range(bx1 + 15, bx1 + 200)) if 0 <= x < W and ybot[x] > 0]
            co = np.polyfit(sel, ybot[sel], 2)
            m = np.zeros(sh, bool)
            for x in range(bx0 - 15, bx1 + 16):
                m[:int(np.polyval(co, x)) + 1, x] = True
            return m & cover
        raise ValueError(t)
    for nm, s in spec['recon']:
        extra[nm].append(shape(s, nm))
    clips = {}
    for nm in names:
        p = parts[nm]
        if p.get('eye'):
            extra[nm].append(ell_mask(sh, eyefit[nm]))
            extra[nm].append(dil(vis[[q for q in names if parts[q].get('pupil_of') == nm][0]], 2))
    hole = ndi.binary_fill_holes(vis[head] | np.logical_or.reduce([vis[q] for q in names if parts[q].get('parent') == head or parts[q].get('pupil_of')]))
    extra[head].append(hole)
    recon = {}
    for nm in names:
        if parts[nm].get('pupil_of'):
            continue
        m = np.zeros(sh, bool)
        for e in extra[nm]: m |= e
        m = m & above[nm] & ~K[nm]
        m = smooth_mask(m, 2.0) & above[nm] & ~K[nm]
        F[nm] |= m
        hl = ndi.binary_fill_holes(F[nm]) & ~F[nm]   # huecos minusculos -> se rellenan (evita trazos sueltos)
        lab_, n_ = ndi.label(hl)
        if n_:
            sz_ = ndi.sum(hl, lab_, range(1, n_ + 1))
            small = np.isin(lab_, [i + 1 for i, v in enumerate(sz_) if v < 4000])
            m |= small; F[nm] |= small
        recon[nm] = m
    for nm in names:
        p = parts[nm]
        if p.get('pupil_of'):
            e = p['pupil_of']
            recon[nm] = pupfit[nm] & ~K[nm]; F[nm] |= pupfit[nm]
            clips[nm] = dil(R[e], 2) | (F[e] & above[nm])   # mascara del ojo para mover la pupila
    return dict(img=img, S=S, L=L, pupils=pupils, hide=hide, dark=dark, solid=solid, lw=lw, R=R, vis=vis, K=K, F=F, recon=recon, ov=ov,
                clips=clips, bars=bars, parts=parts, names=names, spec=spec)

def overlay(seg, out, scale=0.5, crop=None):
    img = seg['img']; H, W = img.shape[:2]
    g = (lum(img) * 0.55 + 100).clip(0, 255)
    o = np.stack([g] * 3, -1)
    rng = np.random.RandomState(3)
    for nm in seg['spec']['zorder']:
        c = rng.randint(40, 255, 3)
        m = seg['vis'][nm]
        o[m] = o[m] * 0.35 + c * 0.65
    for nm in seg['names']:
        m = seg['recon'][nm]; e = m & ~ero(m, 3); o[e] = (255, 0, 200)
    for b in seg['bars']:
        cv2.polylines(o, [np.array(b, np.int32)], False, (255, 255, 0), 2)
    o = o.astype(np.uint8)
    if crop: o = o[crop[1]:crop[3], crop[0]:crop[2]]
    o = cv2.resize(o, (int(o.shape[1] * scale), int(o.shape[0] * scale)), interpolation=cv2.INTER_AREA)
    Image.fromarray(o).save(out)

if __name__ == '__main__':
    which = sys.argv[1]
    sp = getattr(specs, which)()
    s = segment(sp)
    print('lw', s['lw'])
    overlay(s, f'{which}_seg.png', 0.5)
    with open(f'{which}_seg.pkl', 'wb') as f:
        pickle.dump(s, f, protocol=4)
