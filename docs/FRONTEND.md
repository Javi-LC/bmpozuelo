# Integración del equipo de frontend

## Experiencia de partido

La demo aislada de partido está en `/experiencia/?estado=prepartido`. También admite
`directo` y `victoria`. El rival, los tiempos y los goles son simulados. Para OBS,
copiar el enlace «Abrir marcador para OBS» como fuente de navegador de 460 × 130 px.
El parámetro `inicio` comparte el instante de inicio en segundos Unix entre dispositivos
con hora sincronizada. El marcador simulado sigue activo aunque se muestre un vídeo real.

La variable opcional `EXPERIENCIA_YOUTUBE_URL` admite enlaces HTTPS de vídeo de YouTube
(watch, live, embed o youtu.be). El reproductor solo se conecta tras pulsar el botón.
La demo recuerda la entrada de victoria durante 72 horas en localStorage bajo
`bmpozuelo.experiencia.demo.victoria.v1`. Reiniciar reproduce la entrada y renueva el plazo.

## Arranque

Clonar `main` y seguir el README. El comando `bootstrap_club` crea secciones vacías,
grupos editoriales y páginas legales en borrador, sin inventar contenido del club.
El panel está en `/admin/`. Solo se crea una cuenta al ejecutar `createsuperuser`.

Se puede trabajar con las plantillas Django existentes o con otro frontend que consuma
la API. Publicar ambos bajo el mismo origen simplifica la operación. Un frontend separado
puede consultar el backend desde su servidor. No hay CORS comodín ni credenciales en la API.
Si se necesita CORS para un navegador en otro origen, acordar dominios explícitos y probarlo.

## Plantillas

Modificar `templates/base.html` y `templates/club/`. Usar `pageurl`, `richtext` y `image`
de Wagtail para rutas, texto e imágenes. Usar los datos de `settings.club.ClubSettings`
para identidad y contactos. Los contenidos vienen de `page`; no de constantes visuales.

Las plantillas integran el HTML facilitado por el usuario y sus recursos curados. Mantener
la jerarquía del diseño al evolucionarlo. Las fichas y contenidos se editan desde Wagtail.
Ver `RECURSOS.md` para procedencia, importación y estados aún pendientes.

## API

Base `/api/v2/`. Páginas admite GET, HEAD y OPTIONS; metadatos del club, GET y HEAD.
Las operaciones de escritura responden 405.

| Ruta o consulta | Resultado |
| --- | --- |
| `/api/v2/club/` | Identidad y contactos públicos explícitos |
| `/api/v2/pages/` | Listado paginado de páginas públicas |
| `/api/v2/pages/{id}/` | Detalle de una página pública |
| `/api/v2/pages/find/?html_path=/noticias/` | Redirección al detalle de la ruta |
| `?type=club.NewsPage&fields=*&order=-published_date` | Noticias y campos públicos |
| `?type=club.TeamPage&fields=*` | Equipos con categoría y temporada |
| `?type=club.MatchPage&fields=*&order=starts_at` | Partidos con fecha y estado |
| `?type=club.SponsorPage&fields=*` | Patrocinadores |
| `?type=club.ProductPage&fields=*` | Productos publicados del catálogo informativo |
| `?type=club.LegalPage&fields=*` | Textos legales publicados |
| `?child_of={id}&fields=*` | Hijos públicos de una página |
| `?limit=20&offset=20` | Paginación; máximo 50 por petición |

Se pueden filtrar campos públicos de un tipo: por ejemplo,
`?type=club.TeamPage&season=2026%2F2027&fields=*`. Las consultas deben construirse con
codificación URL. El parámetro `site` está deshabilitado: la API corresponde al dominio solicitado.
El detalle de un borrador, una página restringida o una página bajo una sección retirada devuelve 404.
Una sesión editorial o una contraseña de acceso privado no cambia este contrato.

Los listados devuelven `meta.total_count` e `items`. Cada página contiene `id`, `title`
y `meta` (`type`, `slug`, `detail_url`, `html_url` y metadatos públicos disponibles).
Para campos adicionales en listados hay que solicitar `fields=*` o campos concretos.
Los detalles incluyen los campos públicos del modelo. No hay endpoints de inventario de medios.

### Campos públicos específicos

| Modelo | Campos adicionales |
| --- | --- |
| `HomePage` | `introduction` |
| `InfoPage` | `body` |
| `LegalPage` | `body`, `kind`, `version`, `reviewed_on` |
| `SectionPage` | `section`, `introduction` |
| Contenido editorial | `summary`, `body`, `image`, `image_alt` |
| `NewsPage` | Editorial + `published_date` |
| `TeamPage` | Editorial + `category`, `season` |
| `MatchPage` | Editorial + `team`, `opponent`, `competition`, `starts_at`, `venue`, `home_game`, `status`, `club_score`, `opponent_score` |
| `SponsorPage` | Editorial + `website` |
| `ProductPage` | Editorial + `price`, `availability` |

El precio del catálogo se entrega como decimal en euros o `null` cuando se omite.
La portada y la prioridad editorial de noticias se configuran en Wagtail para el HTML.
El orden cronológico sigue disponible en la API de noticias con `order=-published_date`.

La integración del 14/10/2026 añade `headline`, `season_label` y `hero_image` a inicio;
`category` a noticias; `competition`, `sponsor_name`, `roster` y `staff` a equipos;
y `round_number`, `time_confirmed`, `source_label` y `opponent_badge` a partidos.
Las fichas `roster` contienen `name`, `number`, `position`, `portrait`, `instagram`, `birth_date`, `birthplace`, `country`, `height_m`, `weight_kg` y `previous_club`. El HTML y la API excluyen las fichas privadas, los equipos de formación y escuela y los menores con fecha de nacimiento registrada. `staff` publica `role` y `name` de las filas visibles.
Si `time_confirmed=False`, mostrar la fecha y «Horario por confirmar», nunca la hora técnica.

`body` es HTML expandido por Wagtail, no Markdown. Renderizar únicamente este contenido
editorial con una política explícita de HTML permitido; nunca tratar texto de visitantes como HTML.
No hay bloques HTML libres ni embeds en el editor inicial.

`image` puede ser `null` o `{url, width, height, credit}`; `image_alt` corresponde al
uso de esa imagen en la página. `url` apunta a una rendición aprobada, no al original.
Las referencias de derechos no se exponen. No transformar URLs para acceder a originales.
Una imagen retirada devuelve 404, incluso si el frontend conserva su URL; evitar cachés persistentes.

`team` puede ser `null` si el equipo relacionado ya no es público. Cuando es público,
contiene `id` y `title`. `starts_at` es una fecha ISO 8601 con desplazamiento horario;
`status` es `scheduled`, `played`, `postponed` o `cancelled`. Usar los marcadores por
nombre de equipo, no asumir que `club_score` es siempre el resultado local.

`/api/v2/club/` devuelve `club_name`, `legal_name`, `tax_id`, `address`, `registry`,
`contact_email` y `privacy_email`. Los valores pueden estar vacíos mientras se configura el club.
El frontend no debe sustituirlos por datos inventados. Los 404 y errores usan el estado HTTP;
no depender de la redacción concreta de un mensaje de error.

## Navegación y servicios públicos

Noticias admite búsqueda, categorías y paginación. Partidos ofrece vistas de próximos encuentros y resultados, filtro por equipo, suscripción y descarga iCalendar en `/calendario/partidos.ics` y fichas de encuentro en `/calendario/partido/{id}.ics`. El contenido de la RFEBM/iSquad se ofrece si se configura su URL y el marco se carga solo a petición. La sincronización de Instagram es opcional, se ejecuta en el servidor y requiere autorización. El reto de portada conserva su mejor ronda en memoria hasta recargar.

La tienda admite filtros de catálogo. Los formularios de compra y el carrito corresponden al modo local de demostración. Las rutas de pedidos y sus datos quedan fuera de la API pública.

## Descubrimiento de contenido

Las páginas públicas generan título, descripción, URL canónica, Open Graph y datos estructurados cuando corresponde. El sitemap lista las páginas publicadas y públicas del sitio. Las variantes de listados con parámetros conservan su filtro y apuntan a la URL canónica del listado. Las páginas de error, vistas restringidas y variantes con parámetros reciben `noindex`. La URL base se configura en `SITE_URL`.

## Condiciones de entrega

Los avisos legales deben ser accesibles desde todas las páginas. Conservar las URLs
`/aviso-legal/`, `/privacidad/`, `/cookies/` y `/accesibilidad/` al publicar sus textos.
Si se usa generación estática o caché, definir invalidación y plazo de actualización al
publicar, retirar o corregir contenido. No dejar noticias o imágenes retiradas en una copia estática.

Revisar teclado, foco, lectores de pantalla, contraste, zoom y móviles. Las imágenes
informativas requieren texto alternativo. No insertar proveedores externos por comodidad
sin revisar `LEGAL.md`. Al introducir una herramienta de frontend, documentar sus versiones,
instalación, compilación, pruebas y despliegue en este repositorio.
