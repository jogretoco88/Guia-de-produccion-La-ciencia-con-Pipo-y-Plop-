"""Especificacion de piezas, semillas, cortes y reconstrucciones.
Lado _D = derecha del personaje (izquierda de la imagen); _I = izquierda del personaje."""

import os
ORIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "originales")

def seg(*pts):
    return list(pts)

def arm(side, sh, el, wr, up_seed, fore_seed, palm_seeds, fingers, thumb, knuckle, thumb_bar, rsh=80, hl=170, piv=None, cut=None):
    """fingers: lista [(nombre, eje_seed, pivot, r)] ; thumb: (eje_seed, pivot, r).
    piv: pivote del hombro (y centro de la tapa reconstruida) si no coincide con sh."""
    P = []
    pv = piv or sh
    P.append(dict(n=f'brazo_superior_{side}', mat='piel', parent='torso', pivot=pv, seeds=[up_seed]))
    P.append(dict(n=f'antebrazo_{side}', mat='piel', parent=f'brazo_superior_{side}', pivot=el, seeds=[fore_seed]))
    P.append(dict(n=f'mano_{side}', mat='piel', parent=f'antebrazo_{side}', pivot=wr, seeds=palm_seeds))
    P.append(dict(n=f'pulgar_{side}', mat='piel', parent=f'mano_{side}', pivot=thumb[1], seeds=[thumb[0]]))
    for nm, sd, fp, r in fingers:
        P.append(dict(n=f'{nm}_{side}', mat='piel', parent=f'mano_{side}', pivot=fp, seeds=[sd]))
    for q in P: q['grp'] = f'brazo_{side}'
    J = [dict(a=f'brazo_superior_{side}', b=f'antebrazo_{side}', p=el, axis=(wr[0] - sh[0], wr[1] - sh[1]), hl=hl),
         dict(a=f'antebrazo_{side}', b=f'mano_{side}', p=wr, axis=(wr[0] - el[0], wr[1] - el[1]), hl=hl * 0.8),
         dict(a=f'mano_{side}', b=f'pulgar_{side}', p=thumb[1], r=thumb[2])]
    for nm, sd, fp, r in fingers:
        J.append(dict(a=f'mano_{side}', b=f'{nm}_{side}', p=fp, r=r))
    R = [(f'brazo_superior_{side}', ('disk', pv[0], pv[1], rsh))]  # hombro reconstruido bajo el torso
    if cut:  # sin tapa por encima de la esquina del hombro (no asoma junto al cuello al girar)
        q = rsh + 6
        R = [(f'brazo_superior_{side}', ('and', ('disk', pv[0], pv[1], rsh),
                                          ('poly', [(pv[0] - q, pv[1] - cut), (pv[0] + q, pv[1] - cut), (pv[0] + q, pv[1] + q), (pv[0] - q, pv[1] + q)])))]
    return P, J, [knuckle, thumb_bar], R

def leg(side, hip, knee, ankle, thigh_seed, shin_seed, foot_seeds, toes, toe_bars, rhip=110):
    P = [dict(n=f'muslo_{side}', mat='piel', parent='torso', pivot=hip, seeds=[thigh_seed]),
         dict(n=f'pierna_{side}', mat='piel', parent=f'muslo_{side}', pivot=knee, seeds=[shin_seed]),
         dict(n=f'pie_{side}', mat='piel', parent=f'pierna_{side}', pivot=ankle, seeds=foot_seeds)]
    J = [dict(a=f'muslo_{side}', b=f'pierna_{side}', p=knee, axis=(0, 1), hl=170),
         dict(a=f'pierna_{side}', b=f'pie_{side}', p=ankle, axis=(0, 1), hl=170)]
    B = list(toe_bars)
    for nm, sd, pv, r, ax in toes:
        P.append(dict(n=f'{nm}_{side}', mat='piel', parent=f'pie_{side}', pivot=pv, seeds=[sd]))
        J.append(dict(a=f'pie_{side}', b=f'{nm}_{side}', p=pv, r=r, axis=ax, hl=r * 1.25))
    for q in P: q['grp'] = f'pierna_{side}'
    R = [(f'muslo_{side}', ('cap', hip[0], hip[1], rhip))]  # cadera reconstruida bajo el torso
    return P, J, B, R

# ============================================================== PLOP
def plop():
    parts, joints, bars, recon, gbars = [], [], [], [], []
    parts += [dict(n='antena_D', mat='piel', parent='cabeza', pivot=(1050, 262), seeds=[seg((1042, 205), (1047, 245))]),
              dict(n='antena_I', mat='piel', parent='cabeza', pivot=(1292, 262), seeds=[seg((1312, 200), (1296, 245))])]
    recon += [('antena_D', ('poly', [(1036, 240), (1062, 240), (1066, 300), (1032, 300)])),
              ('antena_I', ('poly', [(1280, 240), (1306, 240), (1308, 300), (1276, 300)]))]
    for side, data in [('D', dict(sh=(792, 905), el=(682, 1090), wr=(676, 1298),
                                  up=seg((790, 905), (700, 1060)), fo=seg((682, 1125), (676, 1265)),
                                  palm=[seg((640, 1320), (705, 1320)), seg((610, 1345), (690, 1345))],
                                  fingers=[('dedo_1', seg((671, 1392), (668, 1462)), (671, 1372), 27),
                                           ('dedo_2', seg((624, 1388), (625, 1452)), (624, 1370), 19),
                                           ('dedo_3', seg((585, 1385), (588, 1440)), (585, 1368), 18)],
                                  thumb=(seg((738, 1362), (736, 1386)), (735, 1346), 26),
                                  knuckle=[(545, 1366), (705, 1362)], tbar=[(703, 1362), (778, 1326)], piv=(812, 890))),
                       ('I', dict(sh=(1545, 905), el=(1652, 1090), wr=(1660, 1298),
                                  up=seg((1545, 905), (1640, 1060)), fo=seg((1652, 1125), (1660, 1265)),
                                  palm=[seg((1625, 1320), (1700, 1320)), seg((1650, 1345), (1730, 1345))],
                                  fingers=[('dedo_1', seg((1662, 1398), (1662, 1475)), (1662, 1374), 29),
                                           ('dedo_2', seg((1720, 1392), (1720, 1452)), (1720, 1372), 19),
                                           ('dedo_3', seg((1757, 1385), (1755, 1428)), (1756, 1370), 15)],
                                  thumb=(seg((1590, 1362), (1590, 1388)), (1592, 1346), 26),
                                  knuckle=[(1622, 1366), (1795, 1368)], tbar=[(1624, 1364), (1546, 1326)], piv=(1540, 890)))]:
        d = data
        P, J, B, R = arm(side, d['sh'], d['el'], d['wr'], d['up'], d['fo'], d['palm'], d['fingers'], d['thumb'], d['knuckle'], d['tbar'], rsh=40, piv=d['piv'], cut=24)
        parts += P; joints += J; gbars += B; recon += R
    for side, d in [('D', dict(hip=(985, 1468), knee=(985, 1540), ank=(985, 1608),
                               th=seg((985, 1480), (985, 1520)), sh=seg((985, 1556), (985, 1592)),
                               ft=[seg((890, 1625), (1010, 1625)), seg((1075, 1640), (1085, 1700))],
                               toes=[('dedo_pie_1', seg((990, 1700), (985, 1728)), (990, 1684), 46, (0, 1)),
                                     ('dedo_pie_2', seg((897, 1688), (893, 1716)), (900, 1668), 34, (0, 1)),
                                     ('dedo_pie_3', seg((838, 1667), (806, 1686)), (848, 1660), 26, (-1, 0.6))],
                               bars=[[(1036, 1684), (1052, 1725)]])),
                    ('I', dict(hip=(1345, 1468), knee=(1345, 1540), ank=(1345, 1608),
                               th=seg((1345, 1480), (1345, 1520)), sh=seg((1345, 1556), (1345, 1592)),
                               ft=[seg((1250, 1630), (1470, 1625)), seg((1235, 1650), (1240, 1700))],
                               toes=[('dedo_pie_1', seg((1330, 1698), (1332, 1730)), (1330, 1680), 50, (0, 1)),
                                     ('dedo_pie_2', seg((1432, 1682), (1440, 1708)), (1432, 1664), 36, (0, 1)),
                                     ('dedo_pie_3', seg((1508, 1660), (1532, 1680)), (1500, 1652), 26, (1, 0.6))],
                               bars=[[(1282, 1682), (1266, 1726)]]))]:
        P, J, B, R = leg(side, d['hip'], d['knee'], d['ank'], d['th'], d['sh'], d['ft'], d['toes'], d['bars'])
        parts += P; joints += J; gbars += B; recon += R
    # pliegue de la axila (trazo discontinuo en el dibujo): frontera entre brazo y torso
    axD = [(845, 842), (833, 858), (825, 868), (819, 880), (816, 900), (810, 925), (803, 945), (798, 965), (797, 990), (801, 1020), (807, 1042)]
    axI = [(1510, 836), (1521, 851), (1529, 862), (1536, 880), (1545, 900), (1550, 925), (1554, 950), (1555, 975), (1553, 1000), (1549, 1020), (1544, 1040)]
    bars += [axD, axI]
    # costuras: el torso queda a un lado del pliegue y el brazo al otro, con el trazo completo en ambas piezas
    seams = [dict(line=axD, a='torso', b='brazo_superior_D', side_a=1, b_from=2),
             dict(line=axI, a='torso', b='brazo_superior_I', side_a=-1, b_from=2)]
    parts += [dict(n='torso', mat='piel', parent=None, pivot=(1170, 1440),
                   seeds=[seg((860, 960), (900, 1000)), seg((1460, 960), (1480, 1000)), seg((1100, 1030), (1240, 1030)),
                          seg((850, 1150), (1490, 1150)), seg((850, 1380), (1490, 1380)), seg((1000, 1460), (1340, 1460)),
                          seg((800, 1250), (1540, 1250))])]
    recon += [('torso', ('poly', [(800, 900), (860, 800), (1000, 760), (1340, 760), (1480, 800), (1540, 900), (1540, 1000), (800, 1000)])),
              ('torso', ('region', 'pajarita_nudo')), ('torso', ('region', 'pajarita_lazo_D')), ('torso', ('region', 'pajarita_lazo_I'))]
    parts += [dict(n='cabeza', mat='piel', parent='torso', pivot=(1170, 830),
                   seeds=[seg((700, 500), (800, 350)), seg((1170, 330), (1170, 440)), seg((1650, 500), (1550, 350)),
                          seg((800, 700), (1560, 700)), seg((1170, 600), (1170, 640)), seg((650, 600), (760, 600)), seg((1600, 600), (1700, 600))])]
    recon += [('cabeza', ('headbottom', 'cabeza', ('regions', ['pajarita_nudo', 'pajarita_lazo_D', 'pajarita_lazo_I'])))]
    parts += [dict(n='ojo_D', mat='esclera', parent='cabeza', pivot=(962, 515), eye=True,
                   seeds=[seg((960, 505), (962, 520)), seg((955, 575), (965, 575)), seg((886, 512), (890, 512)), seg((1058, 494), (1062, 494))]),
              dict(n='pupila_D', mat='pupila', parent='ojo_D', pivot=(962, 512), pupil_of='ojo_D'),
              dict(n='ojo_I', mat='esclera', parent='cabeza', pivot=(1372, 512), eye=True,
                   seeds=[seg((1370, 500), (1372, 515)), seg((1365, 572), (1375, 572)), seg((1296, 505), (1300, 505)), seg((1458, 515), (1462, 515))]),
              dict(n='pupila_I', mat='pupila', parent='ojo_I', pivot=(1372, 508), pupil_of='ojo_I'),
              dict(n='parpado_superior_D', mat='piel', parent='cabeza', pivot=(970, 470), zone=[(842, 505), (842, 440), (875, 388), (970, 366), (1065, 376), (1106, 420), (1106, 505)], lid_of='ojo_D'),
              dict(n='parpado_superior_I', mat='piel', parent='cabeza', pivot=(1370, 465), zone=[(1236, 500), (1238, 430), (1272, 384), (1370, 362), (1466, 376), (1508, 420), (1508, 500)], lid_of='ojo_I'),
              dict(n='parpado_inferior_D', mat='lineas', parent='cabeza', pivot=(965, 600), zone=[(842, 580), (1102, 568), (1102, 640), (842, 640)], lines=True),
              dict(n='parpado_inferior_I', mat='lineas', parent='cabeza', pivot=(1372, 600), zone=[(1236, 570), (1506, 578), (1506, 640), (1236, 640)], lines=True),
              dict(n='boca', mat='lineas', parent='cabeza', pivot=(1175, 680), zone=[(770, 615), (1000, 650), (1175, 662), (1350, 650), (1590, 612), (1590, 682), (1350, 712), (1175, 722), (1000, 712), (770, 682)], lines=True),
              dict(n='menton', mat='lineas', parent='cabeza', pivot=(1175, 742), zone=[(1050, 715), (1300, 715), (1300, 770), (1050, 770)], lines=True)]
    parts += [dict(n='pajarita_lazo_D', mat='pajarita', parent='pajarita_nudo', pivot=(1110, 900), seeds=[seg((960, 850), (1000, 900)), seg((970, 980), (1050, 930))]),
              dict(n='pajarita_lazo_I', mat='pajarita', parent='pajarita_nudo', pivot=(1235, 900), seeds=[seg((1380, 850), (1340, 900)), seg((1370, 980), (1300, 930))]),
              dict(n='pajarita_nudo', mat='pajarita', parent='torso', pivot=(1170, 900), seeds=[seg((1170, 860), (1170, 945))])]
    recon += [('pajarita_lazo_D', ('and', ('disk', 1150, 900, 75), ('region', 'pajarita_nudo'))),
              ('pajarita_lazo_I', ('and', ('disk', 1195, 900, 75), ('region', 'pajarita_nudo')))]
    zorder = ['antena_D', 'antena_I']
    for s in 'DI':
        zorder += [f'brazo_superior_{s}', f'antebrazo_{s}', f'mano_{s}', f'pulgar_{s}', f'dedo_1_{s}', f'dedo_2_{s}', f'dedo_3_{s}']
    for s in 'DI':
        zorder += [f'muslo_{s}', f'pierna_{s}', f'pie_{s}', f'dedo_pie_1_{s}', f'dedo_pie_2_{s}', f'dedo_pie_3_{s}']
    zorder += ['torso', 'cabeza', 'ojo_D', 'pupila_D', 'ojo_I', 'pupila_I', 'parpado_superior_D', 'parpado_superior_I',
               'parpado_inferior_D', 'parpado_inferior_I', 'boca', 'menton', 'pajarita_lazo_D', 'pajarita_lazo_I', 'pajarita_nudo']
    return dict(name='Plop', src=os.path.join(ORIG, 'Plop_original.jpg'), parts=parts, joints=joints, bars=bars, gbars=gbars, recon=recon, zorder=zorder, seams=seams)

# ============================================================== PIPO
def pipo():
    parts, joints, bars, recon, gbars = [], [], [], [], []
    parts += [dict(n='oreja_D', mat='piel', parent='cabeza', pivot=(490, 525), seeds=[seg((400, 425), (455, 500))]),
              dict(n='oreja_I', mat='piel', parent='cabeza', pivot=(1598, 505), seeds=[seg((1690, 415), (1630, 480))])]
    bars += [[(470, 420), (497, 470), (486, 540), (478, 610)], [(1610, 405), (1590, 450), (1600, 520), (1612, 590)]]
    bars += [[(860, 893), (1000, 899), (1070, 901), (1140, 897), (1240, 890)]]  # borde inferior de la cabeza (tramo central tenue)
    recon += [('oreja_D', ('ellipse', 515, 520, 45, 80, 0)), ('oreja_I', ('ellipse', 1575, 500, 45, 80, 0))]
    for side, d in [('D', dict(sh=(690, 1000), el=(588, 1170), wr=(552, 1368),
                               up=seg((680, 1005), (600, 1150)), fo=seg((582, 1205), (556, 1340)),
                               palm=[seg((500, 1390), (590, 1388)), seg((470, 1405), (585, 1405))],
                               fingers=[('dedo_1', seg((562, 1440), (570, 1525)), (560, 1420), 28),
                                        ('dedo_2', seg((505, 1440), (512, 1515)), (505, 1420), 22),
                                        ('dedo_3', seg((462, 1436), (468, 1482)), (461, 1420), 16)],
                               thumb=(seg((626, 1420), (630, 1452)), (624, 1400), 26),
                               knuckle=[(430, 1418), (594, 1412)], tbar=[(592, 1410), (668, 1384)])),
                    ('I', dict(sh=(1405, 1000), el=(1508, 1170), wr=(1545, 1368),
                               up=seg((1412, 1005), (1495, 1150)), fo=seg((1514, 1205), (1540, 1340)),
                               palm=[seg((1505, 1390), (1595, 1390)), seg((1510, 1405), (1625, 1405))],
                               fingers=[('dedo_1', seg((1540, 1440), (1540, 1525)), (1540, 1420), 28),
                                        ('dedo_2', seg((1590, 1440), (1585, 1510)), (1590, 1420), 22),
                                        ('dedo_3', seg((1632, 1436), (1628, 1475)), (1632, 1420), 16)],
                               thumb=(seg((1468, 1420), (1465, 1452)), (1470, 1400), 26),
                               knuckle=[(1501, 1414), (1665, 1418)], tbar=[(1503, 1412), (1424, 1384)]))]:
        P, J, B, R = arm(side, d['sh'], d['el'], d['wr'], d['up'], d['fo'], d['palm'], d['fingers'], d['thumb'], d['knuckle'], d['tbar'], rsh=72, hl=150)
        parts += P; joints += J; gbars += B; recon += R
    for side, d in [('D', dict(hip=(890, 1470), knee=(890, 1552), ank=(890, 1628),
                               th=seg((890, 1490), (890, 1530)), sh=seg((890, 1570), (890, 1612)),
                               ft=[seg((800, 1655), (960, 1650)), seg((975, 1690), (985, 1720))],
                               toes=[('dedo_pie_1', seg((920, 1728), (915, 1758)), (920, 1712), 46, (0, 1)),
                                     ('dedo_pie_2', seg((818, 1718), (806, 1746)), (822, 1702), 32, (0, 1)),
                                     ('dedo_pie_3', seg((745, 1700), (706, 1722)), (758, 1692), 26, (-1, 0.5))],
                               bars=[[(966, 1714), (996, 1752)]])),
                    ('I', dict(hip=(1212, 1470), knee=(1212, 1552), ank=(1212, 1628),
                               th=seg((1212, 1490), (1212, 1530)), sh=seg((1212, 1570), (1212, 1612)),
                               ft=[seg((1150, 1660), (1330, 1655)), seg((1115, 1690), (1120, 1730))],
                               toes=[('dedo_pie_1', seg((1182, 1722), (1182, 1758)), (1182, 1708), 46, (0, 1)),
                                     ('dedo_pie_2', seg((1295, 1715), (1300, 1742)), (1292, 1700), 32, (0, 1)),
                                     ('dedo_pie_3', seg((1364, 1702), (1396, 1722)), (1355, 1690), 26, (1, 0.5))],
                               bars=[[(1136, 1710), (1118, 1756)]]))]:
        P, J, B, R = leg(side, d['hip'], d['knee'], d['ank'], d['th'], d['sh'], d['ft'], d['toes'], d['bars'], rhip=100)
        parts += P; joints += J; gbars += B; recon += R
    parts += [dict(n='torso', mat='piel', parent=None, pivot=(1050, 1470),
                   seeds=[seg((800, 1350), (1300, 1350)), seg((900, 1440), (1200, 1440)), seg((720, 1290), (740, 1290)), seg((1370, 1290), (1390, 1290)), seg((1005, 925), (1075, 925))])]
    recon += [('torso', ('region', 'chaleco')), ('torso', ('region', 'boton_1')), ('torso', ('region', 'boton_2')),
              ('torso', ('poly', [(700, 1000), (700, 900), (760, 850), (860, 805), (1050, 790), (1240, 805), (1340, 850), (1400, 900), (1400, 1000)]))]
    parts += [dict(n='chaleco', mat='chaleco', parent='torso', pivot=(1045, 885),
                   seeds=[seg((760, 950), (760, 1220)), seg((900, 1000), (900, 1250)), seg((1300, 950), (1300, 1250)), seg((1180, 1000), (1180, 1250)), seg((1060, 1260), (1300, 1270)), seg((1088, 1111), (1120, 1111))]),
              dict(n='boton_1', mat='boton', parent='chaleco', pivot=(1100, 1036), seeds=[seg((1090, 1036), (1110, 1036))]),
              dict(n='boton_2', mat='boton', parent='chaleco', pivot=(1104, 1186), seeds=[seg((1094, 1186), (1114, 1186))])]
    recon += [('chaleco', ('region', 'boton_1')), ('chaleco', ('region', 'boton_2')),
              ('chaleco', ('and', ('disk', 744, 880, 16), ('region', 'cabeza'))), ('chaleco', ('and', ('disk', 1343, 880, 16), ('region', 'cabeza')))]
    parts += [dict(n='cabeza', mat='piel', parent='torso', pivot=(1050, 880),
                   seeds=[seg((1050, 400), (1050, 470)), seg((560, 700), (900, 720)), seg((1200, 720), (1540, 700)), seg((1050, 600), (1050, 660)),
                          seg((900, 830), (1200, 830)), seg((540, 520), (560, 600)), seg((1540, 520), (1560, 600)), seg((800, 400), (1300, 400))])]
    parts += [dict(n='ojo_D', mat='esclera', parent='cabeza', pivot=(730, 560), eye=True,
                   seeds=[seg((730, 552), (732, 568)), seg((630, 575), (640, 575)), seg((815, 558), (822, 558))]),
              dict(n='pupila_D', mat='pupila', parent='ojo_D', pivot=(730, 560), pupil_of='ojo_D'),
              dict(n='ojo_I', mat='esclera', parent='cabeza', pivot=(1378, 565), eye=True,
                   seeds=[seg((1376, 556), (1378, 572)), seg((1290, 585), (1294, 585)), seg((1452, 560), (1456, 560))]),
              dict(n='pupila_I', mat='pupila', parent='ojo_I', pivot=(1378, 565), pupil_of='ojo_I'),
              dict(n='parpado_superior_D', mat='piel', parent='cabeza', pivot=(730, 490), zone=[(614, 525), (622, 480), (660, 442), (720, 420), (790, 428), (840, 462), (866, 500), (866, 525)], lid_of='ojo_D'),
              dict(n='parpado_superior_I', mat='piel', parent='cabeza', pivot=(1375, 490), zone=[(1240, 525), (1252, 480), (1300, 440), (1370, 422), (1440, 435), (1476, 458), (1490, 490), (1490, 525)], lid_of='ojo_I'),
              dict(n='parpado_inferior_D', mat='lineas', parent='cabeza', pivot=(730, 660), zone=[(592, 600), (872, 590), (872, 698), (592, 698)], lines=True),
              dict(n='parpado_inferior_I', mat='lineas', parent='cabeza', pivot=(1378, 660), zone=[(1232, 600), (1518, 600), (1518, 698), (1232, 698)], lines=True),
              dict(n='boca', mat='lineas', parent='cabeza', pivot=(1050, 750), zone=[(570, 688), (800, 715), (1050, 735), (1300, 715), (1530, 686), (1530, 748), (1300, 772), (1050, 790), (800, 772), (570, 748)], lines=True),
              dict(n='menton', mat='lineas', parent='cabeza', pivot=(1050, 805), zone=[(950, 780), (1150, 780), (1150, 830), (950, 830)], lines=True)]
    zorder = ['oreja_D', 'oreja_I']
    for s in 'DI':
        zorder += [f'brazo_superior_{s}', f'antebrazo_{s}', f'mano_{s}', f'pulgar_{s}', f'dedo_1_{s}', f'dedo_2_{s}', f'dedo_3_{s}']
    for s in 'DI':
        zorder += [f'muslo_{s}', f'pierna_{s}', f'pie_{s}', f'dedo_pie_1_{s}', f'dedo_pie_2_{s}', f'dedo_pie_3_{s}']
    zorder += ['torso', 'chaleco', 'boton_1', 'boton_2', 'cabeza', 'ojo_D', 'pupila_D', 'ojo_I', 'pupila_I',
               'parpado_superior_D', 'parpado_superior_I', 'parpado_inferior_D', 'parpado_inferior_I', 'boca', 'menton']
    return dict(name='Pipo', src=os.path.join(ORIG, 'Pipo_original.jpg'), parts=parts, joints=joints, bars=bars, gbars=gbars, recon=recon, zorder=zorder)
