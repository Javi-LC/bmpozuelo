Python 3.14, Django 5.2 LTS y Wagtail 7.4 LTS. Panel editorial en español,
PostgreSQL en producción y SQLite para desarrollo. Versiones reproducibles en `uv.lock`.

## Arranque local

### Windows

Con el repositorio descargado, haz doble clic en `iniciar-windows.cmd`. En el primer
arranque necesitas Internet. El lanzador usa `uv` y lo instala con WinGet si hace falta.
Prepara Python 3.14, instala las dependencias, aplica las migraciones y carga los
contenidos iniciales. Cuando te lo pida, elige tu usuario y contraseña para el panel.

El lanzador abre la web en `http://localhost:8000/` y el panel en
`http://localhost:8000/admin/`. Mantén abierta la consola mientras los uses. En los
siguientes arranques conserva los contenidos y la cuenta de tu base de datos local.
Si el puerto 8000 está ocupado, puedes ejecutar `.\iniciar-windows.cmd --port 8001`
desde PowerShell.

### Arranque manual

La primera instalación requiere acceso a Internet y [uv](https://docs.astral.sh/uv/getting-started/installation/).
Quien tenga acceso al repositorio puede clonar y arrancar la web en su equipo:

```sh
git clone https://github.com/Javi-LC/bmpozuelo.git
cd bmpozuelo
uv sync --frozen
cp .env.example .env
uv run python manage.py migrate
uv run python manage.py bootstrap_club
uv run python manage.py import_club_assets --publish
uv run python manage.py runserver
```

Web: http://localhost:8000/. Panel: http://localhost:8000/admin/.
En PowerShell, sustituye `cp .env.example .env` por `Copy-Item .env.example .env`.
El arranque usa SQLite y los recursos incluidos en `resources/club/` y `static/club/`.
La carpeta de originales `assets/` solo se necesita para regenerar los recursos curados.

Para entrar al panel, crea una cuenta local con `uv run python manage.py createsuperuser`.
En las siguientes sesiones basta con ejecutar `uv run python manage.py runserver` desde el clon.
`runserver` es solo para desarrollo.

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
