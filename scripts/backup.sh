#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
backup_root="${BACKUP_DIR:-./backups}"
mkdir -p "$backup_root"
backup_path="$(mktemp -d "$backup_root/$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")"
compose=(docker compose --env-file .env.production)
# Debe ejecutarse con las escrituras detenidas para una copia coherente de BD y archivos.
"${compose[@]}" exec -T db sh -c 'pg_dump --format=custom --no-owner --no-acl -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$backup_path/database.dump.partial"
"${compose[@]}" run --rm --no-deps -T web tar -czf - -C /app/media . > "$backup_path/media.tar.gz.partial"
mv "$backup_path/database.dump.partial" "$backup_path/database.dump"
mv "$backup_path/media.tar.gz.partial" "$backup_path/media.tar.gz"
git rev-parse HEAD > "$backup_path/commit.txt"
printf '%s\n' "Copia local creada en $backup_path. Debe cifrarse y replicarse fuera del servidor."
