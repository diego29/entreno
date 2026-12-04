# Placa de pila y tapa con detalle (diseño de la Nautilus, aprobado por Diego dic 2026), compartidas por todas las máquinas con pila.
#   placa: cuerpo negro, bujes cromados de las varillas, ranura gris del selector al frente, agujero del perno,
#          etiqueta clara con número a la derecha del frente.
#   tapa : placa gruesa negra con inserto gris, bujes, ojo del cable, vástago selector que baja por la pila
#          con barrenos, y perno rojo con perilla negra metido en la placa elegida.
# Uso (desde cada *_build.py):  import placas; placas.build(rbox, cyl, ring, M, 'x_placa', 'x_tapa', w, t, d, front, pin, rods)
#   w, t, d : ancho (x), grueso (y) y fondo (z) de la placa.   front: +1 si el frente (lado del usuario) es +z, -1 si es -z.
#   pin     : cuánto baja el perno desde la base de la tapa hasta el centro de la placa elegida.
#   rods    : separación en x de las varillas guía (±).   M: dict con PLATE, CHROME, GREY, BLACK, LIGHT, RED.
def build(rbox, cyl, ring, M, PP, TP, w, t, d, front, pin, rods):
    f = front; zf = f * d / 2
    rbox(PP, M['PLATE'], (0, 0, 0), (w, t, d), .005)
    for dx in (-rods, rods):
        cyl(PP, M['CHROME'], (dx, -t / 2 - .0008, 0), (dx, t / 2 + .0008, 0), .0135, 16)
        cyl(PP, M['GREY'], (dx, t / 2 - .0008, 0), (dx, t / 2 + .0002, 0), .02, 20)
    rbox(PP, M['GREY'], (0, 0, zf - f * .03), (.03, t + .001, .06), .002)              # ranura del selector
    cyl(PP, M['BLACK'], (0, 0, zf), (0, 0, zf + f * .003), .006, 12)                   # agujero del perno
    xl = w / 2 - .04
    rbox(PP, M['LIGHT'], (xl, 0, zf + f * .0008), (.05, t * .66, .002), .001)          # etiqueta con el número
    for k, ww in enumerate((.008, .014)): rbox(PP, M['BLACK'], (xl - .012 + k * .016, 0, zf + f * .0022), (ww, t * .36, .001), .0003)
    # tapa
    rbox(TP, M['BLACK'], (0, .025, 0), (w, .05, d), .006)
    rbox(TP, M['GREY'], (0, .051, 0), (w - .08, .003, d - .07), .001)
    for dx in (-rods, rods): cyl(TP, M['CHROME'], (dx, 0, 0), (dx, .056, 0), .014, 16)
    cyl(TP, M['CHROME'], (0, .05, 0), (0, .085, 0), .012, 16)
    ring(TP, M['CHROME'], (0, .1, 0))
    cyl(TP, M['CHROME'], (0, 0, 0), (0, -pin - .015, 0), .009, 12)                    # vástago
    n = max(1, int((pin - .03) / .042) + 1)
    for k in range(n): rbox(TP, M['GREY'], (0, -.03 - k * .042, 0), (.016, .006, .016), .001)
    cyl(TP, M['CHROME'], (0, -pin, f * .03), (0, -pin, f * (d / 2 + .015)), .005, 10)
    rbox(TP, M['RED'], (0, -pin, f * (d / 2 + .03)), (.03, .028, .03), .006)          # perno rojo
    cyl(TP, M['BLACK'], (0, -pin, f * (d / 2 + .045)), (0, -pin, f * (d / 2 + .075)), .012, 16)
