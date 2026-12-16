# Recursos facilitados e integración

El 14/10/2026 se incorporó el HTML facilitado, conservado en `resources/club/original-mockup.html`.
Su paleta, tipografías, cabecera, tarjetas, plantillas y distribución se mantienen en
`static/club/site.css` y `templates/club/`. Las rutas son páginas reales de Wagtail;
la navegación y los filtros funcionan también sin JavaScript. El script del frontend
controla el menú móvil y el reto de lanzamientos. Las fuentes Barlow y Oswald se sirven
localmente con sus licencias OFL.

La fotografía de portada muestra a Sol Azcune en un lanzamiento. Procede de la
página 79 de la Guía RFEBM 2026/27 y se carga con el importador de recursos del club.
La silueta se recorta con la máscara `static/club/images/hero-player-mask.webp`, de borde
suave y con las proporciones de la foto (510 × 600). Si se cambia la foto, hay que generar otra máscara.
La composición usa la imagen editorial de Wagtail si falta
la fotografía o se retira su aprobación. Las noticias y el próximo partido se leen
del CMS. La franja de titulares respeta la preferencia de movimiento reducido.
El escudo se obtiene de los ajustes del club y se muestra si está aprobado en Wagtail.

El reto de 7 metros es una simulación local. El marcador y la mejor ronda se mantienen
en memoria durante la visita a la portada. El juego alterna entre las porteras visibles
del primer equipo femenino que tienen un retrato aprobado en Wagtail, por orden de dorsal.
Si no hay retratos disponibles, muestra una silueta.
La pista, la red y la textura del balón se dibujan en Canvas con coordenadas 3D. La textura
se recrea a partir del patrón blanco y verde del [Joma J.A.P. Pro talla 2 de la Liga Guerreras](https://www.rfebm.com/producto/6-x-balon-joma-jap-pro-talla-2-liga-guerreras/).
Los tiros simulan gravedad, giro e impactos contra la red, la portera y el suelo.
Con movimiento reducido, el juego muestra directamente el resultado del lanzamiento.

## Material incorporado

Las publicaciones de la selección inicial de Instagram se verificaron en el perfil
[@bmpozuelocva](https://www.instagram.com/bmpozuelocva/) el 9 de diciembre de 2026.
El manifiesto conserva los enlaces y resúmenes propios de la selección. Los originales
se consultan en Instagram al pulsar una tarjeta. Las miniaturas se gestionan como imágenes
aprobadas en Wagtail. La instalación local de revisión usa fotos originales del
perfil. Los archivos de ese CMS se guardan en `media`.

- Escudo y cartel de temporada extraídos de las páginas 76–77 de la guía facilitada.
- Retratos y fichas deportivas del primer equipo femenino, fotografías de la historia del club e imágenes de equipación del catálogo.
- Cuerpo técnico de la guía y junta directiva de `Extras.txt`.
- 19 logos de patrocinadores y colaboradores y 13 escudos de rivales.
- Las 26 jornadas de 2026/27, según el calendario de la página 77 de la guía.
- Documento municipal en blanco de las escuelas deportivas 2026/27, publicado como descarga.

La guía corrige el año de fundación del mockup: 2007. No contiene horarios confirmados
ni resultados actuales, por lo que no se inventan. `time_confirmed=False` indica que la
hora almacenada en `starts_at` es técnica y no debe mostrarse como un horario real.
La inscripción municipal conserva su plazo original de agosto; no se anuncia como abierta.

La ampliación del 12 de diciembre incorpora datos biográficos y deportivos del primer equipo.
Las fichas públicas excluyen los equipos de formación y escuela y los menores con fecha de nacimiento registrada.
Los campos no documentados se dejan vacíos. El original y el archivo de fotos aportados
son referencias para revisar la publicación; no prueban por sí solos la licencia o autorización.
La referencia `ASSETS-20261014-*` identifica la procedencia del recurso y no una certificación legal.
Antes de producción corresponde al club completar su revisión de derechos.

El prototipo simulaba directo, compras y boletín. La versión actual muestra un calendario editable y ofrece un catálogo integrado, con pedidos y pago simulados en local. La selección de Instagram usa recursos servidos por el sitio y admite sincronización opcional. En Partidos se puede configurar el acceso al contenido externo de la federación.

## Archivos y mantenimiento

`resources/club/content.json` describe los recursos seleccionados, su procedencia y SHA-256.
`resources/club/images/` contiene versiones optimizadas sin metadatos EXIF. Los originales
aportados permanecen en `assets/` y no se sube el archivo completo de 300 MB al repositorio.
La web enlaza el formulario municipal en blanco y el dosier de patrocinio incorporado con los recursos del club. La guía completa de competición se conserva como fuente.

Para recrear la selección desde los originales, con `assets/` disponible:

```sh
uv run --with pymupdf==1.28.2 python scripts/prepare_club_assets.py
```

Para cargar el material curado en una base de datos nueva:

```sh
uv run python manage.py migrate
uv run python manage.py import_club_assets --publish
uv run python manage.py runserver 0.0.0.0:8000
```

El importador valida los hashes y conserva las ediciones existentes. No reimporta retratos
revocados ni reemplaza páginas editadas. Sin `--publish`, las páginas nuevas quedan en borrador;
las imágenes siguen siendo activos aprobados para difusión, igual que el resto de la biblioteca.
Si primero se importan borradores, publicarlos desde el panel tras revisarlos: volver a ejecutar
el comando no cambia el estado de páginas que ya existían.
No añadir este comando al arranque automático de producción ni publicar estos contenidos
en un entorno real sin la revisión correspondiente del club.

Los títulos, noticias, páginas informativas, juntas, hitos, equipos, fichas, staff, patrocinadores
y jornadas se gestionan desde Wagtail. Los modelos de ficha tienen `is_public=False` por defecto:
una fila nueva solo aparece si un editor habilita su publicación. Las imágenes conservan su
comprobación de aprobación en cada petición; no servir `resources/` ni `assets/` por URL.
