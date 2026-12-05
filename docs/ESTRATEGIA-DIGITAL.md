# Propuesta de estrategia digital y visibilidad

**Estado:** propuesta de trabajo para revisión del club y del equipo del proyecto. La base técnica de SEO está implementada en la versión actual del repositorio y cuenta con pruebas específicas; esto no constituye un plan de marketing aprobado, un estudio de volumen de palabras clave ni una prueba de que el sitio esté indexado.

**Alcance del producto:** sitio informativo del club y el deporte, con CMS editorial y catálogo de productos. La bitácora del 25 de noviembre aplaza expresamente los pedidos, la compra, el pago, los marcadores en directo y el boletín a una fase posterior.

## 1. Posicionamiento y función de cada canal

El sitio del club debe ser la fuente duradera y accesible de información actual. Las cuentas sociales externas pueden dirigir a páginas canónicas del club; la web puede enlazar a cuentas oficiales verificadas. Conviene no duplicar información importante únicamente en las redes. No hay constancia de que funcionen una conexión con API, inserciones de redes sociales, una lista de correo ni campañas de publicidad de pago.

| Canal | Función en esta iteración | Decisión o comprobación pendiente |
| --- | --- | --- |
| Sitio oficial | Identidad del club, equipos, noticias, calendario y resultados, patrocinadores y catálogo informativo | Confirmar nombre oficial, temporada, contactos, pabellón, fechas y fuente de cada dato público. |
| Cuentas sociales | Difusión y conversación en los canales que el club confirme como oficiales | Confirmar URL y titularidad de las cuentas. Mantener enlaces sencillos; las inserciones requieren revisar privacidad, cookies y proveedor. |
| Buscadores | Facilitar que se encuentre información local y de equipos, así como noticias recientes | La aplicación genera metadatos, etiquetas canonical/OG, JSON-LD, sitemap y directivas robots. Tras publicar el dominio, verificar la configuración del host, la indexación y la titularidad de Search Console. |
| Buscadores y respuestas de IA | Hacer que las páginas factuales sean comprensibles y atribuibles al club | Usar respuestas concisas, encabezados descriptivos y datos coherentes. Ningún método garantiza aparecer citado o alcanzar una posición en respuestas generadas. |
| Catálogo | Explicar los productos del club y dirigir a un contacto o canal confirmado, si se aprueba | No es una compra en línea. No publicar precios, existencias, compromisos de entrega ni instrucciones de pago sin verificar. |

**Tono editorial:** español claro, práctico y arraigado en la localidad. Priorizar una hora, equipo, rival, lugar y fecha de actualización confirmados frente a superlativos promocionales. Identificar la temporada para que no se confundan partidos antiguos con los actuales. Publicar solo contenido multimedia autorizado para el uso previsto.

## 2. Intención de búsqueda e hipótesis de palabras clave

Las siguientes hipótesis se basan en la identidad del proyecto y sus tipos de página. En Descargas existe una lámina de clase, «Análisis SEO del Balonmano Pozuelo.png», que ilustra densidad, sugerencias de búsqueda, tendencias y dificultad. Sin exportaciones ni consultas reproducibles que respalden sus cifras, la propuesta usa los temas de búsqueda y deja los volúmenes y CPC pendientes de verificar. Validar con el club el nombre oficial, la escritura de la localidad, las competiciones y la temporada vigente. Evitar repetir palabras clave de forma artificial y no añadir afirmaciones sin respaldo, como «oficial», salvo autorización.

| Grupo de intención | Búsquedas de ejemplo por validar | Página o contenido adecuado |
| --- | --- | --- |
| Club y búsqueda local | `balonmano Pozuelo de Calatrava`, `club balonmano Pozuelo de Calatrava` | Presentación y contacto del club, con nombre, ubicación y contacto confirmados. |
| Encontrar equipos | `equipos balonmano Pozuelo de Calatrava`, nombres de equipo/categoría junto a la temporada | Páginas de equipo con categoría, temporada y campos públicos de plantilla confirmados. |
| Calendario y resultados | Equipo + `calendario`, `partidos` o `resultados` + temporada | Páginas de partido con fecha, hora local, rival, pabellón y estado explícitos; señalar u omitir los campos no confirmados. |
| Noticias | Nombre del club/equipo + evento o anuncio concreto | Noticias fechadas, con título informativo, resumen y enlaces a páginas relacionadas de equipo o partido. |
| Patrocinadores | Nombre del club + nombre del patrocinador | Listado con permiso, logotipo/enlace correctos y descripción útil. |
| Productos | Nombre del club + tipo de producto | Página de catálogo informativa solo si los datos del producto y el canal de contacto están verificados. |

### Flujo de investigación ligero

1. Preguntar al club qué nombre exacto, localidades, competiciones y categorías quiere asociar al sitio.
2. Antes del lanzamiento, revisar manualmente sugerencias de búsqueda y páginas de resultados competidoras; anotar fecha y región. No presentar sugerencias como datos de volumen.
3. Una vez verificado el dominio, usar Google Search Console u otra herramienta de webmaster seleccionada para consultar impresiones, clics, consultas e indexación. Tener una cuenta en una herramienta no demuestra que haya tráfico, y un periodo corto no permite establecer una tendencia fiable.
4. Revisar mensualmente las consultas y páginas de destino reales con la persona responsable de contenidos; modificar títulos y textos solo cuando mejore la claridad y refleje datos confirmados del club.

## 3. Principios de contenido para SEO, AEO y GEO

**SEO (visibilidad en buscadores):** el código ofrece alternativas para título y resumen, rutas legibles de Wagtail, etiquetas canonical/OG, JSON-LD, sitemap y salida robots. La persona responsable de contenidos aún debe redactar textos editoriales precisos y diferenciados, enlaces contextuales y alternativas textuales para imágenes; el despliegue debe usar el dominio definitivo. Los datos estructurados deben describir hechos visibles en la misma página.

**AEO (contenido orientado a responder preguntas):** responder al comienzo de la página pertinente las dudas prácticas habituales: quién juega, cuándo y dónde, qué temporada cubre la página y si el resultado es definitivo. Usar encabezados que identifiquen el tema. Distinguir un evento programado de un partido disputado e indicar cuándo se confirmó por última vez la información del calendario.

**GEO (visibilidad en motores generativos):** mantener nombres coherentes del club y sus equipos, títulos descriptivos, fechas claras, enlaces a páginas autorizadas del club y fuentes identificadas cuando proceda. Ofrecer información original y útil, no texto genérico de relleno. No existe un «marcado GEO» fiable que garantice aparecer en respuestas de IA; las citas y referencias deben tratarse como observaciones, no como resultados prometidos.

**Base semántica y de accesibilidad:** un encabezado principal significativo, subencabezados ordenados, enlaces y botones nativos, foco de teclado visible, etiquetas útiles para formularios si se incorporan en el futuro, alternativas textuales para imágenes informativas y contraste suficiente. WCAG 2.2 AA es únicamente un objetivo de diseño; el proyecto no cuenta con una auditoría completa de conformidad documentada. Las comprobaciones automáticas no sustituyen la revisión con teclado y lector de pantalla.

### SEO técnico implementado en la versión actual

- La plantilla pública compartida genera la descripción de la página, directiva robots, URL canónica, título/descripción/sitio/imagen/URL de Open Graph y tarjeta de Twitter. Las páginas con parámetros de consulta reciben `noindex,follow`.
- El título SEO y la descripción de búsqueda usan los campos de página de Wagtail, con textos alternativos derivados del resumen, introducción, cuerpo o título disponibles.
- `club/seo.py` genera JSON-LD para la organización deportiva y, según la página, `NewsArticle`, `SportsEvent`, `SportsTeam`, `Product`, organización patrocinadora, colección o página web genérica. El esquema de partido usa su estado, las funciones de local/visitante y la fecha; incluye la hora solo si está confirmada. Los enlaces de la organización y sus logotipos proceden de la configuración del club y de imágenes aprobadas.
- `/sitemap.xml` enumera las páginas visibles del sitio Wagtail actual y excluye subárboles restringidos; `/robots.txt` permite rastrear el sitio público, excluye `/admin/` y `/api/` e indica el sitemap. Estas directivas orientan el rastreo, pero no controlan el acceso.
- `club/tests.py` contiene pruebas específicas de metadatos, seguridad del esquema, sitemap y robots. Las pruebas no demuestran indexación en Google/Bing, aceptación por validadores externos, canonical correcto en el dominio publicado ni rendimiento en buscadores.

Como seguimiento, comprobar siempre los datos estructurados frente a la página visible y el soporte actual de Schema.org y de cada buscador. El marcado `Product` del catálogo describe el elemento informativo sin `Offer`; no debe interpretarse como precio, existencias o posibilidad de compra. El marcado de organización patrocinadora tampoco demuestra por sí solo una relación formal más allá de lo que afirma la página publicada.

### Comprobaciones técnicas y de contenido pendientes para publicar

- [ ] Confirmar que `SITE_URL` contiene el host HTTPS definitivo; comprobar las URL canónicas y del sitemap en el dominio publicado, no en localhost o preproducción.
- [ ] Previsualizar las tarjetas Open Graph con recursos aprobados y verificar que no se expone ninguna versión privada de una imagen.
- [ ] Revisar que el sitemap incluya las páginas públicas previstas y la raíz correcta del sitio Wagtail tras configurar producción.
- [ ] Validar `robots.txt` en la raíz pública; sus directivas no son una barrera de seguridad.
- [ ] Validar externamente una muestra de JSON-LD y comparar cada campo con datos visibles y confirmados; no insinuar que se pueden comprar los productos del catálogo.
- [ ] Confirmar encabezados, enlaces de contenido, enlaces internos contextuales y alternativas textuales útiles; los metadatos no sustituyen la calidad del contenido ni la accesibilidad.
- [ ] Comprobar que los enlaces relacionados conectan equipos, partidos, noticias y patrocinadores cuando sea útil.
- [ ] Revisar en la versión final el diseño adaptable, el teclado, el contraste, el desbordamiento de contenido y el rendimiento representativo.
- [ ] Comprobar que el host real responde con los códigos esperados, HTTPS y redirecciones al host canónico, y que la preproducción no se indexa.

## 4. Plan de medición

No fijar objetivos numéricos de crecimiento hasta que el sitio tenga un dominio verificado y una línea base. Indicadores propuestos:

| Objetivo | Indicador | Fuente y frecuencia | Límite de interpretación |
| --- | --- | --- | --- |
| Visibilidad en buscadores | Impresiones, clics, CTR, consultas y tendencias de páginas de destino | Search Console; mensual tras publicar | Registrar el periodo y la propiedad; los clics no equivalen a visitantes únicos ni a participación en el club. |
| Encontrar información útil | Visitas a equipos, calendario/resultados actuales y noticias; uso de enlaces internos | Medición aprobada que preserve la privacidad o agregados del servidor; mensual | No añadir cookies de analítica hasta revisar finalidad, configuración y avisos. |
| Actualidad del contenido | Proporción de partidos actuales con fuente/fecha confirmada; páginas antiguas revisadas | Lista editorial; antes de cada jornada y cambio de temporada | No completar horas o resultados ausentes con suposiciones. |
| Accesibilidad y usabilidad | Incidencias críticas de teclado/lector de pantalla y defectos adaptables | Revisión manual en cada publicación más pruebas automáticas | Una puntuación o análisis automático no justifica afirmar conformidad. |
| Observaciones AEO/GEO | Referencias atribuibles correctamente o respuestas muestreadas, si están disponibles | Muestra manual periódica con fecha y consulta registradas | Es volátil e incompleto; no es un KPI de posicionamiento ni está garantizado. |
| Información de patrocinadores | Visitas/clics a destinos de patrocinadores aprobados | Medición agregada respetuosa con la privacidad, si se aprueba | No instalar píxeles de seguimiento de terceros por defecto. |

Fijar objetivos cuando exista un periodo inicial de medición estable y un acuerdo con el club. Evitar objetivos de vanidad basados en un tamaño de audiencia no verificado. Si no se aprueba analítica, usar registros agregados disponibles del servidor con revisión explícita de privacidad y retención, o limitar el informe a los datos de Search Console.

## 5. Integraciones y procedencia del contenido

La arquitectura actual favorece el contenido editable en el CMS y los enlaces frente a dependencias en tiempo de ejecución. La API Wagtail v2 expone contenido público en modo de solo lectura. Los materiales del proyecto describen partidos incorporados manualmente y una selección de imágenes y escudos; esto no demuestra que exista un feed en vivo de la liga ni que haya permiso para volver a publicar el material de origen.

| Candidato | Estado actual | Requisitos antes de añadirlo |
| --- | --- | --- |
| Perfiles de redes sociales | Se pueden configurar URL salientes; no se ha verificado ningún feed o inserción | El club confirma la cuenta y la URL exacta; revisar privacidad y cookies si se insertan contenidos. |
| Fuente de partidos/resultados | Contenido precargado y curado manualmente; no consta sincronización en vivo | Confirmar fuente, licencia/condiciones, responsable de actualización, disponibilidad de API y comportamiento ante fallos. |
| Boletín | Aplazado en la primera iteración | Definir finalidad, base jurídica, consentimiento y retirada, proveedor, conservación y seguridad. |
| Proveedor de pago | Aplazado; la bitácora nombra candidatos, pero no demuestra contrato ni aprobación actual de API | El club selecciona proveedor y obtiene condiciones y tarifas vigentes; revisar aspectos jurídicos y técnicos. Si el diseño lo permite, dejar el tratamiento de tarjetas al proveedor y validar el resto de obligaciones. |
| Analítica y píxeles | No habilitados por defecto | Decidir si son necesarios; minimizar datos, documentar proveedores/transferencias y obtener el consentimiento requerido antes de cookies no esenciales. |
| Herramientas para webmasters | Propuestas para después del lanzamiento | Verificar titularidad y acceso a la cuenta; publicar únicamente el dominio definitivo y su sitemap. |

Para cada imagen, escudo, partido o texto importado, conservar URL/archivo de origen, fecha, autor o titular de derechos si se conoce, licencia o permiso escrito, atribuciones requeridas y alcance de publicación previsto. Una suma de comprobación identifica el archivo, no demuestra titularidad ni permiso.

## 6. Calendario editorial y responsabilidades (propuesta)

- **Antes de la temporada:** confirmar nombres de equipos, temporada, pabellones, contactos oficiales, permisos de patrocinadores y fuente del calendario; archivar o identificar claramente las páginas de temporadas anteriores.
- **Antes de cada jornada:** verificar hora, pabellón y rival con la fuente autorizada del club; publicar las correcciones con la persona responsable de contenidos.
- **Después de cada partido:** publicar el resultado solo cuando esté confirmado y enlazar las páginas pertinentes de equipo y noticias.
- **De forma continua:** una persona editora prepara el borrador; una persona revisora autorizada comprueba los datos y recursos; una persona publicadora lo hace visible. Antes del lanzamiento, asignar personas y accesos mediante el flujo de Wagtail del club.
- **Al final de temporada:** revisar partidos antiguos, visibilidad de plantillas y permisos de imágenes; conservar el historial útil con etiquetas de temporada.

El club y el equipo deben confirmar nombres y responsabilidades reales. La bitácora académica propone un reparto de tareas; no demuestra que se aceptaran estas funciones operativas futuras.

## 7. Alternativas e implicaciones operativas

El sitio actual con Django/Wagtail ofrece modelos específicos del dominio, borradores/revisiones/permisos editoriales y una aplicación pública integrada. El equipo editorial puede gestionar el contenido en el CMS, pero sigue haciendo falta una persona técnica para actualizaciones, copias, alojamiento y respuesta a incidentes.

WordPress puede encajar en un sitio centrado en contenidos y ofrece un ecosistema amplio de complementos, pero cada complemento añade decisiones de selección, actualización, compatibilidad y soporte. WooCommerce encaja mejor si los requisitos pasan a incluir catálogo comercial, carrito, pedidos y compra; también amplía el alcance de pagos, cumplimiento de pedidos, información al consumidor y mantenimiento. PrestaShop se orienta al comercio y merece evaluación si las ventas en línea se convierten en el objetivo principal, no para un catálogo meramente informativo. Son apreciaciones cualitativas de adecuación, no una comparación de funcionalidades, clasificación de seguridad ni estudio del coste total.

No se indican precios actuales de proveedores ni costes totales. Comparar ofertas escritas y vigentes con supuestos equivalentes: renovación del dominio, aplicación/base de datos gestionadas o administración del servidor, almacenamiento y salida de datos, copias externas, correo, horas de soporte, impuestos, migración, horas de mantenimiento, recuperación y precio de renovación. La propuesta de alojamiento en el EEE y objetivos de copias descrita en la arquitectura no está contratada hasta que el club apruebe proveedor y presupuesto.

## 8. Condiciones legales y de privacidad

El catálogo informativo actual no demuestra que exista un proceso de contratación a distancia. Si se incorporan pedidos o pagos, antes de implementarlos habrá que evaluar la información del vendedor y las obligaciones precontractuales que correspondan en materia de consumo y comercio electrónico. Véase [`CIERRE-ACADEMICO.md`](CIERRE-ACADEMICO.md) para las fuentes oficiales de España/UE y los límites de este análisis.

Antes de habilitar analítica, formularios, boletín, pagos, inserciones o fotos públicas, documentar finalidad, datos, base jurídica, destinatarios/encargados, conservación, derechos y seguridad; revisar avisos, condiciones de proveedores y comportamiento de cookies. Confirmar los derechos de todas las imágenes, escudos y materiales de terceros. Esta propuesta no constituye asesoramiento jurídico ni una declaración de cumplimiento.
