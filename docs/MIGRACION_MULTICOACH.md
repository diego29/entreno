# Inventario y migración reversible a multi-coach

Estado: herramienta de migración local implementada y validada con datos sintéticos en Auth/Firestore Emulator (`demo-reps`). No se ha consultado el proyecto de producción. La presencia de rutas en el código o en reglas no demuestra que la colección o sus documentos existan en ninguna base desplegada.

## 1. Inventario del repositorio

Inventario basado en las referencias del código actual (no en una lectura de producción):

| Área | Estructuras/rutas observadas | Uso y dependencias |
|---|---|---|
| Reps cliente | `clients/{id}`, `perfiles/{id}`, `links/{authUid}`, `sessions/{id}`, `logs/{id}`, `live/{clientId}`, `library/{exerciseId}`, `media/{id}`, `push/{owner}/devices/{deviceId}` | `public/cliente/index.html`, `public/shared/fb.js`. Cuestionario, perfil, lectura de rutina, historial, registro de series y sincronización de sesión en curso. |
| Reps Coach | `clients`, `perfiles`, `sessions`, `logs`, `live`, `privnotes`, `library`, `templates`, `codes`, `links`, `media`, `push` | `public/entrenador/index.html`, `public/biblioteca/index.html`. Gestión de clientes, planes, progreso, sesiones en vivo, biblioteca, notas privadas y códigos legacy. |
| Dashboard PC | `meta/trainer`, `meta/profile`, `clients`, `perfiles`, `sessions`, `logs`, `library`, `templates` y notificaciones | `public/pc/index.html`. Carga colecciones globales del entrenador legacy y presenta agregados. |
| Compartido / Firebase | SDK y configuración en `public/shared/fb.js`, `firebase-config.js`; reglas en `public/firestore.rules`; proyecto de emuladores en `firebase.json` | Auth Google popup/redirect, puente Google de Android, sesión anónima, Firestore listeners, registro de FCM, enlaces de inicio y reglas legacy más rutas P0-C. La configuración cliente contiene un project ID de producción, pero nunca se utilizó para conectar ni leer datos. |
| Android | `android-reps/app/src/main/java/com/entreno/reps/MainActivity.java`, `PushService.java`, `RestReceiver.java`; recursos Firebase en `android-reps/app/src/main/res/values/firebase.xml` | `MainActivity` integra autenticación Google y puente al WebView, además registra token FCM. `PushService` recibe push; `RestReceiver` publica notificación local de descanso. No se consultó ni modificó el keystore/configuración sensible. |
| PWA / almacenamiento local | `public/sw.js`; localStorage disperso en las apps | El service worker cachea recursos de la app; no es una copia de Firestore. `public/entrenador/index.html` conserva borradores de sesiones activas y estado de UI; `public/cliente/index.html` conserva borradores/selecciones; `public/biblioteca/index.html` conserva anotaciones locales de biblioteca. Lo que solo esté offline no es legible por una migración de servidor. |

### Modelo legacy observado en el código

- `clients/{legacyId}` mezcla identidad básica (`name`, edad/objetivo y marcas de cuenta), código de vinculación, preferencias del coach, rutina (`routine`, `moves`, `patternPrefs`, `tplPrefs`) y estado de progresión (`progMode`, `progDec`, reset y descarga). La aplicación también guarda datos de cuestionario/perfil incrustados en algunos clientes (`quiz`, `perfil`).
- `perfiles/{legacyId}` contiene respuestas del cuestionario, preferencias, datos corporales y antecedentes como lesiones. El cliente escribe su perfil y el entrenador legacy lo lee.
- `sessions/{id}` / `logs/{id}` contienen `clientId`, fecha, ejercicios, series, repeticiones, carga/peso y unidades, además de atributos de esfuerzo, dolor, volumen, duración, cardio y decisiones de progresión según la ruta del código.
- `live/{clientId}` es una sesión no finalizada compartida; los consumidores guardan ejercicios/series temporales, marcas de actualización y presencia. Los borradores pueden existir solo en localStorage.
- `library/{id}` guarda definición del ejercicio, series/repeticiones/descanso, equipo y sustituciones. `templates/{id}` representa plantillas; `media/{id}` referencia recursos visuales.
- `privnotes/{clientId}` son notas privadas del coach; `privnotes/_anim3d` es un documento especial de la biblioteca, no una nota de cliente.
- `codes/{code}` facilita el flujo viejo de enlace; `links/{uid}` relaciona el UID Auth con ID de cliente y código. No se consideran una prueba suficiente de titularidad por sí solos.
- `push/{owner}/devices/{id}` contiene tokens FCM y metadatos de dispositivo/agente. La migración no copia tokens. `waitlist/{uid}` son solicitudes de coach, no clientes.
- Auth observado: Google popup/redirect, credencial Google desde Android y usuarios anónimos. Un cliente legacy sin Auth no tiene identidad autenticada que pueda verificarse automáticamente.

Las reglas legacy usan el único `meta/trainer.uid` y referencias `links`; no hay una regla comodín que conceda acceso general. Mantener esas reglas no concede acceso implícito a las rutas del nuevo modelo. Las pruebas de reglas actuales verifican que el coach legacy no entra en el modelo P0-C. El service worker puede mantener temporalmente JavaScript antiguo en dispositivos; no se debe retirar la compatibilidad legacy hasta desplegar y medir una transición versionada.

## 2. Destinos y referencias

Se implementan rutas Firestore con alternancia válida colección/documento:

| Legacy | Destino | Política de identidad/propiedad |
|---|---|---|
| `clients/{legacyId}` | `people/{personId}`, `clientIdentities/{personId}`, `legacyIdentityMap/{legacyId}` | `personId = p_ + primeros 32 hex SHA-256 de `reps-legacy-person-v1:{legacyId}`. Es estable e idempotente; el ID legacy original queda mapeado, no se borra. El campo visible `note` se conserva en clientIdentities; el campo privado heredado `notes` pasa a privateNotes si falta el documento específico. |
| Rutina/progresión dentro de `clients` | `coachTenants/{coachUid}/clientPlans/{personId}`; cuenta independiente en `people/{personId}/clientPlans/current` | Se conservan los campos de programa existentes. El historial no se mueve con el plan. |
| `perfiles/{legacyId}` y perfil/cuestionario incrustado | `trainingProfiles/{personId}` | Preserva respuestas, lesiones y preferencias; documentos originales permanecen intactos. |
| `sessions/{id}`, `logs/{id}` | `trainingRecords/{personId}/sessions/{id}` y `/logs/{id}` | Conserva ID de documento, fechas y payload (incluye pesos, reps y progresión); reemplaza `clientId` por `personId`. No se reordena el historial. |
| `live/{legacyId}` | `trainingRecords/{personId}/sessions/legacy-live-{legacyId}` | Snapshot con `lifecycle: in_progress`; no cierra ni interpreta la sesión. |
| `privnotes/{legacyId}` | `coachTenants/{coachUid}/privateNotes/{personId}` | Privado del tenant inicial. `_anim3d` pasa a `coachTenants/{coachUid}/settings/legacyAnimationNotes`. |
| `library`, `templates`, `media` | Subcolecciones respectivas de `coachTenants/{coachUid}` | IDs de documento se conservan y la propiedad se asigna al coach legacy explícitamente validado. |
| `links/{authUid}` | `authIdentityMap/{authUid}` | Solo si hay documento link, cliente existente, código actual coincidente y usuario existente en Auth Emulator. Nunca se usa nombre/correo/código solo. |
| `codes`, `push`, `waitlist` | Sin copia en esta fase | Se dejan intactos en legacy: códigos son credenciales antiguas, tokens son datos de dispositivo y waitlist no es cuenta ya activada. |

Solo se reconoce el tenant legado cuyo UID coincide con `meta/trainer.uid`, y este debe tener `coachAccounts` y `coachTenants` ya creados. Las cuentas independientes se identifican con la forma legacy exacta `clients/s_{uid}`, `solo:true`, `self:{uid}` y se asocian a Auth únicamente si Auth contiene ese UID. Si falta cuenta Auth se registra `needs-identity-review`; no se empareja por nombre ni correo. Una persona legacy sin Auth conserva identidad deportiva pero no obtiene `authIdentityMap` ni acceso cliente hasta una verificación separada.

## 3. Operación y recuperación

`functions/src/migration-service.ts` exige simultáneamente `GCLOUD_PROJECT=demo-reps`, `FIRESTORE_EMULATOR_HOST` y `FIREBASE_AUTH_EMULATOR_HOST`; el CLI ejecuta esa validación antes de cualquier operación. La herramienta no está exportada como callable ni se invoca desde la app.

```powershell
npm run migration:dry-run
npm --prefix functions run build
firebase emulators:exec --only auth,firestore --project demo-reps "node functions/lib/scripts/migrate-legacy.js --apply --legacy-coach legacy-coach-synthetic --run-id ensayo-01 --page-size 40 --max-pages 1"
firebase emulators:exec --only auth,firestore --project demo-reps "node functions/lib/scripts/migrate-legacy.js --resume --legacy-coach legacy-coach-synthetic --run-id ensayo-01"
firebase emulators:exec --only auth,firestore --project demo-reps "node functions/lib/scripts/migrate-legacy.js --reconcile --run-id ensayo-01"
firebase emulators:exec --only auth,firestore --project demo-reps "node functions/lib/scripts/migrate-legacy.js --errors --run-id ensayo-01"
firebase emulators:exec --only auth,firestore --project demo-reps "node functions/lib/scripts/migrate-legacy.js --rollback --run-id ensayo-01"
```

- `--dry-run` solo cuenta/lee, informa colecciones excluidas y declara `writes: 0`.
- Ejecución ordenada por fases y paginada por document ID (máximo 100 por página). `migrationRuns/{runId}` guarda esquema, fase, cursor por colección, estado y contadores. Se reanuda con el mismo run ID.
- Cada destino se escribe transaccionalmente junto con `migrationRuns/{runId}/targets/{hash(sourcePath,targetPath)}`. Huellas de origen/destino y errores guardan hashes, no payload ni IDs de origen. Los errores clasifican registros huérfanos, identity conflicts y cambios inesperados sin volcar datos sensibles.
- Escrituras repetidas comparan huella canonicalizada; contenido preexistente idéntico se registra como preexistente y no queda bajo propiedad de rollback. Contenido diferente es conflicto y no se sobrescribe.
- Al completar y al hacer rollback se reconcilia el contador comercial con las membresías activas reales. Un exceso respecto del límite se registra para revisión; no se archivan clientes automáticamente.
- `migrationControl/multicoach` inicializa banderas con `legacyRead:true`, `multiCoachRead:false`, `dualWrite:false`, `cutover:false`. Esta herramienta no activa lectura/escritura/cutover nuevos.
- Para un cliente independiente, `people/{personId}/clientPlans/{planId}` queda bajo su identidad autenticada; no puede consultar el plan de otra persona. Los planes vinculados quedan dentro del tenant del coach.
- La reconciliación compara cada manifiesto destino con huella esperada. Rollback elimina solo documentos creados por el run y que conservan su huella; conserva destinos preexistentes/modificados y los originales legacy. `migrationRuns`, manifiestos y el control de migración se mantienen para auditoría y diagnóstico.
- Una caída antes de guardar el cursor vuelve a leer la página y verifica escrituras ya hechas; una caída después del cursor empieza en la página siguiente. No existe transacción global entre páginas. Errores de origen permanecen para revisión y se vuelven a evaluar en un reintento.
- El dry-run y el backfill no son un snapshot serializable del origen. Durante una migración real, una escritura legacy posterior a que el cursor haya pasado puede no aparecer en ese run. Requiere congelar escrituras en una barrera coordinada o instalar primero un journal/dual-write versionado y luego hacer una pasada incremental por watermark. Esta herramienta todavía no ofrece ese protocolo de producción.

## 4. Compatibilidad y riesgos funcionales

No hay adaptadores multi-coach frontend en esta entrega. La compatibilidad se prepara manteniendo intactas las colecciones legacy y dejando banderas en lectura legacy; aún hace falta construir un adaptador dual-read/dual-write, negociar sincronización de dispositivos antiguos y definir una fecha/criterio de corte. No se debe aceptar escritura legacy concurrente indefinida después del snapshot: usar exportación incremental/versiones o congelar brevemente escrituras durante la pasada final.

Google y Auth anónimo se representan mediante UIDs Auth verificados en el emulador; las cuentas anónimas deben elevarse/conservar el mismo UID al vincular un proveedor. Clientes sin Auth requieren invitación nueva y consentimiento de identidad. La herramienta no adjudica cuentas automáticamente.

Una sesión local sin sincronizar no se migra. `public/sw.js` usa cache network-first para navegación/JS con fallback al cache y `skipWaiting()`/`clients.claim()`; el nombre actual `entreno-v178` no negocia compatibilidad de esquema, y al activar borra los caches viejos. No hay acknowledgment de versión por dispositivo ni protocolo para drenar localStorage. Antes de corte: publicar una versión puente que anuncie `appBuild/schemaVersion`, avise cuando hay borradores, exporte drafts a una cola local versionada (IndexedDB con ID de operación), los sincronice idempotentemente y guarde confirmación server-side; conservar la versión vieja en modo solo lectura hasta confirmar cada dispositivo o vencer una ventana de compatibilidad aprobada. El backend debe rechazar escrituras legacy después de la barrera con mensaje de actualización, nunca borrarlas silenciosamente. No migrar tokens push automáticamente: registrar dispositivos nuevamente bajo la identidad validada y limpiar tokens revocados mediante backend.

### Transición versionada propuesta (no implementada)

1. **V0, legado:** conservar lecturas/escrituras actuales y los documentos originales; registrar `appBuild`, última conexión y estado de borradores por dispositivo, con datos mínimos.
2. **V1, puente:** enviar una app web y Android compatible con `schemaVersion=1`. Antes de migrar, sincronizar toda sesión incompleta y su cola local con `operationId` idempotente. Mantener una copia local recuperable y no activar `skipWaiting` hasta mostrar/aceptar el estado de actualización; limpiar caches solo después de acknowledgment.
3. **V1 shadow:** backfill por páginas con `sourceUpdateTime`/watermark y manifiesto; las nuevas escrituras pasan por backend que escribe fuente y destino con revision/idempotency. Mientras existan V0 clients, capturar sus writes por trigger durable con deduplicación y control de orden por `updateTime`, además de reconciliación periódica; monitorear errores y diferencias. El trigger por sí solo no se considera atomicidad.
4. **V2 fence:** cuando dispositivos elegibles hayan sincronizado o se haya cerrado la ventana anunciada, activar reglas/backend que rechacen escrituras legacy con `upgrade-required`; cerrar el journal, ejecutar delta final, reconciliar conteos/huellas y comparar sesiones, progresión y rutinas antes de mover lectores.
5. **Cutover:** cambiar `multiCoachRead` únicamente tras aprobación de conteos y consultas de muestra sintéticas; conservar fuente legacy en solo lectura. Mantener la ventana de rollback con escritura dual o replicación inversa idempotente y revisiones monotónicas.
6. **Rollback:** el rollback del backfill solo elimina destinos sin cambios. Si ya hubo escrituras nuevas, preservar esos destinos y reconciliar manualmente/reproducirlos a legacy antes de volver el puntero de lectura; no borrar o ignorar un target modificado. No limpiar colecciones antiguas como parte del rollback.

La herramienta asigna datos legacy de coach solo al UID indicado y validado como único coach antiguo. Si la fuente real ya tiene datos de varios entrenadores mezclados, esta heurística no es suficiente: detener migración y preparar clasificación revisada con respaldo y evidencia de tenant. El dry-run aquí cuenta registros, no pretende demostrar integridad de una base real.

## 5. Seguridad adicional (diseño, no activado)

- **App Check:** integrar tokens web y Android con proveedores adecuados; usar debug provider únicamente en emuladores. Empezar en monitorización, revisar falsos positivos y aplicar enforcement por servicio/endpoint tras rollout controlado. No se activó App Check ni servicio remoto en este trabajo.
- **Abuso distribuido:** el limitador actual de invitaciones funciona por UID; usuarios desechables pueden evadirlo. Añadir cuotas compartidas backend por operación, UID, huella de red protegida y ventana global, almacenamiento atómico con expiración, límites de concurrencia y alertas. No registrar IP/secretos en texto claro. Considerar protección de borde cuando exista despliegue; nada se activó.
- **Administrador real:** aprovisionamiento inicial fuera de la UI, por operador autorizado con MFA y aprobación de dos personas, credenciales temporales fuera del repositorio, auditoría verificable y revocación/rotación ensayada. El bootstrap actual de funciones es para emulador; no aprovisiona usuario real.
- **Respaldo/restore:** antes de migración real, export consistente/cifrado con retención y acceso separado; ejecutar restauración en proyecto aislado y comparar conteos/huellas. Firestore managed backup/export puede requerir facturación/Blaze; no habilitarlo sin decisión operativa. Export local del emulador sirve para pruebas sintéticas, no sustituye respaldo de producción.
- **Node.js 22:** `firebase.json` declara `nodejs22` y Functions declara engines `22`; build TypeScript pasa en runtime local disponible. Validar CI/emulador con Node 22 fijado antes de migración operativa; no hacer cambios de runtime implícitos.

## 6. Pruebas automatizadas

`tests/migration.test.mjs` usa únicamente `demo-reps`, reglas del repositorio y documentos sintéticos. Verifica guard de emulador, dry-run sin escrituras, paginación/interrupción/reanudación, conservación de rutina/progresión/lesiones/pesos/reps/fechas/IDs, mapeo Auth Google/anónimo con evidencia, independiente sin Auth, referencia huérfana, no copia de tokens/códigos, repetición sin duplicación, reconciliación y rollback conservando originales, además del rechazo de código legacy discrepante. `test:admin` mantiene las 45 pruebas previas y suma una prueba de aislamiento del plan independiente: ahora ejecuta 46.

La suite no prueba coexistencia real de escrituras de múltiples versiones, exportación/restauración administrada, App Check, limitación global, importación masiva ni conflicto en volúmenes de producción. Estas siguen siendo etapas previas a un cutover, no capacidades ya certificadas.
