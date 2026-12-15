# REPS — Especificación funcional P0: integridad del registro deportivo

Fecha: 14 de diciembre de 2026. Complemento del documento maestro v1.0. Fuente: respuestas 61–90. Define requisitos, no certifica implementación. No cambiar estética ni animaciones.

## Decisiones
| ID | Regla |
|---|---|
| 61 | Primer guardado aceptado bloquea la serie para impedir doble registro; discrepancias requieren confirmación del coach. |
| 62 | Entrenamiento offline con sincronización posterior; coach ve estado de conexión y última comunicación, sin confundir desconexión con falta de actividad. |
| 63 | Recuperar sesión, ejercicio, serie y estado de cronómetro tras cierre accidental. |
| 64 | Cierre automático de sesiones abiertas a las 23:00 local, como incompletas; notificar coach y preguntar motivo al cliente (fatiga, tiempo, dolor, olvido u otro). Si olvidó finalizar, permitir verificar lo realizado y ofrecer recordatorios o revisar permisos de notificación. Proponer cambios al coach, nunca aplicar automáticamente. |
| 65 | Durante sesión el coach solo corrige la serie anterior; al finalizar puede revisar/corregir todos los registros. Permisos de edición posterior del cliente no concedidos por defecto. |
| 66 | Posponer ejercicio por máquina ocupada y retomarlo sin cambiar orden prescrito, con autorización previa del coach. Respetar estructura de bloques. |
| 67 | Registrar máquina equivalente utilizada; al terminar la serie el coach confirma si se conserva para futuras sesiones. Conservar máquina real aunque se rechace el cambio permanente. |
| 68 | No preguntar motivo por cada objetivo incumplido; detectar patrón y alertar coach. |
| 69 | Registrar repeticiones superiores; si resultan fáciles, sugerir nuevo objetivo según metodología y autorización. |
| 70 | Al finalizar incompleto, solicitar motivo: fatiga, tiempo, dolor u otro. |
| 71 | Conservar versiones históricas de prescripción, máquinas y progreso. |
| 72 | Ejercicios retirados permanecen en historial y recuperan su referencia al reincorporarse. |
| 73 | Distinguir calentamiento, aproximación, series efectivas y técnicas avanzadas. |
| 74 | Registrar duración total, ejecución, descansos y pausas prolongadas; indicar estimaciones si no existe medición directa. |
| 75 | Confirmación automática de cargas atípicas; comprobar variante y unidad kg/lb antes de comparar. |
| 76 | Cambios del coach en vivo se aplican inmediatamente a lo pendiente, sin reescribir lo realizado; respetar 85. |
| 77 | Identificar autor de cada registro y corrección. |
| 78 | Cliente puede anotar observaciones por ejercicio o serie. |
| 79 | Desvinculación retira rutinas activas del coach de la experiencia del cliente, conserva progreso propio e historial autorizado del periodo trabajado para el coach; no permite acceso a datos posteriores sin nuevo consentimiento. |
| 80 | Revinculación con autorización del cliente, recuperando historial anterior y acceso autorizado al progreso autónomo. |
| 81 | Confirmado: posponer ejercicios con permiso previo. |
| 82 | Aproximaciones extra dirigidas por coach si está supervisado; recomendaciones y flexibilidad para autónomo. Separarlas de series efectivas. |
| 83 | Nuevo objetivo dentro de sesión si rendimiento y energía permiten y regla autorizada; energía baja impide incrementar exigencia intrasesión. |
| 84 | Confirmación automática, no aprobación manual del coach, para carga atípica. |
| 85 | Si hay serie activa, aplicar modificación al concluirla; preservar prescripción original de esa serie. |
| 86 | Finalizar offline y entregar al coach al sincronizar. |
| 87 | Invalidar series erróneas sin borrar trazabilidad. |
| 88 | Distinción opcional de fallo muscular, técnico y molestias; aceptación provisional para beta, confirmar tras prueba. |
| 89 | Cliente complementa percepción de esfuerzo, energía y molestias incluso cuando coach registra sesión. Probar en beta. |
| 90 | Detectar patrones repetidos de mejora inicial y deterioro posterior; sugerir distribución de esfuerzo, descansos u orden según prioridad de ejercicios. No inferir causalidad de una sesión. |

## Diseño técnico propuesto (sujeto a auditoría)
- Identidad estable de sesión, bloque, ejercicio y serie, independiente de posición de pantalla. Separar prescripción versionada de ejecución real.
- Guardado idempotente y atómico en backend: una serie canónica por identidad; reintentos no duplican. Si dos dispositivos offline generan valores distintos, preservar candidatos y pedir resolución al coach. No usar hora del dispositivo como árbitro definitivo.
- Cola persistente local con estados pendiente/sincronizado/conflicto; no descartar al cerrar app. Reconstruir temporizadores desde marcas temporales, no reiniciar descansos por recarga.
- Sesión: activa, finalizada, incompleta; sincronización independiente del estado deportivo. Cierre programado idempotente con zona horaria IANA del cliente; considerar excepción de entrenamiento nocturno (propuesta, no requisito confirmado). Eventos offline previos al cierre se reconcilian sin duplicar ni reabrir silenciosamente.
- Permisos validados en servidor: coach vinculado autorizado, cliente dueño, sin acceso cruzado. Desvinculación revoca acceso vivo y mantiene instantánea histórica de alcance permitido. Evitar borrado físico de referencias necesarias; respetar derechos de privacidad.
- Registrar máquina real, unidad original y normalización, repeticiones, esfuerzo, tipo de serie, descansos prescritos/reales, versión de rutina y autor. Cambios/invalidaciones con auditoría.
- Alertas deduplicadas, explicables y basadas en historial comparable. No diagnosticar lesión ni alterar prescripción sin autorización; dolor requiere revisión.
- Presets autorizan reglas específicas y limitadas; guardar su versión. Comparar variantes dentro de su propia evolución, no equiparar kg entre máquinas diferentes.

## Criterios de aceptación P0
1. Dos dispositivos guardan misma serie: un registro canónico, sin duplicación; conflicto visible y resoluble.
2. Modo avión: registrar, cerrar app, reabrir y finalizar; reconectar y verificar todos los eventos exactamente una vez.
3. Recuperar cronómetro y serie tras reinicio sin perder datos.
4. Cierre 23:00 local conserva datos, notifica una vez y recoge motivo; reconciliar registros offline tardíos.
5. Coach edita serie anterior en vivo y sesión completa finalizada; cambios e invalidaciones auditables.
6. Cambio de máquina conserva datos reales e historial diferenciado; persistencia futura solo con confirmación.
7. Modificación en vivo no cambia serie en ejecución ni registros previos; próxima serie refleja versión nueva.
8. Carga atípica requiere confirmación contextual, considerando kg/lb y máquina.
9. Desvinculación bloquea acceso futuro del coach y retira rutina activa; usuario conserva progreso; revinculación exige consentimiento.
10. Calentamientos y técnicas avanzadas no se cuentan como series efectivas tradicionales por defecto.
11. Alertas de incumplimiento y distribución de esfuerzo solo ante patrones comparables y con evidencia; sin cambios automáticos fuera de reglas autorizadas.
12. Pruebas de permisos, aislamiento multi-coach, regresión de sesiones y reintentos concurrentes.

## Orden de implementación
P0-A: inventario de arquitectura, datos, sincronización y reglas de seguridad; identificar pruebas existentes.
P0-B: identidad/idempotencia, concurrencia, recuperación y offline.
P0-C: edición, versiones, cambios de máquina, permisos y desvinculación.
P0-D: cierre automático, motivos, notificaciones y estado en vivo.
P0-E: señales de rendimiento, validación de carga y progresión contextual.
No modificar visuales ni ampliar técnicas antes de estabilizar registro. Todos los estados de implementación quedan pendientes de evidencia en código y pruebas.
