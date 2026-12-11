# Auditoría integral P0 — Reps

Fecha: 2026-12-11. Rama auditada: `feature/p0-multicoach-core`, basada en `security/p0-firebase-bootstrap`. Alcance: cambios P0 desde la rama base, reglas Firestore, Functions, migración y pruebas del repositorio. Toda validación Firebase usa exclusivamente `demo-reps` y datos sintéticos; no se consultó producción ni información real.

## Resumen ejecutivo

No quedan hallazgos críticos conocidos de escalamiento o acceso cruzado en las rutas multi-coach después de las correcciones de esta fase. Se corrigieron cuatro fallas confirmadas: el administrador con identidad cliente no podía leer su propio historial; suspender al coach P0 no revocaba su acceso legacy; el backfill dejaba desactualizados los contadores de clientes; y se omitían notas de cliente visibles/privadas en algunas formas legacy. Se añadieron pruebas de regresión para permisos y migración/rollback.

Hay limitaciones de riesgo medio que impiden considerar seguro un cutover de datos real: escrituras legacy concurrentes no forman parte de un snapshot consistente; clientes viejos/offline pueden conservar borradores solo locales; el límite de intentos es por UID y no hay App Check ni cuota distribuida global. No se implementó ni autorizó un cutover, una migración de producción o un servicio externo. Deben cerrarse el protocolo de transición y la observabilidad antes de cualquier operación real.

## Hallazgos y correcciones

| Severidad | Hallazgo confirmado | Estado y evidencia |
|---|---|---|
| Alta, funcional | `canAccessSports` negaba datos al UID que aparecía tanto en `platformAdmins` como en `authIdentityMap`, incluso para su propio `personId`. | Corregido: la identidad cliente accede a su persona exacta; los permisos coach siguen exigiendo cuenta/suscripción activa y membresía del tenant. La prueba confirma acceso propio a perfil, historial, plan y escritura, y denegación de un segundo cliente/coach. Admin por sí solo no concede scope deportivo. |
| Alta, revocación legacy | `isTrainer` consultaba solamente `meta/trainer`; al suspender `coachAccounts/{uid}` se revocaba el nuevo modelo pero quedaban los permisos del entrenador global en `clients`, `sessions`, `logs`, `perfiles`, `live`, notas y biblioteca legacy. | Corregido: con una cuenta multi-coach presente se exige estado `active`, y si hay suscripción, vigencia comercial según la regla compartida. Sin documento de cuenta se conserva compatibilidad legacy anterior. Prueba: mismo trainer legacy pasa de permitido a denegado al suspender la cuenta. |
| Media, límite comercial | El migrador creaba membresías sin reconciliar `activeClientCount`; el contador del tenant podía quedar por debajo del real y las altas posteriores aceptar más clientes que el cupo. | Corregido al finalizar migración y rollback: conteo transaccional de membresías activas, escritura de tenant/suscripción y error auditable si excede el límite. Prueba emula contador inicial 0 y valida 2 al migrar y 0 tras rollback. No archiva clientes al detectar exceso. |
| Media, conservación | Campos legacy `clients.note` (visible) y fallback privado `clients.notes` no se copiaban; la nota privada podía quedar inaccesible después de leer únicamente el destino nuevo. | Corregido: `note` se conserva en `clientIdentities`; `notes` se traslada a `privateNotes` solo si no existe `privnotes/{id}` dedicado. Prueba sintética comprueba ambos ámbitos. Códigos, email sin verificación y tokens no se elevan a identidad nueva. |
| Media, consistencia | La paginación no representa snapshot aislado. Un write legacy a un ID anterior al cursor o después de procesar un documento puede no aparecer en esa ejecución o dejar el destino obsoleto. | Limitación operativa documentada; no se habilita migración real. `docs/MIGRACION_MULTICOACH.md` define barrera, journal/dual-write, delta final y fence de escrituras viejas. |
| Media, abuso | `invitationAttempts` limita 10 intentos/15 min por UID, pero UID anónimos desechables pueden distribuir solicitudes y aumentar consumo. | No permite adivinar razonablemente un secreto de invitación de 256 bits, pero no limita abuso distribuido/coste. No se activó App Check ni cuota global; requerir antes de abrir el endpoint ampliamente. |
| Media, clientes offline | `public/sw.js` instala con `skipWaiting`, reclama clientes y elimina caches anteriores; no hay acknowledgment de versión ni drenaje de borradores. El cache network-first usa fallback y `localStorage` no es legible desde Functions. | No se modificó frontend ni service worker. La transición V0/V1/V2 y la conservación local están diseñadas en `docs/MIGRACION_MULTICOACH.md`; deben implementarse/validarse antes del corte. |

## Revisión de controles P0

- **Roles y privilegios:** reglas y callables no confían en roles arbitrarios del request. El administrador se consulta en Firestore y se valida con Auth/email verificado en cada operación administrativa; reglas también consultan el marcador vigente. Revocación administrativa cambia el documento autorizado y revoca refresh tokens; el acceso administrativo basado en reglas falla al reevaluar el documento. Coach accede solo a tenant propio con cuenta/suscripción/membresía aplicables.
- **Roles simultáneos:** los scopes se combinan por evidencia independiente. `platformAdmin` no otorga cliente ni coach; `authIdentityMap` autoriza solo `personId` propio; un UID admin+coach obtiene acceso coach solamente si además satisface la cuenta y membresía reales. Pruebas no encuentran acceso a terceros por rol admin.
- **Invitaciones:** secretos de cliente se generan con `randomBytes(32)`, solo se persiste SHA-256 y el estado/caducidad/canje ocurre en transacciones. El token no se registra en Functions ni se retorna en reintentos. Pruebas existentes cubren expiración, revocación, reutilización, canje simultáneo e idempotencia. Las invitaciones de coach siguen reglas administrativas separadas.
- **Carreras y conteos:** transacciones de cliente compiten sobre el documento tenant para serializar operaciones de cupo; el estado de suscripción es backend-only y se valida en altas/reactivaciones. `reconcileActiveClientCount` corrige conteos. El migrador ahora reconcilia conteo al completar y al revertir. Requiere revisión al cambiar reglas de consistencia o transferencias.
- **Privacidad y logs:** las colecciones de notas privadas exigen coach correspondiente; Admin no obtiene datos deportivos por el rol. Las funciones P0 no escriben tokens de invitación ni payload deportivo a `console`/logger. Audit guarda acción, actor y hashes/metadatos, no sesiones ni secretos. Queda revisar los logs del proveedor al instrumentar producción y mantener redacción en cualquier observabilidad nueva.
- **Rutas legacy:** no hay comodín de acceso en las reglas. UID del nuevo modelo no gana autoridad legacy salvo que coincida con `meta/trainer`; si ese UID queda suspendido en `coachAccounts`, la regla ahora revoca el acceso legacy. El doc `meta/trainer` sigue legible a usuarios autenticados por compatibilidad y contiene solo el UID del entrenador; no da permiso por sí mismo.
- **Reversión:** rollback elimina solo destinos creados por el run cuyo hash permanece igual. Conserva destinos editados después del backfill y los marca como conflicto. El rollback reconcilia contadores, pero no cambia feature flags ni hace replicación inversa a legacy; no se debe apuntar lectura de vuelta a legacy mientras existan writes solo en destinos nuevos.
- **Compatibilidad de datos:** se verifican IDs/fechas, series, repeticiones, cargas, rutina/progresión, perfil/lesiones, notas y sesiones incompletas sintéticas. `codes`, tokens push y waitlist permanecen sin copiar. Datos sin cuenta Auth quedan en revisión; identidades no se asocian por nombre/correo sin verificar/código aislado.

## Transición de esquema requerida antes de corte real

1. Mantener lectura/escritura V0 y registrar versión de app por dispositivo, último sync y existencia de borrador sin almacenar datos sensibles de telemetría.
2. Publicar una versión puente que exporte borradores y sesiones incompletas a una cola local con `operationId`, versionado de payload y reintento idempotente; no retirar localStorage/caches antiguos hasta acknowledgment del servidor.
3. Introducir escritura backend versionada que actualice legado y destino con revision; capturar escrituras de versiones V0 con journal durable/dedupe y reconciliación por watermark. Los triggers son asíncronos y requieren manejo de reintentos/orden.
4. Bloquear escrituras legacy al cerrar la ventana de compatibilidad, completar delta final y verificar conteos/huellas antes de mover `multiCoachRead`.
5. Mantener dual-write/replicación inversa durante ventana de rollback. Si un destino cambió, reconciliar primero; nunca borrarlo ni volver lectores a datos legacy desactualizados.

El documento operativo completo, rutas de datos y pasos de emulador están en [MIGRACION_MULTICOACH.md](MIGRACION_MULTICOACH.md).

## Node, dependencias e integración continua

- `functions/package.json` y `firebase.json` fijan runtime Node 22. `firebase-admin@14.6.0` declara `node >=22`; `firebase-functions@7.4.0` declara `node >=18`, por lo que Node 22 satisface ambos. Las dependencias quedan lockeadas; no se aplicaron updates.
- En esta máquina solo se encontró Node 26.15.0. No instalé ni desinstalé runtimes. Node 22 se validará en GitHub Actions mediante `actions/setup-node` y una verificación explícita de versión. La ejecución local del emulador con Node 26 mostró la advertencia esperada de runtime Functions distinto.
- El árbol de Functions (`npm audit`) devuelve **0 vulnerabilidades**. El árbol raíz incluye herramientas de prueba/CLI y, tras `npm audit fix` sin `--force` (solo cambios compatibles en lockfile), conserva **19 avisos transitivos: 13 moderados y 6 altos; 0 críticos**. Los altos se localizan en Firebase Web SDK usado solo por las pruebas (`@grpc/grpc-js` transitivo) y los moderados en el árbol de Firebase CLI. Resolver el resto requiere cambios de versión mayor señalados por npm; no se aplicaron. La CI muestra la auditoría completa y bloquea solo críticos para no ocultar avisos no críticos ni forzar una actualización incompatible.
- `.github/workflows/p0-security-ci.yml` solo hace checkout, prepara Java/Node 22, instala con `npm ci`, compila, audita dependencias y corre reglas, Functions y migración con `demo-reps`. Tiene permisos `contents: read`; no publica reglas, despliega, accede a secretos ni cambia releases.

## Pruebas

Suite completa en un solo emulador con `npm run test:ci`: **52 pruebas aprobadas, 0 fallidas** (45 originales, una nueva cobertura de plan cliente independiente, y 6 migración). Incluye:

- reglas legacy y nuevas, aislamiento entre coaches, admin-cliente propio versus terceros, suspensión también en rutas legacy y protección de notas;
- bootstrap, revocación, correo verificado, invitaciones, trial/cupo, concurrencia, archivado/reactivación, planes, transferencia e idempotencia de Functions;
- dry-run sin escrituras, Google/UID linkado sintético y Auth anónimo, independencia sin Auth, paginación/pausa/reanudación, huérfanos, notas, sesiones/rutinas/progresiones, reconciliación de cupos y rollback preservando una escritura posterior.

La verificación final se registra junto con el commit y el resultado del workflow Node 22 al ejecutarlo en GitHub. Los emuladores pueden imprimir `PERMISSION_DENIED` en pruebas negativas esperadas; el resumen TAP determina aprobación/fallo.

## Consolidación

Base local `security/p0-firebase-bootstrap` (`ba893a9`). Commits P0 locales revisados: `fbb184b`, `af9d4a2`, `439c4f2`, `6077168`, `9a5001f`, más los commits de corrección/auditoría de esta fase. Antes de integrar deben confirmarse todos los checks de Node 22 y revisarse los hallazgos medios de transición/abuso. No se hizo merge, despliegue, publicación de reglas ni acceso a producción.
