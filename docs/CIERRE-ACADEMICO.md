# Cierre académico — Balonmano Pozuelo de Calatrava

**Asignatura:** Comercio Electrónico · **Corte documental:** 5 de diciembre de 2026

**Estado:** cierre técnico de la primera iteración; no equivale a aceptación final del club ni a puesta en producción.

## Alcance y criterio de evidencia

Este informe contrasta el enunciado con el estado del repositorio y la bitácora acumulativa del equipo `BITACORA1_25-11-2026.docx` (copia local en Descargas y documento de equipo en Drive). La bitácora describe reuniones/respuestas del club, pero no se localizaron transcripciones, actas firmadas ni respuestas originales que permitan verificar independientemente su fecha, literalidad o aprobación. Por eso se atribuyen esas decisiones a lo que registra el equipo, no a una aprobación contractual demostrada.

La evidencia técnica principal está en el código y en [`README.md`](../README.md), [`ARQUITECTURA.md`](ARQUITECTURA.md), [`CLUB.md`](CLUB.md), [`FRONTEND.md`](FRONTEND.md), [`LEGAL.md`](LEGAL.md), [`OPERACIONES.md`](OPERACIONES.md), [`LANZAMIENTO.md`](LANZAMIENTO.md) y [`RECURSOS.md`](RECURSOS.md). Las pruebas automatizadas y CI aportan evidencia de comportamiento técnico acotado; no prueban aceptación de usuario, funcionamiento en producción, cumplimiento normativo ni permisos de uso de recursos.

### Estado resumido

| Tema | Estado sustentable | Evidencia disponible | Pendiente principal |
| --- | --- | --- | --- |
| 1. Requisitos y alcance | Implementación funcional de primera iteración; trazabilidad documental parcial | Bitácora, modelos, vistas, plantillas y pruebas del repositorio | Aportar evidencias originales de entrevistas/validación y confirmar datos y alcance con el club |
| 2. Plataforma e infraestructura | Arquitectura y entorno reproducible implementados; alojamiento solo propuesto | Django/Wagtail, Compose, configuración, migraciones y documentación | Contratar/configurar proveedor, dominio, correo, copias externas, recuperación y aceptación de costes |
| 3. Marketing y posicionamiento | Base técnica SEO implementada en el checkout actual; estrategia y objetivos aún son propuesta | Metadatos, canonical, Open Graph, JSON-LD, `sitemap.xml`, `robots.txt` y pruebas específicas | Investigación de palabras clave, revisión del dominio final, Search Console y datos posteriores al lanzamiento |
| 4. Confianza y seguridad | Controles de aplicación/configuración implementados con cobertura acotada; operación real pendiente | Código, configuración, controles y pruebas automatizadas | Revisión operativa, permisos/datos/activos, restauración y revisión manual de UX/accesibilidad |
| 5. Legislación | Análisis de riesgos y borradores; cumplimiento no evaluado ni declarado | [`LEGAL.md`](LEGAL.md), modelos de publicación y fuentes oficiales citadas | Identidad, textos, bases jurídicas, contratos, derechos de imagen y determinación jurídica según uso real |

## Matriz de trazabilidad del enunciado

Estados: **Implementado** = comportamiento presente en el checkout; **Documentado** = decisión o procedimiento registrado; **Propuesto** = plan sin aprobación/operación demostrada; **Pendiente** = falta evidencia o trabajo. Una celda con varias etiquetas separa esos niveles.

### Tema 1 — Introducción al comercio electrónico

| Exigencia | Implementación/documentación | Evidencia y estado | Pendiente |
| --- | --- | --- | --- |
| Recopilar, analizar, priorizar y documentar requisitos mediante entrevistas | La bitácora recoge necesidades atribuidas a conversaciones/respuestas del club y registra cambios de prioridad. | Documentado en la bitácora; sin transcripciones, actas firmadas ni instrumento de entrevista localizado. | Adjuntar/confirmar evidencia primaria y validar requisitos priorizados con el cliente. |
| Justificar el alcance | Sitio institucional/deportivo con noticias, equipos, partidos/resultados, patrocinadores, información y catálogo informativo. | Implementado y explicado en README/arquitectura. La entrada de 25/11 registra que compra, pedido y pago quedan para fase 2; marcador en directo y boletín quedan fuera. | Confirmar que esta delimitación sigue respondiendo al cliente y dejar aceptación fechada. |
| Socios, abonados, cantera, partidos, noticias, resultados, retransmisiones y patrocinadores | Hay páginas de información, equipos, noticias, partidos y patrocinadores; datos deportivos públicos mínimos y control individual de publicación. | Implementado parcialmente por categorías. No hay afiliación/abonos, retransmisión, cuentas de socios ni marcador en directo acreditados. | Tratar solo si el club solicita y define proceso, responsable y datos necesarios. |
| Requisitos propios/diferenciadores | CMS editorial en español, catálogo informativo, calendario por temporada, visibilidad individual de perfiles y activos públicos derivados de originales privados con aprobación. | Modelos y documentación presentes; pruebas cubren rutas/componentes seleccionados. | Validación de usabilidad con personal real y confirmación de los datos oficiales. |
| Integraciones externas | Wagtail v2 publica solo contenido público; hay enlaces sociales configurables y el sitio no depende de widgets externos. El calendario y una selección de recursos se incorporaron de forma curada/manual desde materiales del proyecto. | API de lectura implementada/documentada. No se halló una fuente o sincronización en vivo para calendario/resultados, ni integración operativa de redes, pasarela, boletín o retransmisión. | Revisar fuente y permisos del material incorporado; especificar una sincronización/API solo si existe proveedor y autorización. |

### Tema 2 — Infraestructura e-commerce

| Exigencia | Implementación/documentación | Evidencia y estado | Pendiente |
| --- | --- | --- | --- |
| Elegir y justificar tecnología/CMS | Django 5.2, Wagtail 7.4, PostgreSQL 18 previsto para producción, plantillas Django, API pública de lectura; SQLite en desarrollo. Decisión favorece dominio tipado e integración editorial sin frontend separado. | Implementado y razonado en [`ARQUITECTURA.md`](ARQUITECTURA.md); versiones y soporte deben volver a comprobarse antes de una futura operación. | Comparativa económica basada en ofertas actuales y decisión formal del club. |
| Comparar alternativas | WordPress/WooCommerce aparece en la fase inicial de la bitácora; el alcance pasó a catálogo informativo. PrestaShop es alternativa de orientación comercial, no hay una evaluación práctica equivalente archivada. | Razonamiento técnico parcial; no se localizó benchmark homogéneo de TCO, plugins, soporte o seguridad. | Si la venta pasa a alcance, probar prototipo y coste de operación con requisitos y ofertas reales. |
| Autonomía editorial | Wagtail permite editar páginas/noticias/equipos/partidos/productos con estados de borrador, revisión, publicación, permisos e historial. | Capacidades del CMS/modelos documentadas; bitácora afirma prueba local de editar y publicar noticia. | Probar con usuarios y roles del club; no confundir autonomía editorial con administración del servidor. |
| Dominio, HTTPS, almacenamiento, rendimiento y disponibilidad | Compose incluye app, base de datos y proxy; HTTPS y configuración de producción están descritos. Proveedor EEE/VPS, dominio y operaciones siguen siendo una propuesta. | Arquitectura local reproducible, no despliegue. No hay medición de disponibilidad/carga real ni SLA contratado. | Decidir proveedor, región, dominio/DNS, correo, soporte y requisitos de servicio; medir bajo uso real. |
| Copias y recuperación | Existen scripts para exportar base de datos/media; la documentación plantea copia diaria, cifrado/copia externa, retención y prueba trimestral. | Script local documentado; almacenamiento externo, monitorización y restauración probada no acreditados. RPO 24 h/RTO 4 h son objetivos propuestos. | Configurar y probar copia externa, cifrado, alertas y recuperación con responsable designado. |
| Costes y escalabilidad | Se describe composición portable y límites de una instancia. La bitácora contiene estimaciones de noviembre sujetas a promociones/condiciones. | No usar estimaciones históricas como precio actual; no consta oferta aprobada ni coste total. | Obtener cotizaciones vigentes que incluyan IVA, renovación, copias, correo, dominio, mantenimiento y horas de operación. |
| Reutilización de contenido | Importación/manualidad documentada para calendario y selección de activos. | No se acreditan permisos de reutilización ni API pública del origen. | Conservar atribución, licencia/autorización y procedencia por activo/dato antes de publicación. |

### Tema 3 — Marketing y posicionamiento

| Exigencia | Implementación/documentación | Evidencia y estado | Pendiente |
| --- | --- | --- | --- |
| Estrategia coordinada web/tienda/redes | El sitio puede enlazar canales externos y la tienda es catálogo informativo. | Enlaces previstos/configurables; sin integración social automatizada ni ecommerce transaccional. Propuesta en [`ESTRATEGIA-DIGITAL.md`](ESTRATEGIA-DIGITAL.md). | Aprobación editorial, enlaces oficiales, calendario de contenido y responsable. |
| Palabras clave/local SEO | Se localizó una lámina de análisis SEO con propuestas y cifras de ejemplo. No se localizaron exportaciones de las consultas ni datos de Search Console que permitan reproducirlas. | Material académico de referencia y nuevas hipótesis en la estrategia. Las cifras de la lámina quedan sin validar. | Contrastar denominación/localidades con el club y datos de Search Console después de publicar. |
| SEO/AEO/GEO, HTML, metadatos, URL, imágenes, enlaces y datos estructurados | `templates/base.html` emite description, robots, canonical, OG/Twitter; `club/seo.py` deriva título/description, URL canónica y JSON-LD para organización, noticias, partidos, equipos, catálogo y páginas. `robots.txt` y sitemap XML se sirven desde rutas propias; imágenes sociales usan rendiciones aprobadas. | Implementación y pruebas específicas están en el árbol actual (`club/tests.py`); esto acredita rutas/casos probados, no indexación, validez externa de todos los esquemas ni posicionamiento. La estrategia AEO/GEO sigue siendo propuesta editorial. | Revisar la salida frente al dominio definitivo y los datos confirmados; ejecutar validadores externos después del despliegue, Search Console y revisión de contenido, textos alternativos y enlaces. |
| Rendimiento/accesibilidad | CSS y recursos locales, rendiciones WebP y pauta WCAG 2.2 AA como objetivo. | Revisión de nueve rutas a tres tamaños, teclado y axe en Chromium, documentada en [validación](VALIDACION-CIERRE.md). Sigue pendiente la evaluación completa. | Medir páginas representativas y corregir teclado, foco, contraste, texto alternativo, responsive y rendimiento antes del lanzamiento. |
| Acciones e indicadores | La estrategia define indicadores propuestos. | Sin línea base de producción ni analítica autorizada. | Acordar objetivos tras periodo inicial; documentar privacidad y umbrales antes de instalar analítica. |

### Tema 4 — Confianza y seguridad

| Exigencia | Implementación/documentación | Evidencia y estado | Pendiente |
| --- | --- | --- | --- |
| HTTPS, cuentas, contraseñas, roles y permisos | Configuración productiva contempla HTTPS/cookies seguras; autenticación del CMS y roles editoriales; limitación de intentos mediante django-axes. | Implementado en código/configuración según bitácora y documentación; HTTPS efectivo depende del despliegue. | Probar configuración final, MFA/segundo factor del acceso administrativo y revisión periódica de cuentas. |
| Actualizaciones, copias y recuperación | Lockfiles, CI, contenedores y guía operativa; copia local exportable. | Automatización técnica parcial; proveedor/copia externa y restore sin verificación de producción. | Establecer calendario, alertas, restauraciones y responsable postproyecto. |
| Datos mínimos y privacidad | Modelos deportivos exponen nombre, dorsal, posición y retrato aprobado con control de visibilidad; originales de imágenes no se sirven directamente. Sin expedientes médicos/inscripciones/pagos. | Diseño/documentación presente; no prueba de consentimiento ni legitimidad de cada dato/foto real. | Confirmar finalidad, base jurídica, conservación, derechos, edad, autorizaciones y retirada con el club. |
| Integraciones externas | No hay widgets/embeds de redes por defecto; API externa solo lectura de contenido público. | Limita dependencias técnicas/cookies; no sustituye evaluación de los proveedores contratados. | Revisar transferencias, encargos, credenciales, alcance y seguridad si se añade servicio externo. |
| Identificación y contactos | Modelo `ClubSettings` y páginas legales contemplan datos institucionales. | Los campos editables no son prueba de que identidad/contactos/textos definitivos estén publicados o aprobados. | Confirmar denominación, NIF, domicilio, contacto y textos con el club. |
| Mantenimiento | Procedimientos y roles separados entre personal editorial y responsable técnico. | Plan documentado, responsable y proveedor futuro no contratados. | Asignación firmada, control de accesos, monitorización y plan de respuesta. |

### Tema 5 — Legislación

| Exigencia | Análisis y estado | Evidencia pendiente |
| --- | --- | --- |
| Determinar normativa según funciones y tratamientos | `LEGAL.md` es análisis/borrador. El catálogo no tiene checkout; no se concluye que ya haya servicio de venta a distancia. RGPD/LOPDGDD aplican según datos, finalidad y base jurídica reales. | Inventario definitivo de tratamientos, responsables/encargados, bases, conservación, derechos, contratos y revisión jurídica. |
| Información del prestador y comunicaciones electrónicas | La LSSI contempla identificación accesible del prestador; el contenido definitivo no puede rellenarse sin datos confirmados. | [Ley 34/2002, texto consolidado](https://www.boe.es/buscar/act.php?id=BOE-A-2002-13758), art. 10; validar supuesto y datos del club. |
| Datos personales y menores | Aplicar minimización, transparencia, seguridad y derechos; la edad relevante para consentimiento no resuelve por sí sola el resto de bases jurídicas ni derechos de imagen. | [RGPD](https://eur-lex.europa.eu/eli/reg/2016/679/oj/spa) y [LOPDGDD 3/2018](https://boe.es/buscar/act.php?id=BOE-A-2018-16673); revisar cada tratamiento y caso de menores. |
| Cookies | No añadir medición/marketing ni embeds que instalen cookies sin análisis y configuración correspondientes. La guía AEPD es interpretativa y debe revisarse con la implementación. | [Guía sobre el uso de las cookies, AEPD](https://www.aepd.es/es/documento/guia-cookies.pdf). |
| Venta online futura | Si se habilitan pedido y pago, habrá obligaciones precontractuales y de consumo adicionales; la pasarela/redirección no elimina las obligaciones del vendedor. | [TRLGDCU, texto consolidado](https://boe.es/buscar/act.php?id=BOE-A-2007-20555&p=20250103&tn=1), entre otras, art. 97; análisis específico antes de construir. |
| Accesibilidad | WCAG 2.2 AA es objetivo de diseño, no certificación. La Ley 11/2023 regula accesibilidad de determinados productos/servicios, incluido ecommerce para consumidores, y prevé excepción para microempresas que presten servicios; su aplicación al club depende de quién presta el servicio y del alcance real. | [Ley 11/2023](https://boe.es/buscar/act.php?id=BOE-A-2023-11022), arts. 2–3; [WCAG 2.2](https://www.w3.org/TR/WCAG22/). No afirmar aplicabilidad o exención sin revisión jurídica. |
| Fotografías, escudos y materiales de terceros | Los hashes y el inventario de [`RECURSOS.md`](RECURSOS.md) aportan procedencia técnica, no licencias ni consentimiento. | [LO 1/1982](https://www.boe.es/buscar/act.php?id=BOE-A-1982-11196) y régimen de propiedad intelectual aplicable; obtener autorización/licencia y revisar derechos de imagen antes de publicación o portfolio. |

## Entregables académicos y huecos documentales

**Localizados:** bitácora acumulativa hasta el 25/11/2026; documentación técnica del repositorio; modelos, migraciones, fixtures y pruebas; historial Git; pipeline CI. También se localizó el archivo local «Análisis SEO del Balonmano Pozuelo.png». Se conserva como material de clase, separado de un estudio de datos reproducible. [Validación de diciembre](VALIDACION-CIERRE.md) recoge las comprobaciones ejecutadas para este cierre.

**No localizados en el repositorio ni en las fuentes de equipo consultadas:** transcripciones/actas originales de entrevistas; aceptación formal del alcance; documento final rubricado por el cliente; presupuestos/ofertas aprobados; contrato de hosting y encargo de tratamiento firmado; inventario completo con licencias de imágenes/escudos; informes de pruebas de usuario y accesibilidad; evidencia de producción o de Search Console. Su ausencia en lo consultado no prueba que nadie los conserve fuera del proyecto.

## Aportaciones y presentación profesional

El registro académico identifica un equipo de cinco. La relación nominal se conserva en la bitácora del equipo y queda fuera de este caso de estudio. La bitácora propone responsabilidades por persona para el plan de continuación; no debe confundirse esa planificación con una atribución exhaustiva de líneas ya entregadas. El historial Git permite atribuir commits a las identidades que aparecen en él, pero no mide esfuerzo ni autoría conceptual compartida. Presentar contribuciones individuales mediante commits concretos revisados y tareas verificables, sin porcentajes.

Para un CV/caso de estudio son defendibles: diseño e implementación de una aplicación Django/Wagtail para gestión editorial deportiva; modelado de temporadas, equipos, noticias y partidos; API pública de lectura; publicación con permisos/revisión; configuración reproducible y separación entre activos originales y versiones aprobadas; decisiones de privacidad y límites de alcance. Debe describirse como proyecto académico/prototipo local de primera iteración mientras no haya despliegue y aceptación verificables.

## Recomendación de publicación

No publicar el repositorio actual ni crear una copia pública hasta revisar historial completo, configuración, datos de prueba, retratos, escudos, marcas, textos y procedencia/licencias. Para un portfolio, preparar una copia independiente con historial nuevo, datos sintéticos y recursos propios o con permiso escrito, y volver a inspeccionar todos los objetos Git, no solo el árbol actual. La decisión de licencia del código requiere confirmación del titular; la presencia de una licencia declarada no sustituye la revisión de derechos de terceros.
