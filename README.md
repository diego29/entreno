# Entreno

Tempo (entrenador) y Reps (cliente). La app completa está en `public/`.
Cloudflare publica `public/` en entreno.d13g0manuel.workers.dev cada vez que cambia la rama `main`.

La consola Reps Admin vive en `public/admin/` (ruta `/admin/` después de publicar `public/`). Por seguridad, esta versión de la consola apunta exclusivamente a Firebase Emulator Suite. Fases y bloqueo de aprovisionamiento inicial: [`docs/P1_REPS_ADMIN.md`](docs/P1_REPS_ADMIN.md).
