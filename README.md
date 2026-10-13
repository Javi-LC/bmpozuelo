# BM Pozuelo — base tecnológica

Repositorio de la web de un club de balonmano en España. La implementación pública
no tiene diseño: las plantillas mínimas son puntos de integración para el equipo de frontend.

Python 3.14, Django 5.2 LTS y Wagtail 7.4 LTS. Panel editorial en español,
PostgreSQL en producción y SQLite para desarrollo. Versiones reproducibles en `uv.lock`.

## Arranque local

Instala [uv](https://docs.astral.sh/uv/getting-started/installation/) y ejecuta desde esta carpeta:

```sh
uv sync --frozen
cp .env.example .env
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Panel: http://localhost:8000/admin/. No se crean cuentas ni contraseñas automáticas.
`runserver` es solo para desarrollo. En PowerShell, usa `Copy-Item .env.example .env`.

## Comprobaciones

```sh
uv run ruff check .
uv run ruff format --check .
uv run python manage.py check
uv run python manage.py test --settings=config.settings.test
```

La gestión diaria de contenidos debe hacerse desde el panel. La infraestructura
y las actualizaciones de seguridad requieren un responsable de mantenimiento.
