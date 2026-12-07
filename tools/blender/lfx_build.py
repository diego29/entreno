# Extensión de tríceps Life Fitness Pro2 (fotos de Diego, dic 2026). Coordenadas three del visor: el usuario mira a +z, su derecha
# es -x. Plateada con cojines azul marino (como la foto): asiento, cojín de pecho y cojín de brazos que sube 18° hacia el frente con
# los codos en el eje PV; una sola palanca del lado DERECHO del usuario con la leva grande plateada por fuera y contrapeso negro
# abajo; arriba un travesaño que cruza por delante de las manos con dos puños neutros. Torre Life Fitness a la IZQUIERDA con el
# frente hacia el asiento (la pone el visor con lf_pila.glb); el cable baja de la leva a una polea en el piso y cruza a la torre.
# Base en "U" al frente con barra de pies, riel central y travesaño a la torre. Piezas (mismas que tkx_build.py):
#   lfx_marco, lfx_pecho (origen al centro de su cara de enfrente), lfx_asiento (origen arriba), lfx_poste (1 m hacia -y),
#   lfx_brazo (ejes propios: x = antebrazo, y = hacia donde empujan las manos, z = x del mundo; origen en el eje), lfx_mango.
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comun.py')).read())
OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/tmp/lfx.glb'
XD = (1, 0, 0); YD = (0, 1, 0); ZD = (0, 0, 1)
FRAME = mat('marco_titanio', (.60, .61, .62), .4, .7)                    # plata Life Fitness
NAVY = mat('vinil_azul', (.02, .032, .075), .55, 0.0)                   # cojines azul marino de la foto
PV = V(0, 1.04, .55)                     # eje de los codos
UA = math.radians(18)
U = V(0, math.sin(UA), math.cos(UA)); NU = V(0, math.cos(UA), -math.sin(UA))
RU = Matrix(((1, 0, 0), (0, NU.y, U.y), (0, NU.z, U.z)))
XL = -.40                                # palanca (lado derecho del usuario)
XC = -.47                                # leva (por fuera) y cable
TX, TZ = .72, .22                        # torre (la pone el visor)
GX = .17
P = 'lfx_marco'
# ---------- base: "U" al frente con barra de pies, riel central, travesaño de atrás y riel a la torre ----------
ZU0, ZU1, XU = .30, 1.02, .37
sweep(P, FRAME, [(-XU, .035, ZU0), (-XU, .035, ZU1), (XU, .035, ZU1), (XU, .035, ZU0)], .04, .035, .008, YD, fil=[0, .12, .12, 0])
sweep(P, FRAME, [(XU + .02, .035, ZU0), (TX - .1, .035, ZU0 - .05)], .035, .035, .008, YD)
sweep(P, FRAME, [(0, .035, -.32), (0, .035, ZU1 - .03)], .04, .03, .008, XD)
sweep(P, FRAME, [(-.3, .035, -.32), (TX - .2, .035, -.32)], .035, .035, .008, ZD)
for x, z in ((-XU, ZU1), (XU, ZU1), (-.3, -.32)): rbox(P, RUBBER, (x, .005, z), (.09, .01, .09), .003)
cyl(P, CHROME, (-.12, .08, ZU1 - .02), (.12, .08, ZU1 - .02), .014, 16)                 # barra de pies
for sd in (-1, 1): cyl(P, RUBBER, (sd * .03, .08, ZU1 - .02), (sd * .12, .08, ZU1 - .02), .024, 24)
for sd in (-1, 1): cyl(P, FRAME, (sd * .12, .035, ZU1 - .02), (sd * .12, .08, ZU1 - .02), .012, 12)
# ---------- cojín de brazos (azul): bajo los brazos, del codo hacia los hombros, sube 18° al frente ----------
S0, S1, TP = .03, -.17, .095
PS = PV - NU * .09
c = PS + U * ((S0 + S1) / 2) - NU * (TP / 2)
rboxM(P, NAVY, Matrix.Translation(c) @ RU.to_4x4(), (.56, TP, S0 - S1), .04)
rboxM(P, GREY, Matrix.Translation(c - NU * (TP / 2 + .006)) @ RU.to_4x4(), (.48, .012, S0 - S1 - .05), .003)
cb = PS + U * ((S0 + S1) / 2) - NU * (TP + .03)
rboxM(P, FRAME, Matrix.Translation(cb) @ RU.to_4x4(), (.3, .03, S0 - S1 - .06), .006)
# columna del cojín: del frente de la "U" sube en ángulo al bastidor; tirante en "A"; brazo al eje del lado de la palanca
sweep(P, FRAME, [(0, .05, .84), (0, .45, .66), (0, cb.y - .03, cb.z)], .05, .045, .01, XD, fil=[0, .12, 0])
sweep(P, FRAME, [(0, .45, .66), (0, .05, .36)], .04, .04, .01, XD)
sweep(P, FRAME, [(-.1, cb.y - .01, cb.z), (XL + .06, cb.y - .01, cb.z)], .025, .025, .006, ZD)
slab_zy(P, FRAME, [(PV.z + .07, PV.y + .06), (PV.z - .08, PV.y + .05), (cb.z - .1, cb.y - .04), (cb.z + .1, cb.y - .05)], .016, XL + .05)
cyl(P, GREY, (XL + .075, PV.y, PV.z), (XL + .04, PV.y, PV.z), .05, 28)                  # chumacera
cyl(P, CHROME, (XL + .08, PV.y, PV.z), (XC - .06, PV.y, PV.z), .018, 20)               # eje
rbox(P, ORANGE, (XL + .04, PV.y - .1, PV.z - .02), (.002, .06, .04), .001)
# polea del piso bajo la leva (el visor pone el cable de la leva a la torre)
ZC = PV.z - .05
wheel(P, (XC, .08, ZC + .04), .04, .02, XD); rbox(P, FRAME, (XC, .05, ZC + .04), (.06, .04, .1), .004)
# ---------- cojín de pecho (azul, se pega al pecho) ----------
P = 'lfx_pecho'
rbox(P, NAVY, (0, .02, .035), (.32, .22, .07), .03)
rbox(P, GREY, (0, .02, .076), (.26, .16, .012), .004)
sweep(P, FRAME, [(0, -.02, .085), (0, -.02, .16), (0, -.07, .3)], .03, .03, .008, XD, fil=.05)
# ---------- asiento (azul) y poste ----------
P = 'lfx_asiento'
rbox(P, NAVY, (0, -.04, .0), (.38, .08, .32), .035)
rbox(P, GREY, (0, -.085, 0), (.3, .012, .26), .004)
rbox(P, FRAME, (0, -.11, 0), (.12, .04, .2), .006)
P = 'lfx_poste'
sweep(P, FRAME, [(0, 0, 0), (0, -1.0, 0)], .045, .045, .01, XD)
rbox(P, FRAME, (0, -.98, 0), (.14, .04, .16), .006)
cyl(P, RED, (.045, -.3, 0), (.08, -.3, 0), .016, 18)
# ---------- palanca: maza, leva grande plateada (por fuera), tubo y contrapeso ----------
P = 'lfx_brazo'
YT = .14
cyl(P, FRAME, (0, 0, XL - .03), (0, 0, XL + .03), .05, 28)
cyl(P, FRAME, (0, 0, XC - .012), (0, 0, XC + .012), .16, 56)                        # leva
cyl(P, BLACK, (0, 0, XC - .007), (0, 0, XC + .007), .164, 56)
cyl(P, LIGHT, (0, 0, XC - .014), (0, 0, XC - .012), .12, 48)                         # tapa sin imágenes
cyl(P, GREY, (0, 0, XC - .02), (0, 0, XL), .035, 24)
sweep(P, FRAME, [(0, 0, XL), (.07, YT, XL), (.18, YT, XL)], .028, .035, .008, ZD, fil=.05)
rbox(P, FRAME, (.17, YT, XL), (.04, .07, .08), .006)                                 # collarín
cyl(P, RED, (.17, YT, XL - .04), (.17, YT, XL - .07), .014, 16)                      # perno del ajuste
sweep(P, FRAME, [(0, 0, XL), (-.34, -.03, XL)], .028, .035, .008, ZD)
rbox(P, BLACK, (-.38, -.03, XL), (.12, .16, .1), .012)                               # contrapeso
rbox(P, ORANGE, (-.24, -.03, XL - .036), (.06, .03, .002), .001)
# ---------- mango: tubo de adentro, travesaño y puños neutros ----------
P = 'lfx_mango'
sweep(P, FRAME, [(-.12, YT, XL), (0, YT, XL)], .022, .028, .006, ZD)
sweep(P, FRAME, [(0, YT, XL - .02), (0, YT, GX + .04)], .022, .024, .006, XD)
rbox(P, GREY, (0, YT, GX + .045), (.05, .055, .012), .004)
for sd in (-1, 1):
    z = sd * GX
    cyl(P, FRAME, (0, YT, z), (0, .06, z), .016, 20)
    cyl(P, RUBBER, (0, .062, z), (0, -.065, z), .018, 24)                            # puño neutro
    cyl(P, GREY, (0, -.065, z), (0, -.075, z), .022, 24)
exportar(('lfx_marco', 'lfx_pecho', 'lfx_asiento', 'lfx_poste', 'lfx_brazo', 'lfx_mango'), OUT)
