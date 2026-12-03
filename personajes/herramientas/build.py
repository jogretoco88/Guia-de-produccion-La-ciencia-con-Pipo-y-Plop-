import sys, os, pickle, json, numpy as np, cv2, subprocess
from engine import *

QUANT = {'piel': [0.06, 0.2, 0.42, 0.72, 0.92], 'pajarita': [0.06, 0.2, 0.42, 0.72, 0.92],
         'chaleco': [0.06, 0.2, 0.42, 0.72, 0.92], 'esclera': [0.12, 0.4, 0.85], 'boton': [0.12, 0.45, 0.88]}
ABS = {'pupila': [55, 140]}
NOMBRE_MAT = {'piel': 'piel', 'pajarita': 'pajarita', 'chaleco': 'chaleco', 'esclera': 'esclera', 'boton': 'botón', 'pupila': 'pupila'}
SVGNS = ('xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
         'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
         'xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"')

def content(img, K, F, L, mat, bb):
    x0, y0, x1, y1 = bb
    Kc, Fc, Lc = K[y0:y1, x0:x1], F[y0:y1, x0:x1], L[y0:y1, x0:x1]
    ic = img[y0:y1, x0:x1].astype(np.float32)
    known = Kc if mat == 'pupila' else (Kc & ~Lc)
    if known.sum() < 60: known = Kc
    T = fill(ic, known, Fc)
    T[~Fc] = 0
    sg = {'pupila': 1.2, 'esclera': 2.0, 'boton': 3.0}.get(mat, 4.5)
    w = gblur(Fc.astype(np.float32), sg)
    Ts = gblur(T * Fc[..., None], sg) / np.maximum(w, 1e-6)[..., None]
    return T, Ts, known

def luma(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]

class Char:
    def __init__(self, name):
        self.seg = pickle.load(open(f'{name}_seg.pkl', 'rb'))
        s = self.seg; self.name = s['spec']['name']
        self.img = s['img']; self.H, self.W = self.img.shape[:2]
        self.parts = s['parts']; self.z = s['spec']['zorder']
        Lm = lum(self.img)
        # trazo de linea: incluye antialias alrededor del nucleo
        self.Lshape = ((dil(s['L'], 1) & (Lm < 100) & s['S']) | s['L']) & ~s['pupils']
        self.linecol = np.median(self.img[s['L'] & (Lm < 70)], 0)
        self.lw = max(5, s['lw'] + 1)
        self.cache = {}
        self.Sin = ero(s['S'], 3)
        self.Lhalo = (dil(s['L'], 4) & (Lm < 125)) | dil(s['L'], 2)
        self.outer = dil(~s['S'], 2 * s['lw'])
        self.mat_params()

    def mat_params(self):
        s = self.seg; vals = {}; cols = {}
        for nm in self.z:
            mat = self.parts[nm]['mat']
            if mat == 'lineas': continue
            bb = bbox(s['F'][nm], 40)
            T, Ts, known = content(self.img, s['K'][nm], s['F'][nm], self.Lhalo, mat, bb)
            self.cache[nm] = (bb, T, Ts, known)
            x0, y0, x1, y1 = bb
            orig = s['vis'][nm][y0:y1, x0:x1] & known
            vals.setdefault(mat, []).append(Ts[orig])
        self.th, self.bandcol, self.base = {}, {}, {}
        for mat, v in vals.items():
            v = np.concatenate(v); l = luma(v)
            t = list(np.quantile(l, QUANT[mat])) if mat in QUANT else ABS[mat]
            bands = np.digitize(l, t)
            self.th[mat] = t
            self.bandcol[mat] = [np.median(v[bands == i], 0) if (bands == i).any() else v.mean(0) for i in range(len(t) + 1)]
            self.base[mat] = 0 if mat == 'pupila' else int(np.digitize(np.median(l), t))

    def tone_layers(self, mat, Ts, Fc, off):
        """capas anidadas: relleno base, sombras (oscuras dentro) y luces."""
        x0, y0 = off
        t, cols, b = self.th[mat], self.bandcol[mat], self.base[mat]
        l = luma(Ts)
        out = []
        def tr(m, turd=70):
            m = smooth_mask(m & Fc, 2.2) & Fc
            full = np.zeros((self.H, self.W), bool); full[y0:y0 + m.shape[0], x0:x0 + m.shape[1]] = m
            return trace(full, turd=turd)
        base = np.zeros((self.H, self.W), bool); base[y0:y0 + Fc.shape[0], x0:x0 + Fc.shape[1]] = smooth_mask(Fc, 1.2)
        out.append(('relleno', hexc(cols[b]), trace(base, turd=20)))
        for i in range(b - 1, -1, -1):
            d = tr(l < t[i])
            if d: out.append((f'sombra_{b - i}', hexc(cols[i]), d))
        for i in range(b + 1, len(t) + 1):
            d = tr(l >= t[i - 1])
            if d: out.append((f'luz_{i - b}', hexc(cols[i]), d))
        return out

    def texture(self, T, known, Lc, off):
        Tl = luma(T); kf = (known & ~dil(Lc, 1)).astype(np.float32)
        if kf.sum() < 100: return None
        bl = gblur(Tl * kf, 4) / np.maximum(gblur(kf, 4), 1e-6)
        hp = (Tl - bl) * kf
        a = np.clip(np.abs(hp) * 2.2, 0, 150).astype(np.uint8)
        a[kf == 0] = 0
        if a.max() < 8: return None
        g = np.where(hp > 0, 255, 0).astype(np.uint8)
        ys, xs = np.where(a > 0)
        cx0, cy0, cx1, cy1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        arr = np.stack([g, a], -1)[cy0:cy1, cx0:cx1]
        return (off[0] + cx0, off[1] + cy0, cx1 - cx0, cy1 - cy0, png_b64(arr, 'LA'))

    def build_part(self, nm):
        s = self.seg; p = self.parts[nm]; mat = p['mat']
        F, K, rec = s['F'][nm], s['K'][nm], s['recon'][nm]
        layers = []
        tex = None
        if mat != 'lineas':
            bb, T, Ts, known = self.cache[nm]
            x0, y0, x1, y1 = bb
            Fc = F[y0:y1, x0:x1] & self.Sin[y0:y1, x0:x1]
            if p.get('eye'): Fc = ero(Fc, 3)            # el relleno del ojo no asoma fuera de su contorno
            if mat == 'pupila': Fc = ero(Fc, 2)
            layers = self.tone_layers(mat, Ts, Fc, (x0, y0))
            tex = self.texture(T, known, s['L'][y0:y1, x0:x1], (x0, y0))
        lines = ''
        if mat == 'pupila':   # anillo del iris + continuacion oculta bajo el parpado
            ring = s.get('rings', {}).get(nm)
            if ring is not None and ring.any():
                lines = trace(smooth_mask(ring, 1.0), turd=40, alpha=1.0, opt=0.3)
        else:
            lm = self.Lshape & K
            if nm in s.get('hide', {}):
                hd = s['hide'][nm]; H5 = dil(hd, 6)
                lm = lm & ~hd
                lab, n = ndi.label(lm)
                if n:
                    tot = ndi.sum(lm, lab, range(1, n + 1)); ins = ndi.sum(H5, lab, range(1, n + 1))
                    lm = np.isin(lab, [i + 1 for i in range(n) if ins[i] / tot[i] < 0.5])
                lm |= self.Lshape & K & ~hd & self.outer   # el contorno exterior de la silueta nunca se pierde
            if mat == 'lineas': lm = self.Lshape & dil(K, 2)
            synth = (F & ~ero(F, self.lw)) & rec
            if nm in s.get('strokes', {}):   # costura: contorno continuo aunque la pieza vecina se aparte
                synth |= s['strokes'][nm] & dil(F, 1)
            lm = smooth_mask(lm, 1.0) | synth
            if p.get('eye'):
                lm = (self.Lshape & dil(K, 3) & s['vis'][nm]) | (lm & K)
                for q, r in s.get('rings', {}).items():   # el anillo del iris va con la pupila
                    if self.parts[q].get('pupil_of') == nm:
                        ro = r & ~s['vis'][nm]
                        lm &= ~(dil(ro, 3) & ~dil(s['L'] & s['vis'][nm], 2))
            lines = trace(lm, turd=40, alpha=1.0, opt=0.3)
        rpath = trace(smooth_mask(rec, 1.5), turd=40) if rec.sum() > 150 else ''
        clip = trace(smooth_mask(s['clips'][nm], 1.0), turd=20) if nm in s.get('clips', {}) else ''
        return dict(layers=layers, tex=tex, lines=lines, recon=rpath, clip=clip, recon_area=int(rec.sum()), area=int(F.sum()),
                    vis_area=int(s['vis'][nm].sum()), bbox=[int(v) for v in bbox(F)])

    def run(self):
        self.out = {}
        for nm in self.z:
            self.out[nm] = self.build_part(nm)
            print(nm, len(self.out[nm]['layers']), flush=True)

    # ---------------------------------------------------------------- SVG
    def part_svg(self, nm, tex=True, show_recon=False, layer=True, idp=''):
        o = self.out[nm]; p = self.parts[nm]
        attrs = f'id="{idp}{nm}"'
        if layer:
            attrs += f' inkscape:groupmode="layer" inkscape:label="{nm}"'
        attrs += f' data-pivote="{p["pivot"][0]},{p["pivot"][1]}" data-padre="{p.get("parent") or ""}"'
        g = [f'<g {attrs}>']
        if o.get('clip'):
            g.append(f'<clipPath id="{idp}mascara_{nm}"><path d="{o["clip"]}"/></clipPath><g id="{idp}{nm}__recortado_por_ojo" clip-path="url(#{idp}mascara_{nm})">')
        sh = [l for l in o['layers'] if l[0].startswith('sombra')]
        lu = [l for l in o['layers'] if l[0].startswith('luz')]
        for l in o['layers']:
            if l[0] == 'relleno':
                g.append(f'<path id="{idp}{nm}__relleno" fill="{l[1]}" d="{l[2]}"/>')
        if sh:
            g.append(f'<g id="{idp}{nm}__sombras">' + ''.join(f'<path id="{idp}{nm}__{l[0]}" fill="{l[1]}" d="{l[2]}"/>' for l in sh) + '</g>')
        if lu:
            g.append(f'<g id="{idp}{nm}__luces">' + ''.join(f'<path id="{idp}{nm}__{l[0]}" fill="{l[1]}" d="{l[2]}"/>' for l in lu) + '</g>')
        if tex and o['tex']:
            x, y, w, h, b = o['tex']
            g.append(f'<image id="{idp}{nm}__textura_raster" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{b}"/>')
        if o['lines']:
            g.append(f'<path id="{idp}{nm}__lineas" fill="{hexc(self.linecol)}" d="{o["lines"]}"/>')
        if o.get('clip'):
            g.append('</g>')
        if o['recon']:
            st = '' if show_recon else ' style="display:none"'
            g.append(f'<path id="{idp}{nm}__zona_reconstruida_IA" class="ia" fill="url(#rayado_ia)" stroke="#ff00b4" stroke-width="3" stroke-dasharray="10 6"{st} d="{o["recon"]}"/>')
        g.append('</g>')
        return '\n'.join(g)

    def defs(self):
        return ('<defs><pattern id="rayado_ia" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                '<rect width="14" height="14" fill="#ff00b4" fill-opacity="0.18"/><line x1="0" y1="0" x2="0" y2="14" stroke="#ff00b4" stroke-width="5" stroke-opacity="0.55"/></pattern></defs>')

    def layers_svg(self, path, transforms=None, show_guides=False):
        meta = dict(personaje=self.name, convencion_lados='_D = derecha del personaje (izquierda de la imagen); _I = izquierda del personaje',
                    orden_z='de atrás hacia delante, igual que el orden de las capas')
        body = []
        for nm in self.z:
            g = self.part_svg(nm, show_recon=show_guides)
            if transforms and nm in transforms:
                g = g.replace(f'<g id="{nm}"', f'<g transform="{transforms[nm]}" id="{nm}"', 1)
            body.append(g)
        piv = ''.join(f'<g id="pivote_{nm}"><circle cx="{self.parts[nm]["pivot"][0]}" cy="{self.parts[nm]["pivot"][1]}" r="7" fill="none" stroke="#e00" stroke-width="2.5"/>'
                      f'<path d="M{self.parts[nm]["pivot"][0]-11} {self.parts[nm]["pivot"][1]}h22M{self.parts[nm]["pivot"][0]} {self.parts[nm]["pivot"][1]-11}v22" stroke="#e00" stroke-width="2"/></g>' for nm in self.z)
        st = '' if show_guides else ' style="display:none"'
        svg = (f'<?xml version="1.0" encoding="UTF-8"?>\n<svg {SVGNS} width="{self.W}" height="{self.H}" viewBox="0 0 {self.W} {self.H}">\n'
               f'<title>{self.name} · capas anatómicas</title>\n<desc>{json.dumps(meta, ensure_ascii=False)}</desc>\n{self.defs()}\n'
               + '\n'.join(body) +
               f'\n<g id="GUIA_pivotes" inkscape:groupmode="layer" inkscape:label="GUIA · pivotes"{st}>{piv}</g>\n</svg>\n')
        open(path, 'w').write(svg)

    def single_part_svg(self, nm, path):
        x0, y0, x1, y1 = self.out[nm]['bbox']; pad = 12
        x0 -= pad; y0 -= pad; x1 += pad; y1 += pad
        p = self.parts[nm]
        meta = dict(pieza=nm, personaje=self.name, padre=p.get('parent'), pivote=p['pivot'],
                    origen_lienzo=[x0, y0], zona_reconstruida_IA_px=self.out[nm]['recon_area'])
        svg = (f'<?xml version="1.0" encoding="UTF-8"?>\n<svg {SVGNS} width="{x1-x0}" height="{y1-y0}" viewBox="{x0} {y0} {x1-x0} {y1-y0}">\n'
               f'<title>{self.name} · {nm}</title>\n<desc>{json.dumps(meta, ensure_ascii=False)}</desc>\n{self.defs()}\n'
               f'{self.part_svg(nm)}\n</svg>\n')
        open(path, 'w').write(svg)

    def vector_svg(self, path):
        """Ilustracion completa plana: tonos por material sobre las zonas visibles, lineas globales, textura opcional."""
        s = self.seg; sh = (self.H, self.W)
        owner = np.full(sh, -1, np.int32)
        mats = []
        for i, nm in enumerate(self.z):
            m = self.parts[nm]['mat']
            owner[s['vis'][nm]] = i
        # piezas solo-linea ceden el pixel al material de debajo (piel)
        matmap = {}
        for i, nm in enumerate(self.z):
            m = self.parts[nm]['mat']; matmap[i] = 'piel' if m == 'lineas' else m
        S = s['S']
        groups, texs = [], []
        order = ['piel', 'pajarita', 'chaleco', 'boton', 'esclera', 'pupila']
        for mat in order:
            M = np.zeros(sh, bool)
            for i, mm in matmap.items():
                if mm == mat: M |= owner == i
            M &= S
            if M.sum() < 50: continue
            bb = bbox(M, 30)
            T, Ts, known = content(self.img, M, M, self.Lhalo, mat, bb)
            x0, y0, x1, y1 = bb
            lay = self.tone_layers(mat, Ts, M[y0:y1, x0:x1] & self.Sin[y0:y1, x0:x1], (x0, y0))
            g = [f'<g id="{mat}" inkscape:groupmode="layer" inkscape:label="color · {NOMBRE_MAT[mat]}">']
            g += [f'<path id="{mat}__{l[0]}" fill="{l[1]}" d="{l[2]}"/>' for l in lay]
            g.append('</g>'); groups.append('\n'.join(g))
            t = self.texture(T, known, s['L'][y0:y1, x0:x1], (x0, y0))
            if t: texs.append((mat, t))
        lm = smooth_mask(self.Lshape & ~dil(s['pupils'], 1), 1.0)
        lines = trace(lm, turd=14, alpha=1.0, opt=0.3)
        tex = ''.join(f'<image id="textura_{m}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{b}"/>' for m, (x, y, w, h, b) in texs)
        svg = (f'<?xml version="1.0" encoding="UTF-8"?>\n<svg {SVGNS} width="{self.W}" height="{self.H}" viewBox="0 0 {self.W} {self.H}">\n'
               f'<title>{self.name} · ilustración vectorial</title>\n'
               '<desc>Formas, sombras, luces y contornos en trazados Bézier. La capa «textura pictórica» es un raster opcional que solo aporta el grano del pincel; se puede ocultar.</desc>\n'
               + '\n'.join(groups) +
               f'\n<g id="textura" inkscape:groupmode="layer" inkscape:label="textura pictórica (raster opcional)">{tex}</g>\n'
               f'<g id="contornos" inkscape:groupmode="layer" inkscape:label="contornos"><path id="contornos__lineas" fill="{hexc(self.linecol)}" d="{lines}"/></g>\n</svg>\n')
        open(path, 'w').write(svg)

if __name__ == '__main__':
    which = sys.argv[1]
    c = Char(which)
    c.run()
    pickle.dump(dict(out=c.out, th=c.th, bandcol=c.bandcol, base=c.base, linecol=c.linecol), open(f'{which}_build.pkl', 'wb'))
    os.makedirs('out', exist_ok=True)
    c.layers_svg(f'out/{c.name}_layers.svg')
    c.vector_svg(f'out/{c.name}_vector.svg')
    print('ok')
