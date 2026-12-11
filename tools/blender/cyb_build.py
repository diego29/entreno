# Patada de glúteo en máquina tipo Cybex (fotos de Diego, dic 2026). Coordenadas three del visor: el usuario mira a +z (hacia la
# torre), su derecha es -x. Marco crema de Cybex con tapicería negra. El usuario se para sobre la pierna derecha, inclinado hacia
# adelante con el abdomen en el cojín de pecho (inclinado), los antebrazos en los dos cojines de codos y las manos en los puños
# verticales; la pierna IZQUIERDA empuja hacia atrás el rodillo que queda detrás del muslo, arriba de la rodilla.
# El brazo de la máquina gira sobre el eje de la cadera (lado izquierdo, por fuera) con la leva grande redonda; el cable sale de la
# leva hacia la polea de arriba de la torre y baja a la pila.
# Origen: piso, debajo del centro de la cadera, a la altura (z) de la articulación de la cadera.
# Piezas:
#   cyb_marco  fijo (base, torre, poste del eje, viga de arriba, camisas de los postes de los codos)
#   cyb_carro  bloque que sube y baja en el poste del eje (origen en el eje)
#   cyb_brazo  leva + brazo que gira en x (origen en el eje; a 0° cuelga hacia -y; la manga del ajuste es vertical en z = -.125)
#   cyb_rodillo rodillo + tubo de ajuste (origen en el centro del rodillo; el tubo sube hacia +y dentro del brazo)
#   cyb_codos  cojines de codos, puños y postes (origen arriba del cojín, al frente del poste; los postes bajan 1 m)
#   cyb_pecho  cojín de pecho inclinado con su poste (origen al centro de la cara del cojín; a lo largo +y; el cojín y el poste quedan hacia +z)
#   cyb_placa  una placa de la pila (el visor la repite)
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comun.py')).read())
OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/cyb.glb'
CREAM = mat('crema_cybex', (.80, .77, .66), .42, .15)
BEIGE = mat('crema_oscuro', (.66, .63, .54), .5, .1)
UPH = mat('vinil_negro', (.02, .02, .022), .55, 0.0)
XR = .46                     # rieles de la base
TZ = 1.14                    # centro de la pila (al frente del usuario)
PX = .47                     # poste del eje (lado izquierdo, por fuera)
P = 'cyb_marco'
# ---------- base: dos rieles a lo largo, travesaño de adelante (bajo la torre) y dos travesaños bajos ----------
for sx in (-1, 1):
    sweep(P, CREAM, [(sx * XR, .035, -.34), (sx * XR, .035, TZ + .2)], .035, .035, .008, YD)
    for z in (-.34, TZ + .2): rbox(P, RUBBER, (sx * XR, .005, z), (.09, .01, .09), .003)
for z in (TZ + .16, .48, .86):
    sweep(P, CREAM, [(-XR + .03, .035, z), (XR - .03, .035, z)], .035, .03, .008, YD)
# ---------- torre: dos postes, tapa, guías cromadas, base de la pila, polea de arriba y placa con instrucciones ----------
TH = 1.82
for sx in (-1, 1):
    sweep(P, CREAM, [(sx * .25, .06, TZ), (sx * .25, TH, TZ)], .04, .04, .01, ZD)
    cyl(P, CHROME, (sx * .085, .1, TZ), (sx * .085, TH - .06, TZ), .011, 16)
rbox(P, CREAM, (0, TH + .03, TZ), (.62, .06, .14), .01)
rbox(P, BLACK, (0, .09, TZ), (.36, .05, .16), .006)
for sx in (-1, 1): rbox(P, RUBBER, (sx * .085, .125, TZ), (.05, .02, .05), .004)
rbox(P, CREAM, (0, TH - .07, TZ - .06), (.16, .12, .05), .006)              # soporte de la polea
wheel(P, (0, TH - .07, TZ - .06), .065, .025, XD)
rbox(P, WHITE, (-.25, 1.05, TZ - .046), (.07, .3, .004), .002)               # placa de instrucciones (sin imágenes)
rbox(P, BLACK, (0, TH + .03, TZ - .072), (.2, .035, .004), .002)             # placa del logo
rbox(P, RED, (-.06, TH + .03, TZ - .075), (.05, .012, .003), .001)
# ---------- poste del eje (por fuera de la pierna izquierda) y viga de arriba hasta la torre ----------
TOP = 1.48
sweep(P, CREAM, [(PX, .06, 0), (PX, TOP, 0)], .045, .04, .01, ZD)
rbox(P, CREAM, (PX, .05, 0), (.12, .03, .16), .006)
sweep(P, CREAM, [(PX, TOP, -.03), (PX, TOP, .2), (.25, TOP, TZ - .05), (.25, TH - .2, TZ)], .035, .035, .008, YD, fil=[0, .1, .1, 0])
for y in (.7, 1.25): rbox(P, BLACK, (PX + .047, y, 0), (.006, .03, .05), .002)   # topes del carro
# ---------- camisas (fijas) de los postes de los codos y tirante al poste del eje ----------
for sx in (-1, 1):
    sweep(P, CREAM, [(sx * .3, .06, .48), (sx * .3, .58, .48)], .03, .03, .006, ZD)
    rbox(P, CREAM, (sx * .3, .6, .48), (.075, .04, .075), .006)
    cyl(P, BLACK, (sx * .3 + sx * .035, .53, .48), (sx * .3 + sx * .075, .53, .48), .018, 18)   # perilla del ajuste
sweep(P, CREAM, [(.3, .4, .48), (PX, .4, .05)], .025, .025, .006, YD)
# ---------- carro del eje: bloque en el poste, chumacera y flecha hacia adentro ----------
P = 'cyb_carro'
rbox(P, CREAM, (PX, 0, 0), (.11, .16, .12), .01)
cyl(P, GREY, (PX - .055, 0, 0), (PX - .085, 0, 0), .05, 28)
cyl(P, CHROME, (PX - .085, 0, 0), (.27, 0, 0), .02, 20)
cyl(P, RED, (PX + .055, -.05, 0), (PX + .09, -.05, 0), .016, 16)
# ---------- brazo: leva redonda (por fuera), placa del brazo y manga del ajuste ----------
P = 'cyb_brazo'
XL = .29
cyl(P, CREAM, (.345, 0, 0), (.375, 0, 0), .155, 64)                          # leva
cyl(P, BEIGE, (.343, 0, 0), (.377, 0, 0), .12, 48)
cyl(P, BLACK, (.355, 0, 0), (.365, 0, 0), .158, 64)                          # canal del cable
cyl(P, GREY, (.33, 0, 0), (.27, 0, 0), .045, 28)                             # maza
sweep(P, CREAM, [(XL, .03, .07), (XL, -.06, .04), (XL, -.15, -.125)], .035, .02, .008, XD, fil=.05)
sweep(P, CREAM, [(XL, -.14, -.125), (XL, -.22, -.125)], .03, .03, .006, XD)  # manga del tubo de ajuste
cyl(P, RED, (XL + .03, -.19, -.125), (XL + .065, -.19, -.125), .014, 16)      # perno del ajuste
rbox(P, ORANGE, (XL + .021, -.1, -.01), (.002, .05, .03), .001)
# ---------- rodillo detrás del muslo con su tubo de ajuste ----------
P = 'cyb_rodillo'
cyl(P, UPH, (XL - .03, 0, 0), (-.0, 0, 0), .055, 32)
cyl(P, GREY, (-.0, 0, 0), (-.006, 0, 0), .04, 24)
cyl(P, CHROME, (XL - .03, 0, 0), (XL + .01, 0, 0), .018, 16)
rbox(P, CREAM, (XL + .01, 0, 0), (.04, .07, .06), .008)
sweep(P, CREAM, [(XL, .02, 0), (XL, .2, .0)], .024, .024, .006, ZD)          # sube dentro de la manga del brazo
# ---------- cojines de codos con puños verticales al frente; postes que bajan dentro de las camisas ----------
P = 'cyb_codos'
PL = .36                                                                     # largo del cojín
for sx in (-1, 1):
    x = sx * .19
    rbox(P, UPH, (x, -.035, .0), (.12, .07, PL), .025)
    rbox(P, CREAM, (x, -.08, 0), (.1, .02, PL - .04), .004)
    cyl(P, CREAM, (x, -.08, PL / 2 - .02), (x, -.08, PL / 2 + .05), .016, 16)
    cyl(P, CREAM, (x, -.09, PL / 2 + .05), (x, .05, PL / 2 + .05), .017, 18)
    cyl(P, RUBBER, (x, .03, PL / 2 + .05), (x, .19, PL / 2 + .05), .021, 24) # puño vertical
    cyl(P, BLACK, (x, .19, PL / 2 + .05), (x, .2, PL / 2 + .05), .025, 24)
sweep(P, CREAM, [(-.3, -.1, 0.0), (.3, -.1, 0.0)], .025, .025, .006, YD)
for sx in (-1, 1): sweep(P, CREAM, [(sx * .3, -.09, .0), (sx * .3, -1.0, .0)], .022, .022, .005, ZD)
# ---------- cojín de pecho inclinado con su poste ----------
P = 'cyb_pecho'
rbox(P, UPH, (0, 0, .035), (.24, .36, .07), .03)
rbox(P, CREAM, (0, 0, .077), (.18, .3, .015), .004)
sweep(P, CREAM, [(0, 0, .085), (0, 0, 1.25)], .03, .03, .007, XD)
P = 'cyb_placa'
rbox(P, BLACK, (0, 0, 0), (.32, .032, .15), .004)
cyl(P, CHROME, (0, .016, 0), (0, .02, 0), .012, 12)
exportar(('cyb_marco', 'cyb_carro', 'cyb_brazo', 'cyb_rodillo', 'cyb_codos', 'cyb_pecho', 'cyb_placa'), OUT)
