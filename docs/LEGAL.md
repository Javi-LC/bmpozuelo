# Privacidad y obligaciones para España

Alcance revisado el 13 de diciembre de 2026. Web institucional con noticias, equipos, partidos, patrocinadores, escuela y catálogo. El circuito de pedido y pago simulado se limita a desarrollo y pruebas. Los formularios de socios y patrocinio recogen solicitudes de contacto. El alta de socios puede sustituirse por un enlace externo y las entradas dependen de otro enlace configurable. El reto de 7 metros no requiere cuenta. Al terminar una ronda, guarda el mes y la puntuación en el almacenamiento local del navegador para mostrar su ranking personal. El sitio no recibe esas puntuaciones y se pueden borrar con los datos del sitio en el navegador.

Las fichas visibles de equipos sénior pueden contener nombre, dorsal, posición, retrato, Instagram, fecha y lugar de nacimiento, país, medidas y club de procedencia. HTML y API excluyen las fichas privadas, los equipos de formación y escuela y los menores identificados por su fecha de nacimiento. Revisar la mayoría de edad y justificar qué campos se publican, incluidos los casos sin fecha registrada.

La base aporta medidas técnicas; el cumplimiento depende también del club, sus contenidos,
proveedores y procesos. Las páginas legales importadas contienen textos de trabajo y permanecen en borrador porque faltan
la identidad jurídica, los tratamientos reales y sus condiciones. Debe revisarlas el responsable
con su asesoría antes del lanzamiento. `check_launch` comprueba presencia, no validez jurídica.

## Protección de datos

Definir finalidad y base jurídica de cada tratamiento, informar de responsable, destinatarios,
conservación y derechos, y formalizar los encargos con los proveedores. Aplicar minimización,
seguridad y protección desde el diseño. La elección de alojamiento en el EEE es una medida
del proyecto: también hay que revisar subencargados y posibles transferencias internacionales.
Para incidentes, evaluar el riesgo y la obligación de notificar a la autoridad; cuando procede,
el plazo del RGPD es de 72 horas desde que se tiene constancia. Documentar el procedimiento
para derechos y el registro de actividades, valorar la necesidad de EIPD y si corresponde DPD
según los tratamientos; el tamaño del club por sí solo no resuelve esos requisitos.
[RGPD, arts. 5, 6, 12–14, 25, 28, 30, 32–35 y 37](https://www.boe.es/doue/2016/119/L00001-00088.pdf).

La implementación no registra visitantes como socios ni crea perfiles. Conserva cuentas
del personal, sesiones de administración, intentos de acceso y el historial editorial.
No guarda IP en Axes; sí puede guardar nombres de cuenta e información técnica del intento.
El alojamiento puede tener otros registros: deben inventariarse. No existe una autorización
genérica para conservar cualquier dato porque esté en un log.

## Menores e imágenes

Cuando la base es el consentimiento, la LOPDGDD establece el régimen de los 14 años y
de los representantes legales para los menores de esa edad, con las excepciones legales
previstas. La publicación de menores exige proteger su interés superior. La inscripción
deportiva no debe interpretarse como una autorización automática para cualquier difusión.
Verificar legitimación, finalidad y alcance de cada publicación, y conservar la evidencia
fuera del CMS público. Una casilla marcada por un editor no sustituye esa evidencia.
[LOPDGDD, arts. 7 y 92](https://www.boe.es/buscar/act.php?id=BOE-A-2018-16673).

También interviene el derecho a la propia imagen y sus reglas específicas, incluidas las de
menores. Las licencias de fotografías y logos deben permitir su uso. Revisar las autorizaciones
con el responsable; no tratar la edad de consentimiento de datos como solución única para
todos los derechos de imagen.
[Ley Orgánica 1/1982, arts. 2, 3, 7 y 8](https://www.boe.es/buscar/act.php?id=BOE-A-1982-11196).

Los originales solo son archivos internos de este despliegue. Las rendiciones de una imagen
aprobada son públicas, incluso las miniaturas de edición. No subir fotos pendientes de
autorización ni documentos personales. Al retirar la aprobación, el servidor devuelve 404
para nuevas peticiones; revisar además textos, copias externas, cachés y derechos sobre el historial.

## Aviso legal, cookies y terceros

Completar identidad, domicilio, contacto y datos registrales y fiscales que correspondan.
La LSSI regula la información del prestador y las cookies: las tecnologías opcionales
necesitan la información y el consentimiento aplicables antes de usarlas; existe una excepción
para almacenamiento técnico necesario en los términos del artículo 22.2.
[LSSI, arts. 10 y 22](https://www.boe.es/buscar/act.php?id=BOE-A-2002-13758).

La navegación editorial anónima y la API no necesitan sesión propia. El panel usa sesión y
protección CSRF. En la demostración, el formulario de producto solicita una cookie CSRF al cargar y el carrito crea una cookie de sesión al usarse. El aviso de tienda describe estas finalidades. La portada muestra una selección editorial de Instagram con textos e imágenes
aprobadas que sirve el propio sitio. La sincronización opcional consulta la cuenta del club
desde el servidor y requiere una referencia de autorización para sus imágenes. El navegador
contacta con Instagram cuando la persona abre
el perfil o una publicación mediante su enlace. Si el frontend incorpora cookies opcionales
o tecnologías equivalentes, bloquearlas
antes de consentir, ofrecer aceptación y rechazo con una presentación equivalente, permitir
elección por finalidades y facilitar la retirada. Auditar también proveedores sin cookies.
[Guía de cookies de la AEPD](https://www.aepd.es/guias/guia-cookies.pdf).

En Partidos, iSquad puede comunicarse con el navegador al pulsar el botón del marco configurado. Antes de ofrecerlo al público, revisar finalidad, cookies y condiciones de terceros. El enlace directo permite consultar la fuente sin cargar el marco en la web del club.

Los vídeos, mapas, fuentes, CAPTCHA y widgets remotos pueden comunicar datos a terceros.
Cada nueva integración cambia el inventario. Los formularios deben definir su base jurídica,
información, campos mínimos, conservación, antispam y proceso de derechos. Marketing requiere
su propio análisis y baja; no convertir una solicitud de contacto en suscripción automática.

## Solicitudes de socios y patrocinio

Los formularios `/hazte-socio/` y `/patrocinar/` (módulo `support/`) se añadieron el 16/12/2026 a petición del equipo.

- **Finalidad:** que el club devuelva el contacto. No tramitan el alta, no cobran y no suscriben a comunicaciones.
- **Datos:** nombre, correo, teléfono opcional y mensaje opcional. Patrocinio añade empresa e interés. No se pide DNI ni cuenta bancaria. La solicitud de socio la hace una persona mayor de edad, sin datos de menores.
- **Información:** el propio formulario muestra responsable, finalidad, base, destinatarios, conservación y derechos. El club y su asesoría deben revisar ese texto e incluir el tratamiento en la página de privacidad.
- **Bloqueo:** en producción los formularios solo aceptan datos con la página de privacidad publicada (`SUPPORT_REQUIRES_PRIVACY_PAGE`). Hasta entonces muestran el contacto del club.
- **Acceso:** panel, con permisos propios. El grupo **Socios y patrocinio** los reúne. La API pública no expone estas solicitudes y el aviso por correo no incluye datos personales.
- **Conservación propuesta:** 12 meses. `prune_operational_data` borra las más antiguas (`--request-days`, 365 por defecto); requiere la tarea diaria descrita en operaciones.
- **Antispam:** CSRF, campo trampa, marca de tiempo firmada y tres solicitudes por correo al día. No se guarda la IP ni se usa CAPTCHA externo. El proxy debe aportar la protección volumétrica.
- **Cookies:** los formularios usan la cookie técnica CSRF.

## Pedidos de demostración

Usar datos de prueba. El pedido simulado guarda nombre, correo, teléfono, dirección si hay envío, número de socio si se declara y fecha de aceptación del aviso. Genera correos y un enlace firmado de consulta que debe tratarse como confidencial. La vista de pedido marca la respuesta como privada, no almacenable y no indexable, y evita enviar la URL como referencia de navegación. Excluir esos enlaces de registros y copias compartidos. Antes de integrar una pasarela, validar finalidad, información de compra, proveedores, retención y atención de derechos con el club y su asesoría.

## Accesibilidad

El proyecto exige como objetivo de calidad WCAG 2.2 AA; no declara que las plantillas mínimas
constituyan una web ya evaluada. Si se añaden servicios de comercio electrónico, analizar
la aplicación del título I de la Ley 11/2023 y las excepciones que realmente correspondan.
[Ley 11/2023](https://www.boe.es/buscar/act.php?id=BOE-A-2023-11022).

Si la web recibe financiación pública para diseño o mantenimiento, o presta servicios
públicos en las condiciones previstas, revisar los requisitos de la disposición adicional
primera del RD 1112/2018. No asumir que cualquier club privado está sujeto al mismo régimen,
ni que cualquier subvención deportiva equivale a financiar la web.
[RD 1112/2018](https://www.boe.es/buscar/act.php?id=BOE-A-2018-12699#da).

## Inventario inicial y conservación propuesta

Los plazos siguientes son decisiones operativas iniciales, no plazos legales universales.
El club debe aprobarlos, reflejarlos en su documentación y ajustarlos cuando corresponda.

| Información | Acceso | Propuesta y responsable |
| --- | --- | --- |
| Identidad jurídica y correos funcionales | Pública | Mantener actualizada; dirección del club |
| Noticias y activos aprobados | Pública | Revisar cada temporada y retirar cuando cese su legitimación; publicación |
| Cuentas del personal | Administración | Desactivar al terminar su función; revisar bajas y conservación del historial |
| Sesiones | Backend | 8 horas y limpieza de caducadas diaria; proveedor |
| Intentos de acceso | Backend | Eliminar los de más de 30 días con tarea diaria; proveedor |
| Historial y auditoría Wagtail | Roles autorizados | Política específica de conservación y borrado; no se purga automáticamente |
| Copias de BD y archivos | Proveedor autorizado | Propuesta: 30 días, cifradas, fuera del servidor y acceso limitado |
| Evidencias de derechos | Sistema privado ajeno al CMS | Plazo definido por asesoría y acceso restringido |

Un borrado debe considerar BD, archivos, revisiones, índices y copias. Registrar las retiradas
que deban reaplicarse tras una restauración. No volver a publicar activos cuya aprobación
se retiró después de la copia. El club debe nombrar un contacto para solicitudes e incidentes
y asegurar que se atiende ese buzón.
