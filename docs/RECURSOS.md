# Recursos facilitados e integración

El 14/10/2026 se incorporó el HTML facilitado en `assets/bm-pozuelo-mockup.html`.
Su paleta, tipografías, cabecera, tarjetas, plantillas y distribución se mantienen en
`static/club/site.css` y `templates/club/`. Las rutas son páginas reales de Wagtail;
la navegación y los filtros funcionan también sin JavaScript. El script del frontend
solo controla el menú móvil. Las fuentes Barlow y Oswald se sirven localmente con sus licencias OFL.

## Material incorporado

- Escudo y cartel de temporada extraídos de las páginas 76–77 de la guía facilitada.
- 17 retratos de fichas deportivas públicas del primer equipo femenino, con nombre y dorsal.
- Cuerpo técnico de la guía y junta directiva de `Extras.txt`.
- 19 logos de patrocinadores y colaboradores y 13 escudos de rivales.
- Las 26 jornadas de 2026/27, según el calendario de la página 77 de la guía.
- Documento municipal en blanco de las escuelas deportivas 2026/27, publicado como descarga.

La guía corrige el año de fundación del mockup: 2007. No contiene horarios confirmados
ni resultados actuales, por lo que no se inventan. `time_confirmed=False` indica que la
hora almacenada en `starts_at` es técnica y no debe mostrarse como un horario real.
La inscripción municipal conserva su plazo original de agosto; no se anuncia como abierta.

No se importan fechas de nacimiento, altura, peso, perfiles personales ni fichas de menores.
Las posiciones no documentadas se dejan vacías. El original y el archivo de fotos aportados
son referencias para revisar la publicación; no prueban por sí solos la licencia o autorización.
La referencia `ASSETS-20261014-*` identifica la procedencia del recurso y no una certificación legal.
Antes de producción corresponde al club completar su revisión de derechos.

El mockup simulaba marcador en directo, compras y newsletter. Esas simulaciones se sustituyen
por contenido del CMS o estados informativos. La tienda mantiene su espacio visual, pero está
en preparación porque no se han facilitado catálogo confirmado, precios, stock ni pasarela.
No hay captura de datos, pagos o suscripciones activas. Instagram y X son enlaces, sin embeds.

## Archivos y mantenimiento

`resources/club/content.json` describe los recursos seleccionados, su procedencia y SHA-256.
`resources/club/images/` contiene versiones optimizadas sin metadatos EXIF. Los originales
aportados permanecen en `assets/` y no se sube el archivo completo de 300 MB al repositorio.
El formulario municipal revisado es la única descarga PDF pública seleccionada; la guía completa
y los demás documentos no se sirven automáticamente.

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
