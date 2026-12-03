import sys, os, json, pickle, subprocess, re, numpy as np, cv2
from PIL import Image
from skimage.metrics import structural_similarity as ssim
from engine import *
import build as B

RECON_TXT = {
    'brazo_superior': 'hombro prolongado bajo el torso y tapa redonda del codo bajo el antebrazo',
    'antebrazo': 'tapa redonda de la muñeca bajo la mano',
    'mano': 'tapas redondas bajo el pulgar y bajo la raíz de cada dedo',
    'muslo': 'cadera prolongada bajo el torso y tapa redonda de la rodilla',
    'pierna': 'tapa redonda del tobillo bajo el pie',
    'pie': 'tapas redondas bajo la raíz de cada dedo del pie',
    'antena': 'base del tallo prolongada bajo la cabeza',
    'oreja': 'base de la oreja prolongada bajo la cabeza',
    'ojo': 'esclerótica completa bajo el párpado y detrás de la pupila',
    'pupila': 'resto del óvalo de la pupila y de su anillo oculto bajo el párpado',
    'pajarita_lazo': 'lazo continuado bajo el nudo',
    'chaleco': 'chaleco bajo los botones y esquinas superiores redondeadas bajo la barbilla',
}

def recon_txt(char, nm):
    if nm == 'torso':
        return 'cuello y pecho bajo la cabeza y la pajarita' if char == 'Plop' else 'pecho completo bajo el chaleco y cuello bajo la cabeza'
    if nm == 'cabeza':
        t = 'piel bajo ojos, párpados, boca y mentón'
        return t + '; borde inferior de la cabeza bajo la pajarita (curva interpolada desde el contorno visible)' if char == 'Plop' else t
    for k, v in RECON_TXT.items():
        if nm.startswith(k): return v
    return 'borde de la pieza bajo la pieza superior'

def render(svg, png, w=None, bg=None):
    cmd = ['rsvg-convert', svg, '-o', png]
    if w: cmd += ['-w', str(w)]
    if bg: cmd += ['-b', bg]
    subprocess.run(cmd, check=True)

def affine(pivot, ang, tx=0, ty=0):
    a = np.deg2rad(ang); c, s = np.cos(a), np.sin(a); px, py = pivot
    return np.array([[c, -s, px - c * px + s * py + tx], [s, c, py - s * px - c * py + ty], [0, 0, 1]])

def chain_mats(c, local):
    M = {}
    def get(nm):
        if nm in M: return M[nm]
        p = c.parts[nm]; par = p.get('parent')
        base = get(par) if par else np.eye(3)
        l = local.get(nm)
        M[nm] = base @ (affine(p['pivot'], *l) if l else np.eye(3))
        return M[nm]
    for nm in c.z: get(nm)
    return {nm: 'matrix(%.5f %.5f %.5f %.5f %.2f %.2f)' % (m[0, 0], m[1, 0], m[0, 1], m[1, 1], m[0, 2], m[1, 2]) for nm, m in M.items()}

def pose(c):
    L = {}
    for s, sg in (('D', 1), ('I', -1)):
        L[f'brazo_superior_{s}'] = (sg * 28,)
        L[f'antebrazo_{s}'] = (-sg * 35,)
        L[f'mano_{s}'] = (sg * 15,)
        L[f'pulgar_{s}'] = (-sg * 25,)
        for i, a in zip((1, 2, 3), (8, 16, 24)):
            L[f'dedo_{i}_{s}'] = (sg * a,)
        for i, a in zip((1, 2, 3), (-10, 10, 22)):
            L[f'dedo_pie_{i}_{s}'] = (sg * a,)
    L['muslo_D'] = (14,); L['pierna_D'] = (-10,); L['pie_D'] = (-8,)
    L['muslo_I'] = (-6,); L['pie_I'] = (6,)
    L['cabeza'] = (-7,)
    for e in ('ojo_D', 'ojo_I'):
        pass
    for p in ('pupila_D', 'pupila_I'):
        L[p] = (0, 14, 6)
    for nm in c.z:
        if nm.startswith('antena') or nm.startswith('oreja'):
            L[nm] = (-18 if nm.endswith('D') else 18,)
    if 'pajarita_nudo' in c.parts: L['pajarita_nudo'] = (6,)
    return chain_mats(c, L)

def pose2(c):
    """Segunda prueba: brazos hacia dentro, cabeza al otro lado, mirada arriba."""
    L = {}
    for s, sg in (('D', 1), ('I', -1)):
        L[f'brazo_superior_{s}'] = (-sg * 18,)
        L[f'antebrazo_{s}'] = (sg * 20,)
        L[f'mano_{s}'] = (-sg * 10,)
        L[f'pulgar_{s}'] = (sg * 15,)
        for i, a in zip((1, 2, 3), (-10, -5, 6)):
            L[f'dedo_{i}_{s}'] = (sg * a,)
    L['muslo_I'] = (-12,); L['pierna_I'] = (10,); L['pie_I'] = (8,)
    L['cabeza'] = (8,)
    for p in ('pupila_D', 'pupila_I'):
        L[p] = (0, -14, -7)
    for nm in c.z:
        if nm.startswith('antena') or nm.startswith('oreja'):
            L[nm] = (14 if nm.endswith('D') else -14,)
    if 'pajarita_nudo' in c.parts: L['pajarita_nudo'] = (-6,)
    return chain_mats(c, L)

def exploded(c):
    off = {}
    def get(nm):
        if nm in off: return off[nm]
        p = c.parts[nm]; par = p.get('parent')
        if not par: off[nm] = np.zeros(2); return off[nm]
        base = get(par)
        d = np.array(p['pivot'], float) - np.array(c.parts[par]['pivot'], float)
        face = par in ('cabeza',) and not (nm.startswith('antena') or nm.startswith('oreja'))
        acc = nm.startswith('pajarita') or nm.startswith('boton') or nm == 'chaleco' or c.parts[nm].get('pupil_of')
        if face or acc or np.linalg.norm(d) < 1:
            off[nm] = base.copy(); return off[nm]
        k, cst = (0.3, 45)
        off[nm] = base + d * k + d / np.linalg.norm(d) * cst
        return off[nm]
    for nm in c.z: get(nm)
    return {nm: f'translate({v[0]:.1f} {v[1]:.1f})' for nm, v in off.items()}

def sheet(c, path):
    """Hoja de despiece: cada pieza en su celda con nombre y zona IA rayada."""
    order = c.z
    cols, cw, ch, lab = 8, 300, 300, 46
    rows = (len(order) + cols - 1) // cols
    W, H = cols * cw, rows * (ch + lab) + 120
    out = [f'<?xml version="1.0" encoding="UTF-8"?>\n<svg {B.SVGNS} width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<title>{c.name} · despiece</title>', c.defs(), f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
           f'<text x="24" y="58" font-family="DejaVu Sans, Arial, sans-serif" font-size="40" font-weight="bold" fill="#222">{c.name} · {len(order)} piezas separadas</text>',
           f'<text x="24" y="98" font-family="DejaVu Sans, Arial, sans-serif" font-size="22" fill="#555">Orden: de atrás hacia delante. Rayado magenta = zona reconstruida con IA (oculta en la pose original). Cruz roja = pivote.</text>']
    for i, nm in enumerate(order):
        r, q = divmod(i, cols)
        x, y = q * cw, 120 + r * (ch + lab)
        bx0, by0, bx1, by1 = c.out[nm]['bbox']
        px, py = c.parts[nm]['pivot']
        bx0, by0, bx1, by1 = min(bx0, px - 12), min(by0, py - 12), max(bx1, px + 12), max(by1, py + 12)
        pad = 10; bw, bh = bx1 - bx0 + 2 * pad, by1 - by0 + 2 * pad
        g = c.part_svg(nm, show_recon=True, layer=False, idp='d_')
        cross = f'<path d="M{px-14} {py}h28M{px} {py-14}v28" stroke="#e00000" stroke-width="{max(2, bw/120):.1f}"/>'
        out.append(f'<rect x="{x+6}" y="{y+6}" width="{cw-12}" height="{ch+lab-12}" rx="10" fill="#f6f6f4" stroke="#ddd"/>')
        out.append(f'<svg x="{x+16}" y="{y+14}" width="{cw-32}" height="{ch-24}" viewBox="{bx0-pad} {by0-pad} {bw} {bh}" preserveAspectRatio="xMidYMid meet">{g}{cross}</svg>')
        out.append(f'<text x="{x+cw/2}" y="{y+ch+lab-24}" text-anchor="middle" font-family="DejaVu Sans, Arial, sans-serif" font-size="19" fill="#222">{nm}</text>')
    out.append('</svg>')
    open(path, 'w').write('\n'.join(out))

def metrics(c, svg, S, src):
    png = os.path.join(TMP, 'm.png'); render(svg, png)
    rgba = np.array(Image.open(png).convert('RGBA')).astype(np.float32)
    a = rgba[..., 3:4] / 255
    comp = rgba[..., :3] * a + 255 * (1 - a)
    o = src.astype(np.float32)
    bb = bbox(S, 10); x0, y0, x1, y1 = bb
    d = np.abs(comp - o)[y0:y1, x0:x1]
    mse = ((comp - o) ** 2)[y0:y1, x0:x1].mean()
    g1 = cv2.cvtColor(o.astype(np.uint8), cv2.COLOR_RGB2GRAY)[y0:y1, x0:x1]
    g2 = cv2.cvtColor(np.clip(comp, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)[y0:y1, x0:x1]
    sil = a[..., 0] > 0.5
    iou = (sil & S).sum() / (sil | S).sum()
    return dict(error_medio=round(float(d.mean()), 2), psnr_db=round(float(10 * np.log10(255 ** 2 / mse)), 2),
                ssim=round(float(ssim(g1, g2)), 4), iou_silueta=round(float(iou), 4)), comp

def svg_stats(path):
    t = open(path).read()
    paths = len(re.findall(r'<path ', t)); nodes = len(re.findall(r'[MLC]-?\d', t)); imgs = len(re.findall(r'<image ', t))
    return dict(trazados=paths, nodos_bezier=nodes, imagenes_raster=imgs, tamano_kb=round(os.path.getsize(path) / 1024))

def joint_test(c):
    s = c.seg; res = []
    for j in s['spec']['joints']:
        a, b, r = j['a'], j['b'], j['r']
        p = s['parts'][b]['pivot']   # se gira sobre el pivote real de la pieza
        x0, y0 = int(p[0] - 3 * r - 20), int(p[1] - 3 * r - 20); x1, y1 = int(p[0] + 3 * r + 20), int(p[1] + 3 * r + 20)
        x0, y0 = max(0, x0), max(0, y0)
        Fa = s['F'][a][y0:y1, x0:x1].astype(np.uint8); Fb = s['F'][b][y0:y1, x0:x1].astype(np.uint8)
        D = np.zeros_like(Fa); cv2.circle(D, (int(p[0] - x0), int(p[1] - y0)), int(r * 0.85), 1, -1)
        rest = ((Fa | Fb) & D) > 0
        worst = 0.0
        ang = 20 if ('dedo' in b or 'pulgar' in b) else 30
        for sg in (-1, 1):
            M = cv2.getRotationMatrix2D((p[0] - x0, p[1] - y0), sg * ang, 1.0)
            Fr = cv2.warpAffine(Fb, M, (Fb.shape[1], Fb.shape[0]), flags=cv2.INTER_NEAREST)
            cov = ((Fa | Fr) & D) > 0
            gap = (rest & ~cov).sum() / max(1, rest.sum())
            worst = max(worst, gap)
        ov = int((s['F'][a] & s['F'][b]).sum())
        res.append(dict(articulacion=f'{a} → {b}', pivote=[int(p[0]), int(p[1])], radio=round(float(r), 1), solape_px=ov,
                        giro_probado=f'±{ang}°', hueco_max_pct=round(100 * worst, 2)))
    return res

def main(which):
    c = B.Char(which)
    st = pickle.load(open(f'{which}_build.pkl', 'rb'))
    c.out = st['out']
    N = c.name; O = 'out'
    os.makedirs(f'{O}/partes/{N}', exist_ok=True); os.makedirs(f'{O}/vistas', exist_ok=True); os.makedirs(f'{O}/rig', exist_ok=True)
    # piezas individuales
    for nm in c.z:
        c.single_part_svg(nm, f'{O}/partes/{N}/{N}_{nm}.svg')
        render(f'{O}/partes/{N}/{N}_{nm}.svg', f'{O}/partes/{N}/{N}_{nm}.png')
    # previsualizaciones
    render(f'{O}/{N}_vector.svg', f'{O}/{N}.png')
    sheet(c, f'{O}/vistas/{N}_despiece.svg'); render(f'{O}/vistas/{N}_despiece.svg', f'{O}/vistas/{N}_despiece.png', w=2000)
    c.layers_svg(os.path.join(TMP, 'exp.svg'), transforms=exploded(c), show_guides=False)
    render(os.path.join(TMP, 'exp.svg'), os.path.join(TMP, 'exp.png'))
    c.layers_svg(f'{O}/vistas/{N}_prueba_pose.svg', transforms=pose(c))
    render(f'{O}/vistas/{N}_prueba_pose.svg', os.path.join(TMP, 'pose.png'))
    c.layers_svg(f'{O}/vistas/{N}_prueba_pose_2.svg', transforms=pose2(c))
    render(f'{O}/vistas/{N}_prueba_pose_2.svg', os.path.join(TMP, 'pose2.png'))
    c.layers_svg(os.path.join(TMP, 'guides.svg'), show_guides=True)
    render(os.path.join(TMP, 'guides.svg'), os.path.join(TMP, 'guides.png'))
    # metricas
    src = c.img; S = c.seg['S']
    mv, compv = metrics(c, f'{O}/{N}_vector.svg', S, src)
    ml, compl = metrics(c, f'{O}/{N}_layers.svg', S, src)
    jt = joint_test(c)
    # comparacion visual: original | vector | capas | diferencia
    bb = bbox(S, 40); x0, y0, x1, y1 = bb
    diff = np.abs(compv - src.astype(np.float32)).mean(2)
    heat = cv2.applyColorMap(np.clip(diff * 3, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)[..., ::-1]
    tiles = [src, np.clip(compv, 0, 255).astype(np.uint8), np.clip(compl, 0, 255).astype(np.uint8), heat]
    tiles = [Image.fromarray(t[y0:y1, x0:x1]) for t in tiles]
    w = 600; tiles = [t.resize((w, int(t.height * w / t.width)), Image.LANCZOS) for t in tiles]
    from PIL import ImageDraw, ImageFont
    try: f = ImageFont.truetype('DejaVuSans.ttf', 22)
    except Exception: f = ImageFont.load_default()
    cmp = Image.new('RGB', (4 * w + 30, tiles[0].height + 44), 'white'); d = ImageDraw.Draw(cmp)
    for i, (t, lb) in enumerate(zip(tiles, ['Original', f'{N}_vector.svg', f'{N}_layers.svg', 'Diferencia ×3'])):
        cmp.paste(t, (i * (w + 10), 44)); d.text((i * (w + 10) + 8, 10), lb, fill=(20, 20, 20), font=f)
    cmp.save(f'{O}/vistas/{N}_comparacion.png')
    # vista con guias + vista explosionada + pose
    for src_png, dst, lab in [(os.path.join(TMP, 'exp.png'), f'{O}/vistas/{N}_explosionado.png', None),
                              (os.path.join(TMP, 'pose.png'), f'{O}/vistas/{N}_prueba_pose.png', None),
                              (os.path.join(TMP, 'pose2.png'), f'{O}/vistas/{N}_prueba_pose_2.png', None),
                              (os.path.join(TMP, 'guides.png'), f'{O}/vistas/{N}_guias_IA_pivotes.png', None)]:
        im = Image.open(src_png).convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
        bg = bg.convert('RGB'); bbx = Image.eval(bg.convert('L'), lambda v: 255 - v).getbbox()
        if bbx: bg = bg.crop((max(0, bbx[0] - 40), max(0, bbx[1] - 40), min(bg.width, bbx[2] + 40), min(bg.height, bbx[3] + 40)))
        if bg.width > 1600: bg = bg.resize((1600, int(bg.height * 1600 / bg.width)), Image.LANCZOS)
        bg.save(dst)
    # rig
    rig = dict(personaje=N, lienzo=[c.W, c.H], convencion='_D = derecha del personaje (izquierda de la imagen); _I = izquierda del personaje',
               orden_z=c.z, piezas=[])
    for nm in c.z:
        p = c.parts[nm]; o = c.out[nm]
        rig['piezas'].append(dict(nombre=nm, padre=p.get('parent'), pivote=list(p['pivot']), bbox=o['bbox'],
                                  archivo_svg=f'partes/{N}/{N}_{nm}.svg', archivo_png=f'partes/{N}/{N}_{nm}.png',
                                  area_px=o['area'], zona_reconstruida_IA_px=o['recon_area'],
                                  zona_reconstruida_IA_pct=round(100 * o['recon_area'] / max(1, o['area']), 1),
                                  que_se_reconstruyo=recon_txt(N, nm) if o['recon_area'] > 150 else None,
                                  capas=[l[0] for l in o['layers']] + (['textura_raster'] if o['tex'] else []) + (['lineas'] if o['lines'] else [])))
    rig['articulaciones'] = jt
    json.dump(rig, open(f'{O}/rig/{N}_rig.json', 'w'), ensure_ascii=False, indent=1)
    qa = dict(personaje=N, vector=dict(**mv, **svg_stats(f'{O}/{N}_vector.svg')), capas=dict(**ml, **svg_stats(f'{O}/{N}_layers.svg')),
              piezas=len(c.z), dedos_mano=[nm for nm in c.z if nm.startswith('dedo_') and 'pie' not in nm] + [nm for nm in c.z if nm.startswith('pulgar')],
              dedos_pie=[nm for nm in c.z if nm.startswith('dedo_pie')],
              articulaciones_peor_hueco_pct=max(j['hueco_max_pct'] for j in jt),
              articulaciones_sin_hueco=sum(1 for j in jt if j['hueco_max_pct'] < 0.5), articulaciones_total=len(jt))
    json.dump(qa, open(f'{O}/rig/{N}_control_calidad.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(qa, ensure_ascii=False))

if __name__ == '__main__':
    main(sys.argv[1])
