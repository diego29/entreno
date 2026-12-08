# Cuerpos v4 (dic 2026, v157) · stylized premium anatomical

Parte de `../cuerpos_v3/{hombre,mujer}_maestro.blend` y solo mueve vértices: misma malla (13,380 vértices), mismos UV, rig, pesos, huesos y los 6 correctivos. El desplazamiento se suma a todos los shape keys.

Qué hace `estilizar.py`:

- **Caras reorientadas**: ~250 caras del MPFB (orejas, nariz, ojos) tenían el sentido invertido; eran las marcas oscuras de la oreja. Se reorientan (mismo orden de malla, solo el sentido de la cara).
- **Volumen esculpido**: vuelve a aplicar los vientres musculares de `cuerpos_v2/sculpt.py` sobre la malla de la app (`BUMPK`), el relieve existente se refuerza (`GPOS`) y los surcos quedan más anchos y suaves (`GW`, `GA`, `GNEG`). Luego se quita el engrosamiento medio (`KEEP`): brazos, pecho y piernas no engordan, así las medidas que usa el visor para colocar el cuerpo en las máquinas casi no cambian.
- **Zonas con ajuste propio** (`zona()`): abdomen (`ABK`, `ABG`) y trapecio/espalda alta (`TRK`, `TRG`) con más definición; el antebrazo conserva su geometría (`FAM=0`, `FAK`) para que su zona roja no se encoja.
- **Detalle v3 recuperado**: en espalda alta/trapecio y antebrazo el mapa normal mezcla el de v3 (`fuente_v3/`, ligeramente desenfocado) para no perder definición (`ZTR`, `ZFA`, `ZAMP`, `ZBL`).
- **Sin ruido**: sin microdetalle; pasa-banda suave sobre el cuerpo (`DENO`).
- **Manos intactas** (máx. 0.2 mm), pies con dedos suavizados.
- **Cabeza de maniquí**: huevo con mandíbula suave (`HCZ`, `JAWX`, `JAWY`), sin boca, nariz, ojos ni orejas; las caras encimadas de la oreja se juntan en un punto; normales de la cabeza = normales del huevo.
- **Mapas**: normal horneado desde la versión subdividida solo con separaciones (anchas, suaves) y neutro en la cabeza; cavidad a escala de músculo (`CVS`, `AOLO`).

En el visor (`visor-ejercicios.html`, `bodyStyle`): satinado mate (rugosidad .55, metal 0), cavidad al 50 % (`BODY_CAV`), contorno fresnel sutil que se apaga sobre el rojo (`BODY_RIM`). Máquinas, piso y luces no cambian.

## Generar

bpy 5.0 (Python 3.11) con numpy, scipy y pillow:

    python3.11 estilizar.py hombre SALIDA
    python3.11 estilizar.py mujer SALIDA

Salida: `{hombre,mujer}.fbx`, `_n.jpg`, `_ao.jpg`, `_v4.blend`. `candidato/` tiene la salida revisada.

## Pruebas (`pruebas/`)

- `shoot_all.py RAIZ SALIDA lista.txt`: los 84 ejercicios × hombre/mujer × 3 fases, errores y correctivos.
- `views.py`: frente, lado, espalda, cara, torso; `RED=1` agrega la vista con músculos activos.
- `probe.py`: compara huesos, medidas del cuerpo, zonas musculares y correctivos entre dos versiones.
- `desplazamiento.py`: cuánto se movió la superficie por zona (contactos con máquinas).
- `stage.sh`: arma una copia de `public/` con los modelos de una carpeta.
