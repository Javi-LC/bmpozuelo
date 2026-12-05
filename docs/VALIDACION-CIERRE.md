# Validación y cierre técnico

**5 de diciembre de 2026 · base `07fe1c8` más los cambios locales de cierre**

La web y el panel se validaron localmente. El producto está preparado para la entrega académica y para una revisión del club. La puesta en producción y la aprobación final requieren evidencia adicional.

## Cambios realizados

| Área | Cambio y alcance |
| --- | --- |
| SEO | Campos editables de Wagtail para título y descripción, canonical basado en `SITE_URL`, Open Graph, sitemap XML y robots. JSON-LD para organización, noticias, equipos, encuentros y fichas de catálogo. Un partido sin hora confirmada conserva la fecha sin publicar una hora técnica. El catálogo no emite una oferta transaccional. |
| Privacidad y visibilidad | Las vistas de partidos comparten la comprobación de visibilidad del equipo relacionado. Si el equipo se retira, el partido conserva el contenido que sigue publicado y muestra «Equipo del club» en el lugar del nombre relacionado. La API sigue devolviendo la relación como nula. |
| Interfaz | Se conserva el diseño facilitado. Se mejoró el contraste del enlace activo en el menú móvil, se añadió navegación disponible sin JavaScript y se corrigió el texto alternativo de portada para usar el contenido editorial de la imagen. La portada ofrece rendiciones WebP adaptadas al ancho visible. |
| Entrega | README en inglés, cabecera y diagrama SVG originales, capturas de escritorio, tablet y móvil y secuencia editorial con datos de demostración. |

## Pruebas ejecutadas

| Comprobación | Resultado |
| --- | --- |
| Instalación limpia en Windows | Clon local en ruta con espacios, instalación con `uv sync --frozen` y Python 3.14.7, migraciones SQLite, carga inicial y dos arranques independientes del lanzador. Pasaron nueve rutas y readiness en ambos arranques. La segunda ejecución conservó la portada y la cuenta ficticia. |
| Análisis | `ruff check .`, `ruff format --check .`, `manage.py check --fail-level WARNING` y `makemigrations --check --dry-run` pasaron. No se añadieron migraciones. |
| Django | 38 pruebas en SQLite y 38 en PostgreSQL 18 local. Incluyen contenido público frente a borradores/restringidos, roles, privacidad de imágenes, retirada, catálogo y SEO. |
| Navegador | Chromium con Playwright a 1440 × 1000, 800 × 1024 y 390 × 844. Nueve rutas públicas por tamaño y acceso al panel desde los tres. Sin desbordamiento horizontal en las pantallas revisadas, errores de JavaScript o peticiones a otros orígenes en la navegación pública probada. |
| Accesibilidad | Teclado para el enlace de salto y el menú, apertura y cierre con Escape, navegación móvil sin JavaScript y revisión de contraste. axe-core 4.11.1 no detectó incidencias en las reglas WCAG 2.0 y 2.1 A/AA ejecutadas sobre las rutas públicas de la demo. Se comprobó el reparto responsive del panel. Quedan por cubrir lector de pantalla, auditoría completa WCAG 2.2, otros motores y dispositivos reales. |
| Carga local | Chromium registró aproximadamente 0,5 MB de transferencia de recursos de portada en la base de demostración antes de aplicar la rendición móvil. La comprobación sirve para detectar recursos rotos y dimensionar los estáticos. No mide Core Web Vitals de usuarios, capacidad de tráfico ni rendimiento en el dominio final. |

La prueba aislada usó la configuración de desarrollo y datos ficticios. El clon limpio también comprobó que los recursos curados del repositorio se pueden importar localmente. Las capturas son de la aplicación real con la base sintética. La fotografía de portada se generó con ImageGen a partir de una descripción de una jugadora adulta ficticia en pleno lanzamiento, vista de espaldas, con equipación granate sin escudos, marcas ni patrocinadores. [Imagen de demostración](portfolio/demo-hero.webp).

### Recorridos de edición

Se configuró una tarea de aprobación en la base de pruebas y se utilizaron dos cuentas desechables, asignadas a **Redacción del club** y **Publicación del club**. Se creó un borrador de cada tipo, se comprobó su ausencia en HTML y API, se envió a revisión y se aprobó desde la cuenta de publicación. Una modificación guardada como borrador mantuvo la versión pública anterior. Después se publicó la corrección y se retiró la página. Las rutas públicas y los detalles API volvieron a devolver 404.

| Contenido | Resultado en navegador |
| --- | --- |
| Noticia | Borrador, revisión, publicación, modificación y retirada completos. |
| Equipo | Borrador, revisión, publicación, modificación y retirada completos. |
| Partido | Selección de equipo, fecha y hora confirmada, revisión, publicación, modificación y retirada completos. |
| Producto | Precio y disponibilidad informativa, revisión, publicación, modificación y retirada completos. |

El rol de redacción carecía de publicación directa y el navegador comprobó la denegación del acceso a la retirada. La tarea de revisión se configuró para la prueba. El club debe asignar responsables y activar el flujo que corresponda en su propia instalación.

## Entregables y siguientes decisiones

- [Matriz de trazabilidad y cierre de los cinco temas](CIERRE-ACADEMICO.md), [estrategia digital e indicadores propuestos](ESTRATEGIA-DIGITAL.md) y [auditoría de privacidad, autoría y publicación](PUBLICACION-PORTFOLIO.md).
- Disponibles para la entrega, además del código, la bitácora acumulativa localizada, los contratos de API y contenidos, la guía editorial y los procedimientos de operación.
- Pendientes de acreditar con el equipo y el club, las fuentes primarias de entrevistas y aceptación, la atribución de aportaciones fuera de Git y los materiales aprobados para difusión.
- Pendientes antes de lanzar, dominio y proveedor, restauración en el entorno destino, aprobación de identidad y textos legales, licencias y derechos de imagen, revisión de accesibilidad y evaluación editorial con personal real.
- La auditoría recomienda una copia de portfolio con un historial nuevo y recursos autorizados o sintéticos. Se conservó el repositorio de trabajo y su historial en privado.

## Aportaciones y CV

El historial atribuye a la identidad de Javier la base Django/Wagtail, el modelo editorial y API, la integración del frontend suministrado, los mecanismos de despliegue y copias y el lanzador Windows. El diseño visual original y los contenidos aportados se acreditan como materiales de colaboración. La bitácora y los commits no bastan para asignar porcentajes o inferir contribuciones de los demás integrantes.

> Implementé una plataforma editorial Django/Wagtail para un club deportivo, con modelado de equipos y partidos, permisos de redacción y publicación, API pública de solo lectura y arranque reproducible.

> Integré el diseño del equipo con contenido gestionable, filtros de calendario y controles de visibilidad. Validé el ciclo editorial con dos roles y probé la aplicación con SQLite y PostgreSQL.
