# Elevación lateral Hammer Strength Select (fotos y video de Diego, dic 2026; la marca es de Life Fitness: el visor le pone la
# torre y la pila de lf_pila.glb). Coordenadas three del visor: el usuario mira a +z, su derecha es -x; el centro de los hombros
# queda en (0, PY, 0). Sentado con el pecho en el cojín vertical; cada brazo de la máquina gira en un eje al frente (z) que pasa
# por su hombro: el codo va por dentro de un cojín largo y la mano toma un puño vertical al frente; codo a 90°, antebrazo al frente.
# Piezas:
#   hsl_marco   : fijo (riel del piso, patas, viga diagonal entre las piernas, placa de los ejes con tapas rojas, cubiertas negras,
#                 placa de poleas con el cable, letrero amarillo). Origen del visor.
#   hsl_brazoD/I: palanca de cada lado; origen en el eje, con el brazo hacia abajo (giro 0). Maza, leva, tubo radial y barra
#                 que corre hacia el usuario a lo largo del antebrazo.
#   hsl_cojin   : cojín largo del codo (eje z), origen en su centro, soporte hacia +x (el visor lo voltea del lado derecho).
#   hsl_mango   : puño vertical con su escuadra hacia +x; origen en el centro del puño.
#   hsl_pecho   : cojín de pecho, origen al centro de su cara de atrás (la que toca el pecho); tubo hacia +z hasta la viga.
#   hsl_asiento : asiento, origen al centro de su cara de arriba.   hsl_poste: poste de 1 m hacia -y con la cremallera negra.
#   hsl_placa   : letrero de la torre (negro con tres cuadros), origen al centro de su cara de atrás.
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comun.py')).read())
OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'public', 'anim', 'modelos', 'hsl.glb')
FRAME = mat('marco_titanio', (.60, .61, .62), .4, .7)          # gris plata Hammer Strength
YEL = mat('etiqueta_amarilla', (.95, .78, .05), .5, 0.0)
WHITE = mat('placa_blanca', (.86, .86, .85), .5, 0.0)
PY, ZH = 1.02, .46                       # altura de los hombros y plano de las mazas (al frente de las manos)
HX = .19                                 # mazas en x = ±HX (el visor las corre al hombro real)
BEAM0, BEAM1 = V(0, .04, .30), V(0, PY - .10, ZH + .08)   # viga diagonal: del piso (entre los pies) a la placa de los ejes
P = 'hsl_marco'
# ---------- base: riel largo al centro, pata de atrás y pata de enfrente bajo la viga; topes de hule ----------
sweep(P, FRAME, [(0, .035, -.46), (0, .035, 1.0)], .045, .035, .008, XD)
sweep(P, FRAME, [(-.27, .035, -.46), (.27, .035, -.46)], .035, .035, .008, ZD)
sweep(P, FRAME, [(-.16, .03, .30), (.16, .03, .30)], .035, .03, .008, ZD)
for x, z in ((-.25, -.46), (.25, -.46), (-.14, .30), (.14, .30), (0, .98)): rbox(P, RUBBER, (x, .005, z), (.09, .01, .09), .003)
rbox(P, FRAME, (0, .072, .30), (.16, .008, .16), .003)                       # placa de anclaje de la viga
# ---------- viga diagonal entre las piernas ----------
sweep(P, FRAME, [tuple(BEAM0), tuple(BEAM1)], .036, .05, .01, XD)
# placa de poleas (dos poleas y el cable a la torre)
ub = (BEAM1 - BEAM0).normalized(); pp = BEAM0 + ub * .62
nb = V(0, ub.z, -ub.y)                                                       # normal de la viga hacia arriba-atrás
for k, s in enumerate((-.09, .09)):
    c = pp + ub * s - nb * .02
    wheel(P, (.0, c.y, c.z), .055, .022, XD)
slab_zy(P, GREY, [((pp + ub * -.17 - nb * .085).z, (pp + ub * -.17 - nb * .085).y), ((pp + ub * .17 - nb * .085).z, (pp + ub * .17 - nb * .085).y),
                  ((pp + ub * .17 + nb * .03).z, (pp + ub * .17 + nb * .03).y), ((pp + ub * -.17 + nb * .03).z, (pp + ub * -.17 + nb * .03).y)], .008, .021)
slab_zy(P, GREY, [((pp + ub * -.17 - nb * .085).z, (pp + ub * -.17 - nb * .085).y), ((pp + ub * .17 - nb * .085).z, (pp + ub * .17 - nb * .085).y),
                  ((pp + ub * .17 + nb * .03).z, (pp + ub * .17 + nb * .03).y), ((pp + ub * -.17 + nb * .03).z, (pp + ub * -.17 + nb * .03).y)], .008, -.021)
for s in (-.09, .09):
    c = pp + ub * s - nb * .02; cyl(P, CHROME, (-.03, c.y, c.z), (.03, c.y, c.z), .012, 16)
# ---------- placa de los ejes: lámina gris plata con las dos chumaceras y tapas rojas (como la foto) ----------
ZP = ZH + .045
pts = [(-.34, PY - .1), (-.34, PY + .06), (-.12, PY + .1), (.12, PY + .1), (.34, PY + .06), (.34, PY - .1), (.1, PY - .16), (-.1, PY - .16)]
bm = bmesh.new(); A = [bm.verts.new((x, y, ZP - .009)) for x, y in pts]; Bv = [bm.verts.new((x, y, ZP + .009)) for x, y in pts]
bm.faces.new(A); bm.faces.new(list(reversed(Bv)))
for k in range(len(pts)): bm.faces.new((A[k], Bv[k], Bv[(k + 1) % len(pts)], A[(k + 1) % len(pts)]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.004, segments=2, affect='EDGES'); link(bm, P, FRAME, smooth=False)
rbox(P, FRAME, (0, PY - .06, ZP + .04), (.2, .14, .07), .01)                 # caja que une la placa con la viga
for sd in (-1, 1):
    cyl(P, GREY, (sd * HX, PY, ZP - .02), (sd * HX, PY, ZP + .03), .045, 28)     # chumacera
    cyl(P, FRAME, (sd * .09, PY + .04, ZP - .011), (sd * .09, PY + .04, ZP - .016), .016, 16)   # tornillos
    cyl(P, FRAME, (sd * .09, PY - .08, ZP - .011), (sd * .09, PY - .08, ZP - .016), .016, 16)
# letrero amarillo de advertencia (triángulo) en la placa
bm = bmesh.new(); tri = [(-.045, PY + .035), (.0, PY + .085), (.045, PY + .035)]
A = [bm.verts.new((x - .3, y - .07, ZP - .0105)) for x, y in tri]; bm.faces.new(list(reversed(A))); link(bm, P, YEL, smooth=False)
# cubiertas negras de las levas: dos bloques acolchados en "V" arriba de la placa (como la foto)
for sd in (-1, 1):
    a = math.radians(22) * sd; Rm = Matrix(((math.cos(a), -math.sin(a), 0), (math.sin(a), math.cos(a), 0), (0, 0, 1)))
    obox(P, UPH, (sd * .17, PY + .17, ZH + .11), (.27, .12, .16), Rm, .03)
    obox(P, GREY, (sd * .17, PY + .17, ZH + .11), (.23, .125, .12), Rm, .01)
sweep(P, FRAME, [(0, PY + .02, ZP + .05), (0, PY + .12, ZH + .11)], .03, .03, .008, XD)
# ---------- palancas ----------
L1 = .29                                                                      # radio del codo
for sd, nm in ((-1, 'D'), (1, 'I')):
    P = 'hsl_brazo' + nm
    cyl(P, FRAME, (0, 0, -.035), (0, 0, .03), .05, 28)                        # maza
    cyl(P, RED, (0, 0, -.045), (0, 0, -.035), .036, 28)                       # tapa roja
    cyl(P, WHITE, (0, 0, -.048), (0, 0, -.044), .013, 20)
    cyl(P, CHROME, (0, 0, .02), (0, 0, .1), .02, 20)                          # flecha por la placa
    cyl(P, FRAME, (0, 0, .085), (0, 0, .105), .1, 40)                         # leva atrás de la placa
    cyl(P, BLACK, (0, 0, .09), (0, 0, .1), .103, 40)
    sweep(P, FRAME, [(0, 0, 0), (sd * .11, -.2, 0), (sd * .185, -L1 - .01, 0)], .025, .035, .008, ZD, fil=.06)   # tubo radial
    sweep(P, FRAME, [(sd * .185, -L1 - .01, .02), (sd * .185, -L1 - .01, -ZH - .1)], .022, .022, .006, XD)    # barra hacia el usuario
    rbox(P, FRAME, (sd * .185, -L1 - .01, -ZH - .1), (.05, .05, .012), .004)
    rbox(P, ORANGE, (sd * .21, -L1 - .01, -.12), (.002, .025, .05), .001)
# cojín del codo (eje z), soporte hacia +x
P = 'hsl_cojin'
cyl(P, UPH, (0, 0, -.17), (0, 0, .17), .05, 32)
cyl(P, GREY, (0, 0, -.175), (0, 0, -.169), .044, 32); cyl(P, GREY, (0, 0, .169), (0, 0, .175), .044, 32)
rbox(P, FRAME, (.055, 0, -.1), (.04, .03, .04), .004); rbox(P, FRAME, (.055, 0, .1), (.04, .03, .04), .004)
# puño vertical con escuadra hacia +x (va a la barra)
P = 'hsl_mango'
cyl(P, RUBBER, (0, .065, 0), (0, -.065, 0), .017, 24)
cyl(P, GREY, (0, -.065, 0), (0, -.075, 0), .021, 24)
sweep(P, FRAME, [(0, -.07, 0), (0, -.1, 0), (.21, -.1, 0), (.21, .02, 0)], .014, .016, .005, ZD, fil=.03)
# cojín de pecho (cara de atrás en z = 0, mira al pecho) con su tubo a la viga
P = 'hsl_pecho'
rbox(P, UPH, (0, 0, .04), (.30, .40, .08), .035)
rbox(P, GREY, (0, 0, .085), (.24, .33, .012), .004)
sweep(P, FRAME, [(0, -.06, .09), (0, -.06, .5)], .03, .03, .008, XD)
rbox(P, FRAME, (0, -.06, .1), (.12, .16, .02), .004)
# asiento (cara de arriba en y = 0)
P = 'hsl_asiento'
rbox(P, UPH, (0, -.04, 0), (.36, .08, .33), .035)
rbox(P, GREY, (0, -.085, 0), (.29, .012, .26), .004)
rbox(P, FRAME, (0, -.11, 0), (.12, .04, .2), .006)
P = 'hsl_poste'
sweep(P, FRAME, [(0, 0, 0), (0, -1.0, 0)], .045, .045, .01, XD)
for k in range(22): rbox(P, BLACK, (0, -.1 - k * .03, .048), (.06, .012, .012), .002)   # cremallera (ajuste de altura)
rbox(P, FRAME, (0, -.98, 0), (.14, .04, .16), .006)
cyl(P, RED, (.045, -.06, 0), (.085, -.06, 0), .016, 18); cyl(P, BLACK, (.085, -.06, 0), (.13, -.08, 0), .008, 12)
# letrero de la torre: placa negra con tres cuadros claros (figuras del ejercicio)
P = 'hsl_placa'
rbox(P, BLACK, (0, 0, .004), (.36, .13, .008), .004)
for k in (-1, 0, 1): rbox(P, LIGHT, (k * .085 - .03, .005, -.0005), (.07, .07, .002), .003)
rbox(P, WHITE, (.13, -.04, -.0005), (.06, .012, .002), .001)
rbox(P, RED, (-.12, .05, -.0005), (.08, .01, .002), .001)
exportar(('hsl_marco', 'hsl_brazoD', 'hsl_brazoI', 'hsl_cojin', 'hsl_mango', 'hsl_pecho', 'hsl_asiento', 'hsl_poste', 'hsl_placa'), OUT)
