# Versiones fijadas por digest. Renovate abre PRs para su actualización.
FROM ghcr.io/astral-sh/uv:0.13.0@sha256:cdc6093146eb3ff6a40107b38f008b789e050e77ad87865e381d9917da55a168 AS uv
FROM python:3.14-slim@sha256:a2b82f3c48559aa0a8446d9af49826b6e2b2016f4cd2afabfe6013ec53729170

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN python manage.py collectstatic --noinput --settings=config.settings.build \
    && groupadd --gid 10001 club \
    && useradd --uid 10001 --gid club --no-create-home club \
    && mkdir -p /app/media \
    && chown club:club /app/media
USER 10001:10001
EXPOSE 8000
# Migraciones explícitas en scripts/deploy.sh; nunca por cada worker o reinicio.
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "2", "--timeout", "60", "--error-logfile", "-"]
