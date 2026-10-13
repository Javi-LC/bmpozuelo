#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
compose=(docker compose --env-file .env.production)
"${compose[@]}" config --quiet
"${compose[@]}" build web
"${compose[@]}" up -d --wait db
# Evita publicar migraciones sobre una aplicación que aún escribe con el esquema anterior.
"${compose[@]}" stop web
bash scripts/backup.sh
"${compose[@]}" run --rm --no-deps web python manage.py migrate --noinput
"${compose[@]}" run --rm --no-deps web python manage.py bootstrap_club
"${compose[@]}" run --rm --no-deps web python manage.py check --deploy --fail-level WARNING
"${compose[@]}" up -d --wait web proxy
printf '%s\n' "Despliegue completado. Comprueba los contenidos legales antes de abrir el sitio al público."
