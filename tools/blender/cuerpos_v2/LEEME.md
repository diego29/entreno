# Cuerpos v2 (dic 2026)

Genera `public/anim/modelos/{hombre,mujer}.fbx` y sus mapas normales `{hombre,mujer}_n.jpg` a partir de los cuerpos MPFB anteriores.

- `sculpt.py`: definición muscular (hombre; la mujer la adapta con `FEM=True`), cabeza de maniquí.
- `rig2.py`: pesos suavizados, huesos de apoyo (hombro, codo), torsión (brazo, antebrazo, muslo), controles IK (solo Blender), clavícula automática y correctivos por ángulo.
- `build_app.py`: postura corregida como pose de reposo, malla ligera con la silueta esculpida, mapa normal horneado, correctivos y FBX.

Uso (Blender como módulo de Python, `pip install bpy`), desde esta carpeta y con los FBX originales de MPFB (están en el commit b77cdda: `git show b77cdda:public/anim/modelos/hombre.fbx > hombre.fbx`; ajusta la ruta en `lib.load`):

    python3 build_app.py hombre SALIDA 2048
    python3 clean_n.py SALIDA/hombre_n.png SALIDA/hombre_n.jpg

En la app, `visor-ejercicios.html` (función `rigFx`) mueve los huesos de apoyo/torsión y enciende los correctivos en cada cuadro.
