# Instrucciones para los equipos y agentes

## Objetivo y alcance

Web real de un club de balonmano en España. La base incorpora ahora el frontend HTML
facilitado por el usuario, conservado en `resources/club/original-mockup.html`, integrado con el CMS.
Conservar su jerarquía visual y sus recursos al modificarlo. Mantener el panel estándar
de Wagtail para que el club gestione contenidos sin programar.

Antes de trabajar, leer `README.md`, `docs/ARQUITECTURA.md`, `docs/FRONTEND.md` y
`docs/LEGAL.md`. No interpretar una página legal publicada como certificación de cumplimiento.

## Base que debe conservarse

- Python 3.14, Django 5.2 LTS y Wagtail 7.4 LTS; PostgreSQL 18 en producción.
- Monolito modular: `config/` para infraestructura, `accounts/` para cuentas y
  `club/` para contenidos. No sustituir el CMS ni introducir microservicios por una tarea visual.
- `uv.lock` es la referencia reproducible. Instalar con `uv sync --frozen`.
- El modelo de usuario propio ya existe. Extenderlo con migraciones si hace falta,
  sin cambiar `AUTH_USER_MODEL` en una base de datos desplegada.
- Mantener migraciones versionadas. No modificar las ya entregadas ni borrar datos para
  arreglar cambios de esquema. No usar sincronización automática de esquema en producción.

## Trabajo del frontend

Se pueden sustituir `templates/base.html` y `templates/club/*.html`, añadir estáticos propios
o construir un frontend que lea `/api/v2/`. No hay framework JavaScript elegido ni compilación
Node obligatoria. Revisar `docs/FRONTEND.md` para campos, filtros e integración.

Los contenidos reales vienen del CMS. No codificar noticias, equipos, resultados ni identidad
legal dentro de componentes. Los campos de datos representan contenido, no colores o tamaños.
Mantener páginas accesibles por URL, títulos y metadatos; tratar respuestas vacías y 404.
No convertir un error de la API en datos deportivos inventados.

## Privacidad y accesibilidad

- Sin analítica, píxeles, embeds, fuentes remotas ni cookies opcionales por defecto.
  Cualquier nueva integración requiere revisar sus datos, proveedores y consentimiento
  antes de cargarla. No cargar YouTube, mapas o widgets antes de la decisión que corresponda.
- La API solo lee contenido publicado y público del sitio. No habilitar tokens de administración
  en navegadores ni añadir endpoints de documentos, originales, usuarios o borradores.
- Las imágenes son para difusión pública, incluso sus miniaturas de administración. Mantener
  `PublicImage`, la comprobación de derechos y la ruta que verifica su aprobación.
  No exponer el volumen `media` mediante un servidor de archivos o un bucket público.
- Las referencias internas de autorización no se publican. Nunca subir consentimientos,
  DNI, información médica o datos de menores a este CMS o a fixtures del repositorio.
  Las fichas deportivas públicas del primer equipo pueden mostrar los datos que el club facilita
  para su difusión (dorsal, posición, retrato aprobado, Instagram, fecha y lugar de nacimiento,
  país, altura, peso y club de procedencia), con control individual de visibilidad. Decisión
  del equipo del 12/12/2026. Nunca se publican fichas individuales de menores ni de equipos
  de formación y escuela.
- No añadir registro, pagos, newsletter ni formularios de datos personales como parte de
  un cambio visual. Esos módulos necesitan requisitos y medidas propias documentadas.
- Usar HTML semántico, teclado, foco visible, contraste, etiquetas, textos alternativos,
  zoom y movimiento reducido. Objetivo de calidad del proyecto: WCAG 2.2 AA. Validar
  manualmente además de las herramientas automáticas; no anunciar conformidad sin evaluación.

## Seguridad y operaciones

No guardar secretos en Git, mensajes, capturas, fixtures o logs. Usar `.env` local y
variables del proveedor. Mantener CSRF y controles del backend aunque el frontend oculte botones.
El perfil de producción debe seguir fallando ante HTTP, SQLite, secretos débiles o hosts comodín.
El servidor de aplicación y la BD no tienen puertos públicos en Compose.

No ejecutar despliegues ni restauraciones sobre un servidor real sin autorización expresa
para ese entorno. Las migraciones se ejecutan una vez por despliegue. No borrar volúmenes,
usar `docker compose down -v` ni hacer `push --force` para resolver un problema.
Mantener los cambios concurrentes del usuario al integrar `main`.

## Comprobaciones antes de entregar

```sh
uv run ruff check .
uv run ruff format --check .
uv run python manage.py check --fail-level WARNING
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py test --settings=config.settings.test --noinput
```

Si se cambia persistencia o permisos, ejecutar también la suite con PostgreSQL:
`DATABASE_URL=... uv run python manage.py test --settings=config.settings.postgres_test --noinput`.
GitHub Actions comprueba ambas bases y construye Docker. Si cambia el frontend, ampliar
la verificación a sus herramientas de compilación, navegación y accesibilidad.

Los cambios de contrato necesitan documentación y pruebas de exposición de datos. No introducir
una API nueva porque cambie el diseño. Hacer commits pequeños por responsabilidad y describir
qué se verificó realmente. Seguir la autorización vigente del usuario para subir cambios.
