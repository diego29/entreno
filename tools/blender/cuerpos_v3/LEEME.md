# Cuerpos v3 (dic 2026, v126)

Evolución de `cuerpos_v2`: mismo rig, mismos huesos, mismos 6 correctivos, misma malla para el teléfono (13,380 vértices, ~24k triángulos). Cambia la superficie y cómo se pinta.

Qué hace distinto `build_app_v3.py` respecto a `cuerpos_v2/build_app.py`:

- Escultura muscular 30 % más marcada en la versión detallada (`DISP=1.3`; la mujer 1.1).
- Microdetalle sutil (ondulación de 0.35 mm) para que la superficie no sea perfectamente lisa.
- Rostro de maniquí más liso: la cara se funde con un óvalo ajustado a la cabeza (`blank_face`).
- Islas UV reacomodadas antes de hornear.
- Mapa normal limpiado solo en píxeles inválidos (antes se aplanaba todo lo que tuviera inclinación fuerte).
- Mapa nuevo `*_ao.jpg`: cavidad por curvatura (oscurece los surcos entre músculos). El visor lo usa como `map`.

## Generar

Blender como módulo (`pip install bpy` en Python 3.11). Desde `tools/blender/cuerpos_v2` (usa `lib`, `sculpt`, `rig2`, `rigfix` de ahí) y con los FBX originales de MPFB en la ruta de `lib.load`:

    git show b77cdda:public/anim/modelos/hombre.fbx > /ruta/src/hombre.fbx   # igual para mujer; ajusta lib.load
    python3.11 ../cuerpos_v3/build_app_v3.py hombre SALIDA 2048
    AOLO=0.55 python3.11 ../cuerpos_v3/post_v3.py SALIDA hombre

Salida: `hombre.fbx`, `hombre_n.jpg`, `hombre_ao.jpg`, `hombre_app.blend` (maestro).

## Archivos

- `hombre_maestro.blend`, `mujer_maestro.blend`: archivos maestros (rig con controles IK solo de Blender, correctivos, material).
- `../cuerpos_v2/respaldo_v125/`: modelos y mapas normales anteriores (v125), por si hay que regresar.
- `pruebas/`: arnés de pruebas (Playwright + Chrome headless + three r128 local). `shoot.py` graba sentadilla, press de pecho, elevación lateral y curl en 3 fases para ambos personajes y lee los correctivos; `joints.py` dobla codo, hombro y cadera en ángulos progresivos con los auxiliares y correctivos movidos igual que `rigFx()`; `compat.py` compara huesos, medidas del cuerpo y zonas musculares contra la versión anterior. Tienen rutas de la máquina donde se corrieron; ajústalas.
