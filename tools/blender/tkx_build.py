# Extensión de tríceps TKO Achieve (fotos de Diego, dic 2026). Coordenadas three del visor: el usuario mira a +z, su derecha es -x.
# Como la del gym de Diego: torre TKO a la IZQUIERDA del usuario con la ranura del selector hacia el asiento (la misma torre del
# predicador TKO), asiento de silla gris en su poste, cojín de brazos redondo y largo que SUBE hacia el frente (28°) con los codos
# en el eje PV del extremo de arriba, cojín de pecho abajo del de brazos, un solo brazo móvil del lado de la torre (leva por fuera,
# cable a la polea del pie de la torre, contrapeso negro corto) y abajo un yugo en "U" que cruza por delante de las manos con dos
# puños verticales (neutros) con discos en las dos puntas. Base en "T" con barra de pies al frente.
# Piezas:
#   tkx_marco   : todo lo fijo (base, columna, bastidor, cojín de brazos, chumacera, polea, torre completa). Origen del visor.
#   tkx_pecho   : cojín de pecho; origen al centro de su cara de enfrente (el visor lo pega al pecho).
#   tkx_asiento : asiento de silla; origen al centro de la cara de arriba.   tkx_poste: poste de 1 m hacia -y.
#   tkx_brazo   : maza, leva, tubo y contrapeso; ejes propios: x = antebrazo (radial), y = hacia donde empujan las manos,
#                 z = x del mundo; origen en el eje.
#   tkx_mango   : tubo de adentro, yugo y puños (a lo largo de y); origen entre los puños, mismos ejes.
# La pila (placas que suben) la pone el visor con lf_pila.glb dentro de la torre, frente hacia el usuario.
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comun.py')).read())
OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/tkx.glb'
XD = (1, 0, 0); YD = (0, 1, 0); ZD = (0, 0, 1)
PV = V(0, 1.02, .50)                     # eje de los codos
UA = math.radians(28)                    # brazo: al frente, 28° arriba
U = V(0, math.sin(UA), math.cos(UA)); NU = V(0, math.cos(UA), -math.sin(UA))
RU = Matrix(((1, 0, 0), (0, NU.y, U.y), (0, NU.z, U.z)))    # local x -> x, y -> NU, z -> U
XA, XL = .36, .43                        # brazo móvil y leva (lado de la torre, izquierda del usuario)
TX, TZ, DX, DZ, H = .86, .30, .18, .25, 1.22
XF = TX - DX
GX = .165
P = 'tkx_marco'
# ---------- base en "T": riel al centro, travesaño a la torre, barra de pies al frente ----------
ZB0, ZB1 = -.34, .98
sweep(P, FRAME, [(0, .04, ZB0), (0, .04, ZB1)], .045, .035, .01, XD)
sweep(P, FRAME, [(.04, .04, TZ), (XF + .01, .04, TZ)], .04, .035, .01, ZD)
for z in (ZB0 + .02,):
    cyl(P, GREY, (0, .0, z), (0, .028, z), .055, 28); cyl(P, RUBBER, (0, -.001, z), (0, .006, z), .06, 28)
sweep(P, FRAME, [(-.36, .04, ZB1), (.36, .04, ZB1)], .04, .035, .01, ZD)
for sd in (-1, 1): cyl(P, GREY, (sd * .36, 0, ZB1), (sd * .36, .028, ZB1), .05, 24); cyl(P, RUBBER, (sd * .36, -.001, ZB1), (sd * .36, .006, ZB1), .055, 24)
cyl(P, CHROME, (-.2, .1, ZB1 - .1), (.2, .1, ZB1 - .1), .014, 16)                 # barra de pies
for sd in (-1, 1):
    cyl(P, RUBBER, (sd * .04, .1, ZB1 - .1), (sd * .19, .1, ZB1 - .1), .024, 24)
    sweep(P, FRAME, [(sd * .2, .04, ZB1 - .04), (sd * .2, .1, ZB1 - .1)], .015, .015, .004, XD)
# ---------- cojín de brazos: redondo y largo, sube 28° al frente; el codo queda en su extremo de arriba ----------
S0, S1, TP, WP = .05, -.17, .12, .60
PS = PV - NU * .085                                                     # cara de arriba bajo el codo
c = PS + U * ((S0 + S1) / 2) - NU * (TP / 2)
rboxM(P, UPH, Matrix.Translation(c) @ RU.to_4x4(), (WP, TP, S0 - S1), .055)
rboxM(P, GREY, Matrix.Translation(c - NU * (TP / 2 + .004)) @ RU.to_4x4(), (WP - .1, .012, S0 - S1 - .06), .003)
cb = PS + U * ((S0 + S1) / 2) - NU * (TP + .025)
rboxM(P, FRAME, Matrix.Translation(cb) @ RU.to_4x4(), (.44, .03, S0 - S1 - .04), .006)   # bastidor
# columna: del riel sube al bastidor (entre las piernas, al frente de las rodillas)
CZ = cb.z + .06
sweep(P, FRAME, [(0, .06, CZ + .25), (0, .5, CZ + .05), (0, cb.y - .02, cb.z)], .05, .045, .01, XD, fil=[0, .15, 0])
rbox(P, FRAME, (0, .045, CZ + .25), (.1, .03, .14), .006)
# travesaño a la placa del eje (lado de la torre) y placa del eje
sweep(P, FRAME, [(.1, cb.y - .005, cb.z), (XA - .06, cb.y - .005, cb.z)], .025, .025, .006, ZD)
A1 = PS + U * S1 - NU * (TP + .03); A2 = PS + U * S0 - NU * (TP + .03)
slab_zy(P, FRAME, [(PV.z + .055, PV.y + .045), (PV.z - .06, PV.y + .05), (cb.z - .06, cb.y - .02), (cb.z + .04, cb.y - .05)], .014, XA - .065)
cyl(P, GREY, (XA - .075, PV.y, PV.z), (XA - .045, PV.y, PV.z), .05, 28)          # chumacera
cyl(P, CHROME, (XA - .08, PV.y, PV.z), (XL + .03, PV.y, PV.z), .018, 20)         # eje
cyl(P, GREY, (XL + .03, PV.y, PV.z), (XL + .045, PV.y, PV.z), .03, 20)           # tuerca
# ---------- polea al pie de la torre: la leva baja el cable aquí y entra a la torre ----------
WY = .25
wheel(P, (XL + .04, WY, PV.z), .04, .02, ZD)
for sd in (-1, 1): rbox(P, FRAME, (XL + .05, WY, PV.z + sd * .021), (.09, .07, .006), .002)
sweep(P, FRAME, [(XL + .09, WY, PV.z), (XF + .005, WY, PV.z)], .02, .02, .005, ZD)
sweep(P, FRAME, [(XL + .05, .04, PV.z), (XL + .05, WY - .04, PV.z)], .02, .02, .005, XD)
sweep(P, FRAME, [(XL + .05, .04, PV.z), (XL + .05, .04, TZ + .06)], .02, .02, .005, XD)
cyl(P, BLACK, (XL, PV.y - .15, PV.z), (XL, WY, PV.z), .0045, 8)                  # cable: de la leva a la polea
cyl(P, BLACK, (XL + .04, WY - .04, PV.z), (XF + .01, WY - .04, PV.z), .0045, 8)   # y a la torre
# ---------- torre TKO (la del predicador) ----------
torre_tko(P, TX, TZ, DX, DZ, H)
# ---------- cojín de pecho (se pega al pecho, abajo del de brazos) ----------
P = 'tkx_pecho'
rbox(P, UPH, (0, .0, .04), (.30, .2, .08), .035)
rbox(P, GREY, (0, .0, .085), (.24, .15, .012), .004)
sweep(P, FRAME, [(0, -.03, .09), (0, -.05, .2), (0, -.16, .32)], .028, .028, .007, XD, fil=.05)
# ---------- asiento de silla gris (ancho atrás, angosto al frente) y su poste ----------
P = 'tkx_asiento'
sp = [(-.19, -.15), (.19, -.15), (.2, -.07), (.09, .05), (.08, .16), (-.08, .16), (-.09, .05), (-.2, -.07)]
pts = fillet_path([Vector((x, 0, z)) for (x, z) in sp + sp[:2]], .05, 6)[1:-1]
prism(P, SEATM, [(p.x, p.z) for p in pts], -.075, 0, .028, 4)
prism(P, GREY, [(p.x * .85, p.z * .85) for p in pts], -.09, -.075)
rbox(P, FRAME, (0, -.11, 0), (.12, .03, .12), .004)
P = 'tkx_poste'
sweep(P, FRAME, [(0, 0, 0), (0, -1.0, 0)], .034, .032, .007, XD)
rbox(P, BLACK, (0, -.45, 0), (.088, .008, .084), .003)
sweep(P, FRAME, [(0, -.46, 0), (0, -1.0, 0)], .042, .04, .008, XD)
rbox(P, FRAME, (0, -.98, 0), (.12, .04, .12), .006)
cyl(P, RED, (.04, -.52, 0), (.075, -.52, 0), .014, 18)                            # perno del asiento
# ---------- brazo móvil: maza, leva por fuera, tubo y contrapeso (origen en el eje) ----------
P = 'tkx_brazo'
YT = .135                                                                          # el yugo va 13.5 cm por delante de las palmas
cyl(P, FRAME, (0, 0, XA - .03), (0, 0, XA + .03), .05, 28)
cyl(P, FRAME, (0, 0, XL - .011), (0, 0, XL + .011), .15, 56)                      # leva
cyl(P, BLACK, (0, 0, XL - .006), (0, 0, XL + .006), .154, 56)
cyl(P, GREY, (0, 0, XL - .02), (0, 0, XL + .02), .04, 28)
tube_curve(P, FRAME, [(0, 0, XA), (.07, YT, XA), (.19, YT, XA)], .024, .05)
cyl(P, FRAME, (.17, YT, XA), (.2, YT, XA), .029, 24)                            # collarín del telescopio
cyl(P, CHROME, (.185, YT + .028, XA), (.185, YT + .045, XA), .008, 12)
rbox(P, ORANGE, (.16, YT, XA + .024), (.05, .026, .003), .002)
sweep(P, FRAME, [(0, 0, XA), (-.12, -.03, XA)], .02, .03, .006, ZD)              # brazo del contrapeso
cyl(P, BLACK, (-.15, -.03, XA - .01), (-.15, -.03, XA + .06), .06, 36)
cyl(P, CHROME, (-.15, -.03, XA + .06), (-.15, -.03, XA + .062), .016, 16)
# ---------- mango: tubo de adentro, yugo en "U" y puños verticales con discos (origen entre los puños) ----------
P = 'tkx_mango'
tube_curve(P, FRAME, [(-.12, YT, XA), (0, YT, XA), (0, YT, -GX - .03)], .019, .06)
cyl(P, GREY, (0, YT, -GX - .03), (0, YT, -GX - .045), .021, 20)                  # tapón
for sd in (-1, 1):
    z = sd * GX
    cyl(P, FRAME, (0, YT, z), (0, .085, z), .013, 16)                             # vástago (el puño gira en él)
    for y in (.075, -.075):
        cyl(P, FRAME, (0, y - .005, z), (0, y + .005, z), .045, 32)                # discos
        cyl(P, GREY, (0, y - .007, z), (0, y + .007, z), .02, 20)
    cyl(P, RUBBER, (0, .07, z), (0, -.07, z), .017, 24)                           # puño
exportar(('tkx_marco', 'tkx_pecho', 'tkx_asiento', 'tkx_poste', 'tkx_brazo', 'tkx_mango'), OUT)
