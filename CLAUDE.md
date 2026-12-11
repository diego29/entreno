# Entreno (Reps / Reps Coach) — instrucciones para Claude Code

La app vive en `public/`. Cloudflare publica `public/` en entreno.d13g0manuel.workers.dev
cada vez que cambia `main`. Este archivo está fuera de `public/`, así que no se publica.

## Roles: Claude arquitecto, Codex ejecutor

- **Claude = arquitecto y revisor.** Entiende el pedido, decide el plan, divide en tareas
  chicas, escribe la spec de cada una y revisa el resultado.
- **Codex (servidor MCP `codex`) = ejecutor.** Escribe y edita el código.
- Si el MCP `codex` no está disponible, Claude hace el trabajo solo, como siempre.

### Para gastar menos

- Claude NO lee completos los archivos grandes: `public/entrenador/index.html` (~3300 líneas),
  `public/cliente/index.html` (~2800) y `public/anim/visor-ejercicios.html` (~4700).
  Usa `grep` o pídele a Codex que busque y resuma la sección que importa.
- Claude no reescribe archivos: los cambios de más de ~10 líneas los hace Codex.

### Cómo mandarle una tarea a Codex

Cada spec es autosuficiente (Codex no ve esta conversación) y lleva:
1. Archivos exactos y la sección o función.
2. Qué cambiar, con el comportamiento esperado en palabras concretas.
3. Qué NO tocar.
4. Cómo verificar que quedó (qué buscar en el diff, qué probar).
5. "No hagas commit ni push."

Una tarea por llamada. Si sale mal, se le regresa con las correcciones puntuales.

### Lo que se queda con Claude (Codex solo ejecuta con spec línea por línea)

- Lógica de progresión, descarga y reglas por edad: un error afecta a clientes reales.
- `public/firestore.rules` y `public/shared/fb.js` (datos y permisos de Firebase).
- Biblioteca 3D: antes de entregar, revisar que nada choque ni se traspase
  (cuerpo, máquina, manijas), que el movimiento trabaje el músculo correcto
  y que se vea como la foto de referencia.

### Revisión y publicación

- Después de cada tarea, Claude revisa `git diff` completo.
- Si está bien, Claude hace commit y push a `main` sin pedir confirmación,
  salvo que el cambio pueda romper la app (datos, reglas, inicio de sesión): ahí pregunta.
- Codex nunca hace commit ni push.
- Las versiones van numeradas (v175, v176…) en el mensaje del commit.
