# Objetos de casa para los ejercicios con peso corporal y mochila (v162): mochila, mesa firme, escalón, toalla y garrafón.
# Coordenadas de three (y arriba, z al frente). Uso: python3 tools/blender/casa2_build.py  -> public/anim/modelos/casa2.glb
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comun.py')).read())
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'public', 'anim', 'modelos', 'casa2.glb')

TELA = mat('mochila_tela', (.03, .036, .048), .85, 0.0)        # lona azul marino casi negra
TELA2 = mat('mochila_bolsa', (.05, .058, .075), .85, 0.0)      # bolsa del frente, un tono arriba
ESPALDA = mat('mochila_espalda', (.09, .095, .105), .9, 0.0)   # respaldo acolchado gris
CIERRE = mat('rojo_app', (.67, .045, .025), .4, .05)           # cierres en el rojo de la app
HULE = mat('hule', (.012, .012, .013), .8, 0.0)
MADERA = mat('madera_mesa', (.2, .12, .06), .55, 0.0)          # mismo tono que la cama
MADERA_OSC = mat('madera', (.12, .06, .028), .6, 0.0)
TOALLA = mat('toalla', (.16, .27, .38), .95, 0.0)
TOALLA_R = mat('toalla_raya', (.55, .58, .6), .95, 0.0)
JUG = mat('garrafon', (.78, .86, .92), .2, 0.0)
JUG.blend_method = 'BLEND'; JUG.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .62
TAPA = mat('tapa_azul', (.05, .2, .62), .4, 0.0)

# ---------------- MOCHILA: espalda en -z (la que va contra el cuerpo), asa arriba, origen en el centro ----------------
P = 'mochila'; W, H, D = .30, .42, .15
rbox(P, TELA, (0, 0, 0), (W, H, D), .055)
rbox(P, ESPALDA, (0, .01, -D / 2 - .008), (W - .05, H - .08, .024), .012)                 # respaldo acolchado
for sx in (-1, 1): rbox(P, ESPALDA, (sx * .055, .02, -D / 2 - .02), (.07, H - .14, .012), .006)   # canales de ventilación
rbox(P, TELA2, (0, -.075, D / 2 + .018), (W - .06, .2, .05), .03)                        # bolsa del frente
rbox(P, CIERRE, (0, .025, D / 2 + .044), (W - .1, .008, .006), .003)                      # cierre de la bolsa
rbox(P, HULE, (.07, .02, D / 2 + .05), (.012, .03, .006), .003)                           # jalador
# cierre principal: arco sobre el frente de arriba de un costado al otro
arc = [(-W / 2 + .012, -.06, D / 2 - .03), (-W / 2 + .012, H / 2 - .07, D / 2 - .03), (-W / 2 + .05, H / 2 - .012, D / 2 - .035),
       (W / 2 - .05, H / 2 - .012, D / 2 - .035), (W / 2 - .012, H / 2 - .07, D / 2 - .03), (W / 2 - .012, -.06, D / 2 - .03)]
tube_curve(P, CIERRE, arc, .0045, .03)
# asa de arriba (de aquí se agarra en el curl y en las elevaciones)
tube_curve(P, HULE, [(-.105, H / 2 - .012, -.035), (-.1, H / 2 + .065, -.035), (.1, H / 2 + .065, -.035), (.105, H / 2 - .012, -.035)], .009, .022)
# anclas de los tirantes (los tirantes los dibuja el visor siguiendo los hombros)
for sx in (-1, 1):
    rbox(P, HULE, (sx * .07, H / 2 - .045, -D / 2 - .022), (.05, .03, .014), .004)
    rbox(P, HULE, (sx * .12, -H / 2 + .04, -D / 2 - .012), (.04, .03, .02), .004)
# compresión de los costados
for sx in (-1, 1): rbox(P, HULE, (sx * (W / 2 + .002), -.06, 0), (.008, .018, D - .04), .003)

# ---------------- MESA firme: 1.20 x 0.70, 75 cm de alto; origen al centro en el piso ----------------
P = 'mesa'; MX, MZ, MH, TT = .6, .35, .75, .035
rbox(P, MADERA, (0, MH - TT / 2, 0), (MX * 2, TT, MZ * 2), .008)
for sx in (-1, 1):
    for sz in (-1, 1):
        rbox(P, MADERA_OSC, (sx * (MX - .06), (MH - TT) / 2, sz * (MZ - .06)), (.055, MH - TT, .055), .006)
        rbox(P, HULE, (sx * (MX - .06), .004, sz * (MZ - .06)), (.06, .008, .06), .002)
for sz in (-1, 1): rbox(P, MADERA_OSC, (0, MH - TT - .045, sz * (MZ - .06)), (MX * 2 - .17, .09, .025), .004)   # faldón
for sx in (-1, 1): rbox(P, MADERA_OSC, (sx * (MX - .06), MH - TT - .045, 0), (.025, .09, MZ * 2 - .17), .004)

# ---------------- ESCALÓN de madera con tapete antiderrapante: 62 x 30, 14 cm; origen en el piso al centro ----------------
P = 'escalon'; EH = .14
rbox(P, MADERA, (0, (EH - .006) / 2, 0), (.62, EH - .006, .3), .01)
rbox(P, HULE, (0, EH - .003, 0), (.6, .006, .28), .003)
for k in range(-4, 5): rbox(P, HULE, (k * .066, EH + .001, 0), (.012, .003, .26), .001)    # estrías del tapete

# ---------------- TOALLA doblada (se usa una o dos): origen al centro en el piso ----------------
P = 'toalla'
rbox(P, TOALLA, (0, .006, 0), (.34, .012, .22), .006)
for sz in (-1, 1): rbox(P, TOALLA_R, (0, .0065, sz * .085), (.342, .0125, .018), .005)

# ---------------- GARRAFÓN de 5 L con asa: origen en el centro del asa (donde va la mano), asa a lo largo de z ----------------
P = 'garrafon'
rbox(P, JUG, (0, -.195, .015), (.14, .25, .2), .035)
cyl(P, JUG, (0, -.08, .095), (0, -.06, .095), .02, 20)                                    # cuello (al frente del asa)
cyl(P, TAPA, (0, -.064, .095), (0, -.046, .095), .023, 24)                                # tapa azul
tube_curve(P, JUG, [(0, -.075, -.066), (0, .0, -.068), (0, .0, .066), (0, -.075, .064)], .011, .022)   # asa de 13 cm (cabe la mano completa); el origen queda en su centro
exportar(['mochila', 'mesa', 'escalon', 'toalla', 'garrafon'], OUT)
