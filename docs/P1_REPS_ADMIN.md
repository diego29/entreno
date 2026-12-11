# Reps Admin · P1-A.2 / P1-A.3

Estado: consola administrativa implementada para Firebase Emulator Suite. No se desplegó Firebase, no se consultó producción y no se crearon cuentas reales.

## Entrega

- `public/admin/` es la versión navegable incluida en los assets de Reps. El host configurado publica `public/`; la ruta prevista, cuando el sitio publique esta rama, es `/admin/`.
- `prototypes/reps-admin/` conserva el prototipo de diseño y su flujo local.
- La identidad visual reutiliza el ícono oficial existente `public/icons/cliente-192.png` con el wordmark Reps, Barlow Condensed, Figtree y los colores del producto. No se encontró un archivo separado de logotipo/wordmark en el repositorio.
- La consola solicita Google Authentication y usa exclusivamente Auth y Functions Emulator en `127.0.0.1`. El SDK cliente no lee Firestore ni persiste resultados administrativos. El service worker no cachea HTML, tokens ni respuestas.
- El flujo de invitación entrega el token una sola vez, lo copia a un enlace de aceptación y lo elimina de la URL al abrirlo. El invitado inicia sesión con Google en el emulador, acepta la invitación y queda pendiente hasta activación administrativa.
- Directorio, ficha, resumen, planes, cambios de cuenta, estados comerciales, registro manual del estado de pago y auditoría usan callables protegidas. La ficha solo presenta metadatos administrativos y conteos; no lee perfiles ni historiales deportivos.
- El pago manual registra estado comercial y vigencia después de un cobro por fuera del sistema. No cobra, no registra importes y no conserva datos bancarios.
- Prueba: 30 días, máximo 5 clientes activos, sin tarjeta. Los límites de prueba siguen fijos en el backend.
- Se añadió `adminListSubscriptionPlans` y `adminListAudit`. Ambas vuelven a comprobar la identidad Google verificada y el documento administrativo del lado del servidor; la auditoría expone metadatos sin cargas útiles.

## Bloqueo para consultar datos reales

La app web se fija intencionalmente a los emuladores y no tiene una ruta de conexión a producción. El bootstrap del primer administrador del backend también está limitado a `demo-reps`; el repositorio no contiene un procedimiento productivo aprobado para verificar y dar de alta la identidad de Diego Vázquez. Además, la instrucción de esta fase prohíbe despliegues y modificaciones de producción. Por eso no es posible verificar desde aquí la identidad administrativa real ni consultar datos reales de forma autorizada. No se sembró una cuenta de Diego ni se inventaron correo, UID, conteos o datos de clientes.

Para activar el perfil inicial, falta acordar y ejecutar un procedimiento operativo separado que verifique la identidad de Diego, le otorgue el permiso de plataforma en backend y cree su cuenta de entrenador/tenant con prueba. La interfaz no asume que cualquier administrador autenticado sea Diego Vázquez.

## Pruebas y límites

Las pruebas automáticas de Firebase usan únicamente Auth, Firestore y Functions Emulator. Los flujos visuales del navegador requieren emuladores locales activos; no se envían invitaciones por correo desde Firebase y el token debe compartirse manualmente por un canal seguro. No hay procesador de pagos ni un registro contable de importes. No se ejecuta el service worker sin conexión para conservar fuera de línea los datos administrativos.

El manifiesto y el service worker dejan preparada la instalación PWA. La URL `/admin/` será visible cuando se publique `public/`; esta tarea solo prepara la rama y no despliega ni publica el sitio.
