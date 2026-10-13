# Operación y mantenimiento

## Modelo de servicio

Para el club, contratar alojamiento gestionado y un responsable de mantenimiento con
soporte, copias y monitorización. Preferir ubicación en el EEE y verificar contrato,
subencargados y transferencias. El personal editorial utiliza el panel; no administra servidores.

La alternativa incluida es Docker Compose para un proveedor que opere el servidor.
Requiere Linux, Docker Engine y Compose v2. No se ha desplegado un servidor real.
No ofrece alta disponibilidad ni un servicio de soporte por sí misma.

## Desarrollo

Seguir el README desde la raíz del repositorio. No necesita Docker para editar contenidos
o integrar el frontend. En WSL, el entorno Python funciona mejor en el sistema de archivos
Linux si la instalación en `/mnt/c` es lenta. Opcionalmente:

```sh
UV_PROJECT_ENVIRONMENT=/tmp/bmpozuelo-env uv sync --frozen
```

Usar esa misma variable en todos los comandos `uv run` de la sesión. El entorno bajo
`/tmp` es temporal y se puede recrear. No cambiar la ruta del proyecto ni variables de sistema.

## Preparar producción

1. Definir dominio, alojamiento, SMTP, responsable técnico, privacidad y publicaciones.
2. Apuntar el dominio al servidor y permitir HTTPS. Solo Caddy publica puertos; PostgreSQL
   y Gunicorn permanecen en las redes internas de Compose.
3. Copiar `.env.production.example` a `.env.production`, completar sus valores y limitar
   los permisos del archivo. Generar secreto de Django y contraseña de BD distintos,
   aleatorios; la contraseña en `DATABASE_URL` debe coincidir con `POSTGRES_PASSWORD`.
4. Configurar `SITE_URL=https://dominio-real`, `DOMAIN=dominio-real` y `ALLOWED_HOSTS=dominio-real`.
   El dominio canónico debe ser único. Si hay alias como `www`, definir una redirección en Caddy
   y probarla; no añadirlos sin revisar los hosts y certificados.
5. Crear un acceso administrativo mediante VPN con MFA o un servicio equivalente del proveedor.
   Configurar `ADMIN_CIDRS` con las IP/redes de salida autorizadas. Por defecto solo permite
   loopback y el panel queda bloqueado desde Internet. El MFA no está implementado en Django.
6. Completar revisión de `LEGAL.md`, plan de backups y procedimiento de recuperación.

Generación de secretos (ejecutar localmente y guardarlos en el gestor aprobado):

```sh
uv run python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Si Caddy está detrás de otro proxy, su `remote_ip` verá a ese proxy. No autorizar una red
de proxy compartida para abrir el panel a todos sus visitantes. El proveedor debe adaptar
la verificación de IP confiable y aplicar su control de acceso antes de publicar.

Las variables de entorno son la interfaz de configuración. Para alojamiento sin Compose,
crear la imagen con `Dockerfile`, proporcionar PostgreSQL y SMTP y montar `/app/media`
de forma persistente y privada. Configurar un proxy HTTPS confiable y proteger `/admin/`.
No servir media directamente desde un bucket/CDN: se perdería la comprobación de aprobación.

## Desplegar

Desde un checkout revisado de `main`, con su entorno de producción completo:

```sh
bash scripts/deploy.sh
docker compose --env-file .env.production exec web python manage.py createsuperuser
```

El script construye, inicia la BD, detiene las escrituras de la web, hace una copia local,
ejecuta migraciones e inicialización idempotente, comprueba configuración y reinicia.
No descarga automáticamente cambios de Git, borra volúmenes ni crea usuarios.
En una primera instalación la copia contiene una BD vacía; no sustituye un backup operativo.
Si falla después de detener la web, conservar ese estado y seguir recuperación; no continuar
con migraciones desconocidas. Planificar una ventana breve de mantenimiento.

El bootstrap inicial configura el sitio a partir de `SITE_URL`. En posteriores ejecuciones
conserva ajustes existentes: al cambiar dominio hay que actualizar **Configuración → Sitios**
en Wagtail además de las variables. El arranque del servidor no ejecuta migraciones.

Completar identidad y textos en el panel y ejecutar antes del lanzamiento:

```sh
docker compose --env-file .env.production exec web python manage.py check_launch
```

Este comando detecta campos o textos pendientes. No evalúa la calidad de los textos,
el frontend, las autorizaciones de fotos, el acceso MFA ni los contratos del alojamiento.
No abrir al público hasta completar `LANZAMIENTO.md`.

## Tareas periódicas

Programarlas en el scheduler del alojamiento. En Compose, los comandos son:

```sh
# Cada minuto si se utiliza publicación/retirada programada de páginas:
docker compose --env-file .env.production run --rm --no-deps web python manage.py publish_scheduled
# Cada día:
docker compose --env-file .env.production run --rm --no-deps web python manage.py prune_operational_data --days 30
```

No hay cron instalado dentro de los contenedores. Pausar tareas que escriban durante
una copia coherente. El historial editorial y los archivos no se eliminan con la limpieza
operativa; definir sus políticas y procedimientos con el responsable del club.

## Copias

`scripts/backup.sh` genera un dump PostgreSQL en formato custom, archivos media y el SHA
del checkout. Ejecutarlo con la web y tareas de escritura detenidas; copiar la BD y archivos
por separado mientras se edita puede producir una copia inconsistente.

```sh
docker compose --env-file .env.production stop web
bash scripts/backup.sh
docker compose --env-file .env.production up -d --wait web
```

El script escribe con permisos restringidos y no marca una copia como completa hasta
terminar ambas partes. Un directorio con `.partial` corresponde a una copia fallida.
No cifra ni sube los archivos: el proveedor debe cifrar, replicar fuera del servidor,
configurar retención y alertar si falla. Copiar también la configuración y secretos
al gestor privado de recuperación, nunca al repositorio.

Propuesta inicial: copia diaria, retención 30 días y ensayo de restauración trimestral.
Objetivos a acordar: pérdida máxima de datos de 24 horas y recuperación en 4 horas.
Son objetivos de contratación, no resultados garantizados por este código. Para periodos
más exigentes, usar backup continuo/PITR del proveedor. Verificar integridad y espacio.

## Restaurar

Ensayar en un entorno aislado con correo desactivado y acceso público bloqueado.
Confirmar que la copia contiene `database.dump`, `media.tar.gz` y `commit.txt`.
Usar el mismo esquema/código que corresponda a la copia y ejecutar las migraciones necesarias
solo después de recuperar ese punto. Los comandos siguientes reemplazan datos de su destino:

```sh
docker compose --env-file .env.production stop web
docker compose --env-file .env.production exec -T db sh -c \
  'pg_restore --clean --if-exists --no-owner --no-acl --exit-on-error -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < backups/COPIA/database.dump
```

Restaurar los medios en un volumen nuevo o vacío del entorno aislado. No mezclar archivos
de una restauración antigua con el volumen actual. Para una copia propia y verificada:

```sh
docker compose --env-file .env.production run --rm --no-deps -T web python -c \
  'import sys,tarfile; tarfile.open(fileobj=sys.stdin.buffer,mode="r|gz").extractall("/app/media",filter="data")' \
  < backups/COPIA/media.tar.gz
docker compose --env-file .env.production up -d --wait web
```

Comprobar panel, noticias, API, imágenes y permisos. Reaplicar bajas y retiradas posteriores
a la copia, que de otro modo se recuperarían. Validar con el responsable antes de conmutar
el dominio o correo. Nunca usar una restauración sobre producción como ensayo.

## Actualizaciones y alertas

Renovate necesita activación por el propietario. La configuración abre propuestas de
dependencias y digests, sin fusionarlas automáticamente. Mientras no se active, el proveedor
debe revisar avisos y actualizar `uv.lock` con `uv lock --upgrade`, manteniendo las series
compatibles de `pyproject.toml`. Revisar las notas de versión y ejecutar CI antes de desplegar.
Aplicar actualizaciones de seguridad con prioridad según el riesgo; revisar el resto mensualmente.

Planificar la siguiente versión compatible antes del fin de soporte: Wagtail 7.4 LTS,
2 de noviembre de 2027; Django 5.2 LTS, abril de 2028; PostgreSQL 18, noviembre de 2030.
Estas fechas deben revisarse durante mantenimiento. Actualizar versiones no implica
rehacer el frontend ni reemplazar los datos.
[Calendario Wagtail](https://github.com/wagtail/wagtail/wiki/Release-schedule),
[soporte Django](https://www.djangoproject.com/download/),
[soporte PostgreSQL](https://www.postgresql.org/support/versioning/).

Monitorizar `/health/live/` (proceso) y `/health/ready/` (conexión a BD), certificado,
errores, disco y resultado de backups. Readiness no valida toda la funcionalidad ni que
las migraciones estén al día. Los logs no incluyen access logs de Gunicorn; el proveedor
debe documentar los suyos. Compose limita el tamaño del log, no su edad.

Los avisos `security.W005` y `security.W021` están exceptuados en producción porque
HSTS se aplica a este dominio, sin asumir HTTPS en todos sus subdominios ni solicitar
precarga. `axes.W006` se exceptúa por la limitación deliberada por cuenta sin conservar IP;
las pruebas comprueban bloqueo tras rotación de IP y agente. El acceso protegido del panel
y la protección volumétrica corresponden al proveedor.
