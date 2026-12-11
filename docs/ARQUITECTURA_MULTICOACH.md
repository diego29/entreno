# Diseño P0-C: arquitectura multi-coach para Reps

Estado: arquitectura incremental. P0-C.1/C.2 agrega el esquema y reglas; P0-C.3 agrega callables administrativas; P0-C.4/C.5/C.6 agrega invitaciones de clientes, límites comerciales transaccionales y transferencias. Validado solo con datos sintéticos en Auth/Firestore/Functions Emulator. No implementa interfaz ni cobros reales; no se consultaron datos reales.

## 1. Objetivos y decisiones

- El entrenador pasa a ser un tenant aislado. El UID de Firebase Auth identifica a la persona, pero la pertenencia a un coach se deriva de documentos de membresía administrados por backend.
- El historial deportivo pertenece al perfil de cliente, no al coach. Una relación con entrenador concede acceso temporal y explícito, sin copiar ni cambiar el propietario del historial.
- Los roles de administrador, coach y cliente son independientes. Ningún campo de rol editable desde Firestore por el SDK cliente otorga privilegios.
- La prueba, los límites y la suscripción se verifican en backend al crear o activar clientes. El frontend solo presenta el estado recibido.
- La migración conserva los IDs y datos legacy durante una etapa de compatibilidad; la reversión se hace mediante un interruptor de lectura, sin borrar los originales.

## 2. Esquema de datos propuesto

Los nombres son conceptuales y deben cerrarse junto con el diseño de reglas e índices antes de implementar.

| Ruta | Propietario y propósito |
|---|---|
| `platformAdmins/{uid}` | Marcador de administrador, escrito solo por backend. Solo este marcador concede el rol; custom claims pueden servir como caché firmada, no como campo editable por el cliente. |
| `coachAccounts/{coachUid}` | Estado de acceso de la cuenta: `pending/active/suspended/closed`, fechas y datos operativos. No contiene trial ni estado de facturación. Solo backend puede cambiarlo. |
| `coachTenants/{coachUid}` | Configuración privada de tenant. UID estable permite que el tenant se corresponda con el coach sin IDs suministrados por cliente. |
| `coachTenants/{coachUid}/memberships/{personUid}` | Relación actual entre coach y cliente: `active/revoked`, fechas, actor y permisos. La clave incluye el tenant; los writes sensibles se hacen con backend. |
| `people/{personUid}` | Identidad deportiva permanente y metadatos mínimos del cliente. `personUid` es aleatorio/estable, no se deriva de correo, código ni coach. No contiene datos administrativos del coach. |
| `authIdentityMap/{authUid}` | Mapeo privado escrito por backend de un UID Firebase (Google o anónimo) a `personUid`; permite varias identidades Auth para una persona mediante reconciliación backend. No es legible/escribible desde clientes. |
| `legacyIdentityMap/{legacyClientId}` | Mapeo privado backend-only de IDs `clients/{id}` legacy, incluso clientes sin cuenta Auth, a `personUid` y tenant inicial. |
| `trainingProfiles/{personUid}` | Respuestas del cuestionario y preferencias deportivas del cliente. Solo cliente propietario y coaches con membresía activa pueden leer; el cliente escribe sus respuestas. |
| `trainingRecords/{personUid}/sessions/{sessionId}` | Historial deportivo propiedad del cliente. Cliente propietario puede leer/escribir sus registros; coaches activos solo leen. Nunca se cambia el propietario al transferir. |
| `trainingRecords/{personUid}/logs/{logId}` | Registros por ejercicio, con `sessionId`, fecha y payload deportivo. Mismas condiciones que sesiones. |
| `coachTenants/{coachUid}/clientPlans/{personUid}` | Plan y rutinas que administra ese coach. Coach activo escribe; el cliente propietario y vinculado lee. Al cambiar de coach se crea plan del nuevo tenant sin mover el historial. |
| `invitations/{invitationId}` | Solo hash del secreto, `coachUid`, expiración, estado, uso, límites y auditoría. Sin código claro. Backend únicamente. |
| `subscriptionPlans/{planKey}` | Límites y gracia configurables por administración, sin precios. Solo backend; la prueba conserva los valores fijos de 30 días y cinco clientes. |
| `clientOperations/{operationId}` | Idempotencia de operaciones de invitación, membresía y transferencia; contiene solo hashes/IDs internos y estado. Backend únicamente. |
| `invitationAttempts/{attemptId}` | Ventana y contador de intentos por UID con UID hasheado; no conserva tokens. Backend únicamente. |
| `subscriptions/{coachUid}` | Estado comercial separado: `trialing/active/past_due/canceled/expired`, periodo, plan y referencia externa. Escritura solo backend/webhook verificado. |
| `adminAudit/{eventId}` | Eventos administrativos/comerciales (provisión, suspensión, facturación y migración), sin payload deportivo. Backend escribe; administradores leen. |
| `adminOperations/{operationId}` | Huellas idempotentes y respuestas administrativas sin tokens de invitación ni datos deportivos. Backend únicamente. |

### Separación administrativo/deportivo

El estado de acceso de un coach vive en `coachAccounts/{coachUid}`; su estado comercial y fechas de prueba viven en `subscriptions/{coachUid}`. Un coach puede estar activo con plan vencido durante una gracia comercial, o suspendido por una acción administrativa aunque su suscripción esté pagada. Las decisiones de autorización comprueban ambos estados según operación, sin mezclarlos en un solo campo.

La identidad deportiva tiene ID permanente `personUid`, asignado por backend una sola vez. Para clientes legacy sin Auth, se crea desde su ID legacy y se conserva en `legacyIdentityMap`; para usuarios anónimos o Google, backend registra su UID en `authIdentityMap`. El enlace de Google a una cuenta anónima debe conservar el UID si Firebase Auth lo permite; si una persona termina con dos UIDs, una función de recuperación autenticada reconcilia la identidad, sin fusionar por correo o código a ciegas. La persona conserva sus registros aunque cambie de coach.

La información de cobro, invitaciones y auditoría vive fuera de perfiles e historial deportivo. Los administradores operan sobre metadatos administrativos, pero no tienen reglas de lectura en las colecciones deportivas. No existe acceso de soporte a datos deportivos en esta versión inicial.

## 3. Roles y permisos

| Actor | Permisos principales | Fuente de autoridad |
|---|---|---|
| Administrador de plataforma | Gestionar coaches, suspender/reactivar, ver estado comercial y auditoría. Sin lectura deportiva. | Documento `platformAdmins/{uid}` creado por backend; nunca por el SDK cliente. |
| Coach | Gestionar su tenant y clientes activos; leer perfiles e historial de personas con membresía activa en su propio tenant; asignar rutinas bajo su tenant. | `coachAccounts/{suUid}.accountStatus == active` y membresía bajo `coachTenants/{suUid}`. |
| Cliente vinculado | Leer su propio historial y perfil; agregar datos deportivos propios; compartir con su coach activo. No puede editar membresías, pagos ni permisos. | UID propio y membresía activa consultada por reglas. |
| Cliente independiente | Leer/escribir su propio perfil, rutinas propias e historial. Servicio gratuito inicial sujeto a política de abuso, no a cupo de coach. | Mapeo backend `authIdentityMap/{authUid}` a `personUid`; no necesita membresía de coach. |
| Usuario anónimo legacy | Acceso temporal igual al cliente solo para su UID y relación existente; sin crear nuevas relaciones de coach o cuentas administrativas. | UID anónimo ya vinculado y estado de compatibilidad. Migrar mediante `linkWithCredential` preservando UID cuando sea posible. |

Las reglas deben denegar por defecto. No usar un rol global `client` para conceder acceso a datos de otra persona. Una persona que sea simultáneamente coach y cliente obtiene capacidades por cada recurso y comprobación, no por un único rol dominante.

## 4. Operaciones de backend

### Invitaciones de un solo uso

1. Coach activo solicita invitación. Backend comprueba su estado y entitlement/cupo antes de emitirla.
2. Backend genera secreto criptográficamente aleatorio de al menos 256 bits. Devuelve el secreto una sola vez y guarda solo su hash, coach, fecha de vencimiento, propósito y estado.
3. Cliente autenticado presenta secreto a una callable/API protegida por App Check. Backend normaliza y calcula el hash, compara en tiempo constante y devuelve un error genérico ante inexistente, vencida, revocada o usada.
4. En una transacción atómica, backend vuelve a comprobar estado de cuenta y entitlement, validez de invitación, contador de uso y cupo, crea la nueva membresía y revoca la previa del cliente. Así se conserva un solo coach activo y se impide el doble canje.
5. Revocación antes del uso invalida el registro. La revocación de una membresía y la revocación de una invitación son operaciones distintas y quedan auditadas.

No usar códigos de 6 caracteres como secreto de invitación de larga duración. El código actual puede seguir siendo un mecanismo de bootstrap legacy, pero la futura invitación debe tener alta entropía, caducidad corta y no enumerable.

P0-C.3 implementa invitaciones administrativas para incorporar coaches. P0-C.4 añade invitaciones de clientes: secreto de 256 bits, solo hash almacenado, caducidad predeterminada de 48 horas (configurable por emisión entre 1 y 48), revocación y canje de un solo uso. La invitación se puede entregar como enlace o QR en una futura interfaz; el backend solo recibe el token. La emisión no reserva cupo y el canje verifica de nuevo el cupo.

P0-C.3 incorpora invitaciones de coach emitidas por callable administrativa: secreto aleatorio de 256 bits, guardado solo como hash y devuelto solo una vez. La aceptación verifica el correo Auth actual y crea la cuenta como `pending`; solo una callable administrativa la activa. Un token con el mismo UID puede reintentarse idempotentemente; otro UID no puede reutilizarlo.

### Protección contra intentos repetidos

- App Check, autenticación requerida y límites por UID, IP/huella de riesgo y ventana de tiempo en backend.
- Retraso exponencial o enfriamiento ante fallos; límite global para detener campañas distribuidas y alertas ante anomalías.
- Respuestas externas indistinguibles para código inexistente, vencido, usado o revocado.
- No registrar el secreto claro ni incluirlo en analytics, URLs referenciadoras o logs. Redactar payloads y guardar hashes.
- Límite de emisión por coach y caducidad definida por producto. El control de cuota se realiza en backend, no solo en Security Rules.

### Prueba y suscripciones

- Al crear `subscriptions/{uid}`, backend define `trialStartedAt`, `trialEndsAt = trialStartedAt + 30 días` y `status=trialing`. Estos campos comerciales no modifican `coachAccounts/{uid}.accountStatus`.
- Durante prueba se permite un máximo de **5 clientes activos**. El conteo incluye membresías activas, no invitaciones pendientes; la activación de cada cliente valida y actualiza el contador en una transacción.
- Al superar el límite, se bloquean nuevas activaciones y se permite conservar/leer/exportar los datos según política; nunca se borran clientes automáticamente.
- Después de la prueba, entitlement refleja el plan y el límite pagado. Una tabla de planes define rangos por cantidad de clientes activos. El webhook de pagos verifica firma, idempotencia y orden de eventos. No confiar en el precio, conteo o plan enviado por el navegador.
- Usuarios independientes son gratuitos inicialmente y no consumen cupo de coach. Una vinculación posterior requiere aceptación explícita y no cambia el propietario del historial.

Las reglas mantienen `subscriptions/{coachUid}` backend-only y separan este estado de `coachAccounts/{coachUid}.accountStatus`. P0-C.3 inicia un periodo trial de 30 días al activar la cuenta. P0-C.5 aplica el límite fijo de cinco clientes durante el trial y límites configurables de planes sin precio definitivo; cada invitación y mutación de membresía valida cuenta, vigencia, gracia y cupo. Las mutaciones serializan mediante el contador `coachTenants/{coachUid}.activeClientCount`, que actualizan junto con la membresía en una transacción; tenants legacy sin contador se inicializan desde las membresías activas, y la operación administrativa permite reconciliarlo. Una suscripción `active` requiere una fecha futura `periodEndsAt`; `past_due` solo permite operaciones hasta `graceEndsAt`.

El límite de intentos de canje es diez por UID por ventana fija de 15 minutos. Se almacena un único contador por UID hasheado; la respuesta de canje no revela si un token aleatorio existe, venció, fue revocado o ya se usó. Esto frena intentos repetidos por identidad, pero no reemplaza App Check ni mitigación distribuida por IP/abuso.

P0-C.6 requiere consentimiento explícito `shareHistory: true` tanto al vincular como al cambiar de coach. En una sola transacción marca la membresía anterior `transferred`, crea la nueva relación y actualiza `people/{personId}.activeCoachUid`; los historiales permanecen en `trainingRecords/{personId}/...`. La conversión a independiente revoca la membresía, elimina el entrenador activo y conserva identidad e historial. Los clientes legacy se migran solo mediante mapeo confiable; no hay búsqueda ni fusión por nombre o correo.

Las funciones administrativas comprueban `platformAdmins/{uid}` en cada llamada (y de nuevo dentro de transacciones mutantes), contrastan su correo con Firebase Auth y revocan refresh tokens al suspender coaches o retirar administradores. Los estados de cuenta y comerciales siguen separados. Los planes y periodos de gracia son configurables administrativamente; no se almacenan precios ni se invocan proveedores de cobro. `adminReconcileActiveClientCount` recalcula los contadores dentro de una transacción. El bootstrap inicial entregado está deliberadamente limitado a `demo-reps` con Auth y Firestore Emulator; provisionar el primer administrador de un entorno real requiere un procedimiento operativo separado y revisión explícita.

### Suspensión del coach

Cambiar `coachAccounts/{uid}.accountStatus` a `suspended` bloquea acceso deportivo del coach, invitaciones y nuevas membresías aunque su suscripción esté pagada. Preserva membresías, perfiles, rutinas e historial. Los clientes mantienen acceso a su historial propio y pueden iniciar una transferencia con un nuevo coach; no se borran tenant ni datos deportivos.

### Cambio de entrenador

El cliente acepta invitación del nuevo coach. Backend activa la nueva relación y revoca la anterior en una transacción; no hay periodo con dos coaches activos. El historial se mantiene en `trainingRecords/{personUid}/...`. El backend crea un plan bajo el nuevo tenant, sin copiar el historial. Cada cambio queda auditado y puede revertirse con una operación compensatoria autorizada.

## 5. Compatibilidad temporal

El esquema actual usa `meta/trainer`, `clients/{clientId}`, `links/{uid}`, `codes/{code}`, `perfiles/{clientId}`, `logs/{id}`, `sessions/{id}`, `privnotes/{id}` y `push/{owner}/devices/{deviceId}`. El coach se resuelve por un UID global; los IDs de clientes no incluyen tenant. Las cuentas anónimas obtienen vínculo al presentar código y el flujo independiente crea `clients/s_{uid}`.

Durante la transición:

- Conservar el UID actual del coach como tenant inicial; no reasignar clientes por correo o nombre.
- Mantener IDs legacy estables, crear `legacyIdentityMap/{legacyClientId}` server-side a `personUid` y tenant, y no publicar el mapeo a clientes.
- Traducir `links/{uid}.clientId` a la identidad de persona mediante backend; no confiar en que el documento cliente pueda cambiar de propietario desde el navegador.
- Copiar `perfiles/{id}` a `trainingProfiles/{personUid}` y `logs/{id}`/`sessions/{id}` a `trainingRecords/{personUid}/logs/{id}` y `trainingRecords/{personUid}/sessions/{id}`, preservando IDs, timestamps y referencias. Mantener documentos originales intactos durante el periodo de reversión.
- `privnotes` y datos del entrenador migran a una zona del tenant, no al historial de la persona. Los documentos push deben rotarse/reinscribirse con ownership nuevo; no migrar tokens entre usuarios.
- Conservar lecturas legacy por ventana limitada. Hacer dual-write únicamente en backend o mediante una capa versionada que mantenga atomicidad/idempotencia; evitar dos escrituras cliente independientes.
- Para usuarios anónimos, preservar el UID al enlazar Google/email cuando Firebase lo permita. Si la cuenta ya se fusionó o hay colisión, exigir recuperación autenticada y resolver mapeo en backend, sin unir historiales por coincidencia de código solamente.

## 6. Estrategia de migración reversible

1. **Inventario de esquema sin datos personales:** enumerar colecciones, formatos y rutas desde código/reglas; producir conteos agregados únicamente dentro del entorno controlado.
2. **Preparación:** definir versión de esquema, índices, backend, reglas y pruebas en un proyecto demo aislado. Crear respaldos cifrados bajo política de retención antes de migrar producción.
3. **Backfill idempotente:** función administrativa paginada calcula mapeos deterministas, escribe documentos nuevos con `migrationVersion` y deja intacto legacy. Registrar contadores y hashes de IDs, no contenido sensible, para reconciliación.
4. **Validación en sombra:** comparar conteos, referencias huérfanas y permisos con identidades sintéticas. No hacer que el cliente lea nuevos datos todavía.
5. **Canary y compatibilidad:** activar lectura dual a un grupo interno; todas las mutaciones sensibles pasan por backend y escriben con clave de idempotencia. Observar errores, latencia y discrepancias.
6. **Corte gradual:** feature flag por tenant para priorizar la nueva ruta. Mantener lectura legacy y revertir el flag si falla cualquier invariante.
7. **Periodo de estabilización:** bloquear escrituras legacy al final de una ventana anunciada, exportar/retener según política y validar que ningún cliente activo dependa de ellas.
8. **Retirada:** eliminar reglas y colecciones legacy solo en una fase posterior aprobada. No borrar originales como parte del primer despliegue. La reversión deja de ser segura únicamente después de retirar o alterar irreversiblemente legacy; ese punto requiere backup probado y aprobación específica.

Condiciones de corte: ningún documento se comparte con dos tenants por error; todos los vínculos resuelven a una persona; los conteos de sesiones/logs coinciden; no hay acceso cruzado en pruebas; operaciones repetidas no duplican datos; restore/rollback ensayado.

## 7. Plan de pruebas antes de implementación

### Unitarias de reglas en emulador

- Matriz de administrador, coach A, coach B, cliente vinculado, cliente independiente, anónimo legacy y no autenticado.
- Aislamiento A/B en lectura, query, create, update, delete y listeners para perfiles, rutinas, sesiones, logs, notas, dispositivos y membresías.
- Denegación de roles/claims falsificados, `coachUid` manipulado, campos extra sensibles, referencias cruzadas y escritura directa en billing/invitations/audit.
- Cliente solo accede a su historial; coach solo a historial con membresía activa; membresía revocada/suspendida quita acceso de coach sin afectar al cliente propietario.
- Transferencia: nuevo coach obtiene acceso después de aceptación; antiguo lo pierde en el momento definido; historial mantiene IDs y número de registros.
- Invitaciones inválidas, expiradas, revocadas, usadas, canje concurrente y replay; dos solicitudes simultáneas no consumen el mismo token dos veces.
- Umbrales de 5 clientes en prueba, sexto cliente rechazado, revocación que libera cupo, suscripciones vencidas e idempotencia de webhook.
- `perfiles` para independientes; escrituras permitidas solo bajo identidad del dueño y esquema esperado.

### Backend e integración

- Tests unitarios para transacciones, hashing, expiración, limitación de intentos, estados de coach y errores genéricos.
- Pruebas con App Check/auth faltante, token anónimo, cuenta anónima convertida y revocación de refresh tokens/claims.
- Simular webhook duplicado, tardío y fuera de orden; nunca conceder entitlement por evento no verificado.
- Pruebas de migración con fixtures falsos, re-ejecución, interrupción a mitad, reconciliación y rollback de feature flag.
- Pruebas de consultas reales usadas por las pantallas: Firestore evalúa reglas por documento potencial; cada query debe incluir filtros compatibles con autorización.
- Verificación de auditoría y redacción para que tokens de invitación, datos de salud y tokens push no aparezcan en logs.

### Criterios de aceptación

- Cero lecturas o escrituras cruzadas entre coach A y B, antes y después de transferencia.
- Cliente conserva acceso a su historial al cambiar de coach o ante suspensión del anterior.
- Ningún cliente puede elevar rol, cambiar tenant, fabricar membresía o editar entitlement.
- Límites, periodo de prueba y uso único se aplican en backend bajo concurrencia.
- Migración repetible y reversible sin pérdida ni duplicación observable.
- Las reglas y funciones nuevas se validan en emulador/proyecto de prueba antes de solicitar cualquier publicación.

## 8. Riesgos y decisiones pendientes

- Definir si un cliente puede tener más de un coach activo durante una transición y quién puede editar rutinas en ese intervalo.
- Definir política de retención/exportación, consentimiento de compartir historial y procedimiento de soporte administrativo.
- Determinar el mecanismo oficial de acceso gratuito independiente y protección contra creación masiva de cuentas.
- Confirmar proveedores de pago, cancelación, impago, gracia y cálculo contractual de clientes activos.
- Fijar cuánto dura la compatibilidad de clientes anónimos y el flujo de recuperación si pierden el dispositivo.
- Validar límites de tamaño, índices, costos de reglas y límites de transacciones con volumen sintético representativo.
- La separación de datos no reemplaza cifrado de backups, políticas de acceso del personal ni revisión de Cloud Functions/credenciales.
