# Estrategia de publicación para el portfolio

**Auditoría del árbol local y Git · 5 de diciembre de 2026**

Este documento examina la copia local de trabajo. No acredita permisos de uso de imágenes, licencias, consentimiento de las personas retratadas ni cumplimiento legal. El repositorio original no se publica como parte de esta estrategia. La propuesta describe una copia de portfolio independiente, con contenido de demostración y un historial creado desde cero.

## Estado de Git

| Comprobación | Resultado |
| --- | --- |
| Rama de trabajo | `main` en `07fe1c8`, igual a `origin/main` durante la revisión. |
| Tags | No se encontraron tags. |
| Historial de la rama | 15 commits. Catorce muestran la autoría de GitHub `Javi-LC`; uno es un commit de importación con el correo universitario personal. |
| Referencias locales | Además de `main` y `origin/main`, existe una referencia temporal local bajo `refs/codex/`. El reflog y la base de objetos conservan commits de amend y rebase sin referencia normal. No hay motivo para asumir que la limpieza visible de la rama elimina estos objetos. |
| Secretos | Gitleaks 8.24.3 no informó coincidencias en las referencias y reflogs examinados, en 171 objetos textuales de la base Git ni en documentos y recursos curados revisados. El escáner no certifica que los datos personales, derechos de imagen, propiedad intelectual o autorizaciones sean adecuados para publicar. |
| Configuración operativa | `.env`, SQLite local, `media/`, `staticfiles/`, `backups/`, `.venv/` y `assets/` están ignorados. Los dos archivos de entorno que sí se versionan son ejemplos con marcadores y valores de desarrollo; hay que seguir comprobándolo en la copia de publicación. |

La auditoría se limitó a las referencias disponibles en el clon y los objetos que Git conserva localmente. La igualdad local entre `main` y `origin/main` no inspecciona el historial de otros clones, forks o copias externas.

## Recursos identificados

El proyecto mantiene un inventario con procedencia y SHA-256 en `resources/club/content.json`. Esos datos permiten identificar la fuente, pero no acreditan una autorización de difusión o licencia. La propia guía de recursos dice que falta la revisión correspondiente del club.

- **17 retratos de plantilla**. Las transformaciones optimizadas están versionadas en `resources/club/images/`. El manifiesto de ejecución enlaza cada retrato a una ruta de origen que contiene un nombre. La carga editorial también conserva registros de plantilla importados, de modo que reemplazar solo las imágenes no anonimiza la demostración.
- **19 marcas de patrocinadores, 13 escudos de equipos rivales, escudo y cartel del club**. Son marcas de terceros o del club. El árbol auditado no contiene documentos de licencia o autorizaciones para volver a publicar sus archivos como material de portfolio.
- **PDF municipal de inscripción 2026/27**. Está versionado como descarga para la web. El archivo local es una hoja en blanco. La ficha de recursos confirma que se obtuvo de material aportado, no permiso general para redistribuirlo.
- **Fuentes tipográficas**. Barlow y Oswald se sirven localmente y sus archivos OFL se incluyen. Conservar esos avisos en cualquier distribución que las mantenga.
- **Mockup web**. El HTML de referencia se describe como facilitado. El historial y el árbol no demuestran quién diseñó cada parte o con qué condiciones puede difundirse.
- **Originales ignorados**. La carpeta local `assets/` contiene cientos de archivos de origen. La documentación la identifica con fotografías, una guía de competición, logos, material editorial y ficheros de diseño. Mantenerla y cualquier exportación derivada fuera de la copia pública hasta revisar los derechos con el responsable del club.

La normalización y el borrado de EXIF que documenta el proceso de importación reducen metadatos técnicos en los archivos transformados. No eliminan los rostros, nombres, marcas ni la necesidad de permiso para exhibirlos.

## Recomendación para una versión pública

Crear un caso de estudio reproducible con personajes, clubes y competición ficticios. La copia pública debería mantener la arquitectura y el funcionamiento del CMS, y usar una selección de recursos con origen y licencia claros.

| Mantener tras revisión | Sustituir por material sintético | Mantener privado |
| --- | --- | --- |
| Código propio, migraciones y tests; documentación técnica redactada para la demo; fixtures sintéticos; capturas de la web usando únicamente contenido inventado; fotografías de stock con licencia de reutilización comprobada. | Escudo, sponsors, rivales, retratos, nombres de deportistas, noticias y partidos actuales; PDF de inscripción; identidad, contactos y enlaces que atribuyan el sitio al club real. Usar ilustraciones originales o retratos generados de personas ficticias, marcas tipográficas creadas para el caso de estudio y textos de demostración claramente ficticios. | Archivos de consentimiento y autorización, identidades legales no publicadas, contactos personales, base de datos, cuentas, medios cargados por usuarios, variables de entorno, credenciales, copias, registros, originales y documentos aportados. |

Antes de incluir una captura, recorrer la web pública, la API y el panel con la base sintética. Revisar visualmente todas las imágenes y textos. Los borradores pueden seguir produciendo miniaturas de administración, por lo que un volcado del panel también debe llevar datos ficticios. No dejar URLs a perfiles, mapas, redes o servicios de un tercero que revelen inadvertidamente la identidad del club real.

## Publicación sin historia sensible

No conviene reutilizar los commits existentes como historia del portfolio. Aun cuando la rama principal se limpie, un correo personal y commits reescritos quedan en reflogs u otros clones, y las transformaciones conservan nombres en el manifiesto. La revisión de producto debería preparar una carpeta aislada que contenga una selección explícita de código y documentación, datos de prueba sintéticos y recursos autorizados. Inicializar un repositorio nuevo dentro de esa carpeta genera una historia sin los commits de origen.

Mantener en el original local cualquier material de cliente, fotos, mockup, base SQLite y archivos ignorados. En la copia pública, verificar antes del primer push:

1. No aparece `assets/`, `media/`, `db.sqlite3`, `.env`, `backups/`, `staticfiles/` ni `.venv/`.
2. El manifiesto de demo, fixtures, imágenes renderizadas y documentos no contienen nombres reales, metadatos personales o rutas de origen.
3. No se distribuyen retratos, marcas, diseños, fuentes ni documentos sin permiso identificable. Los avisos de licencia de software de terceros acompañan a la distribución que los requiera.
4. `git log`, autores, correos, árbol, historial de borrados, búsqueda de secretos y contenido del ZIP se revisan sobre la carpeta de demo. Ejecutar un escáner de secretos también sobre el historial inicial.
5. Se conserva un inventario de qué recursos son propios, sintéticos, licenciados o autorizados y qué avisos deben acompañar a la distribución.

El primer push, la creación de un repositorio público independiente y cualquier cambio de visibilidad requieren una decisión expresa del autor.

## Autoría y presentación profesional

El historial actual sirve como evidencia de cambios registrados en Git. Catorce commits de la rama principal usan la identidad `Javi-LC`, y el commit restante usa el mismo nombre con un correo académico. Esos datos respaldan qué identidad registró cambios en este clon. No equivalen a una revisión de contribuciones de todos los integrantes, no fijan porcentajes y no demuestran la autoría del frontend entregado, el material del club o el contenido de la guía.

La descripción profesional puede atribuir a Javi la implementación que respalda el código e historial, indicando colaboración con el club y el equipo sin asignar responsabilidades ni proporciones no documentadas. Para separar aportaciones, contrastar con el historial académico, las actas, entregables, entrevistas y repositorios del equipo, si existen.

## Evidencia consultada

`git status`, `git log --all`, `git reflog --all`, `git for-each-ref`, `git fsck`, `git cat-file --batch-all-objects`, `resources/club/content.json`, `docs/RECURSOS.md`, `docs/LEGAL.md`, `AGENTS.md`, reglas de `.gitignore` y Gitleaks 8.24.3. No se modificaron el historial ni los recursos existentes para esta auditoría.
