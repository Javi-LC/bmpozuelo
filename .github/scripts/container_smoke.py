"""Ensayo exclusivo del runner CI, con BD y variables ficticias; nunca usar en producción."""

import os
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[2]
env_file = root / ".env.production"
if env_file.exists():
    raise SystemExit("El ensayo no puede ejecutarse sobre un entorno configurado.")
if not os.environ.get("CI"):
    raise SystemExit("Este ensayo requiere un runner CI aislado.")
env_file.write_text(
    "\n".join(
        [
            "DJANGO_SETTINGS_MODULE=config.settings.production",
            "SECRET_KEY=ci-only-value-" + "x" * 64,
            "POSTGRES_DB=bmpozuelo",
            "POSTGRES_USER=bmpozuelo",
            "POSTGRES_PASSWORD=ci-only-password",
            "DATABASE_URL=postgres://bmpozuelo:ci-only-password@db:5432/bmpozuelo",
            "DOMAIN=club.example.test",
            "SITE_URL=https://club.example.test",
            "ALLOWED_HOSTS=club.example.test",
            "ACME_EMAIL=ops@example.test",
            "ADMIN_CIDRS=127.0.0.1/32 ::1/128",
            "EMAIL_HOST=smtp.example.test",
            "DEFAULT_FROM_EMAIL=no-reply@example.test",
            "EMAIL_PORT=587",
            "EMAIL_USE_TLS=True",
        ]
    )
    + "\n"
)
compose = ["docker", "compose", "--env-file", str(env_file)]


def run(*args, **kwargs):
    subprocess.run([*compose, *args], cwd=root, check=True, **kwargs)


run("config", "--quiet")
run("build", "web")
run("up", "-d", "--wait", "db")
for command in (
    ["migrate", "--noinput"],
    ["bootstrap_club"],
    ["check", "--deploy", "--fail-level", "WARNING"],
):
    run("run", "--rm", "--no-deps", "web", "python", "manage.py", *command)
run("up", "-d", "--wait", "web")
probe = """
import urllib.request
paths = ('/health/ready/', '/api/v2/pages/', '/api/v2/club/',
    '/static/wagtailadmin/css/core.css')
for path in paths:
    req=urllib.request.Request('http://127.0.0.1:8000'+path,
        headers={'Host':'club.example.test','X-Forwarded-Proto':'https'})
    with urllib.request.urlopen(req,timeout=10) as response:
        assert response.status == 200, path
print('Aplicación, API, BD y estáticos correctos dentro de la imagen de producción.')
"""
run("exec", "-T", "web", "python", "-c", probe)
run("stop", "web")
subprocess.run(["bash", "scripts/backup.sh"], cwd=root, check=True)
backup = next((root / "backups").glob("*/database.dump"))
with backup.open("rb") as source:
    run(
        "exec",
        "-T",
        "db",
        "sh",
        "-c",
        "pg_restore --clean --if-exists --no-owner --no-acl --exit-on-error "
        '-U "$POSTGRES_USER" -d "$POSTGRES_DB"',
        stdin=source,
    )
run("up", "-d", "--wait", "web")
run("exec", "-T", "web", "python", "-c", probe)
print("Backup y restauración de BD comprobados en contenedores temporales de CI.")
