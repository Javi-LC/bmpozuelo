Python 3.14, Django 5.2 LTS y Wagtail 7.4 LTS. Panel editorial en español,
PostgreSQL en producción y SQLite para desarrollo. Versiones reproducibles en `uv.lock`.

## Arranque local

Instala [uv](https://docs.astral.sh/uv/getting-started/installation/) y ejecuta desde esta carpeta:

```sh
uv sync --frozen
cp .env.example .env
uv run python manage.py migrate
uv run python manage.py bootstrap_club
uv run python manage.py import_club_assets --publish
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Web: http://localhost:8000/. Panel: http://localhost:8000/admin/.
No se crean cuentas ni contraseñas automáticas.
`runserver` es solo para desarrollo. En PowerShell, usa `Copy-Item .env.example .env`.

## Comprobaciones

```sh
uv run ruff check .
uv run ruff format --check .
uv run python manage.py check
uv run python manage.py test --settings=config.settings.test
```

## Documentación

- [Instrucciones para equipos y agentes](AGENTS.md)
- [Arquitectura](docs/ARQUITECTURA.md)
- [Contrato e integración del frontend](docs/FRONTEND.md)
- [Guía del personal del club](docs/CLUB.md)
- [Marco legal y privacidad en España](docs/LEGAL.md)
- [Despliegue, copias y mantenimiento](docs/OPERACIONES.md)
- [Condiciones de lanzamiento](docs/LANZAMIENTO.md)
- [Seguridad y límites](SECURITY.md)

API pública: `/api/v2/pages/` y `/api/v2/club/`. Las páginas legales nacen en borrador;
el club debe completar y revisar sus datos y textos. El frontend facilitado está integrado
con el CMS y los recursos curados. Ver [recursos e importación](docs/RECURSOS.md).
