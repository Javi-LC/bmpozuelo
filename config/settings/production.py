from urllib.parse import urlparse

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

SECRET_KEY = env("SECRET_KEY")  # noqa: F405
if len(SECRET_KEY) < 50 or SECRET_KEY.startswith("local-development"):
    raise ImproperlyConfigured("SECRET_KEY debe ser aleatoria y tener al menos 50 caracteres.")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")  # noqa: F405
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured("Configura ALLOWED_HOSTS con los dominios reales, sin comodines.")
SITE_URL = env("SITE_URL").rstrip("/")  # noqa: F405
if urlparse(SITE_URL).scheme != "https" or not urlparse(SITE_URL).hostname:
    raise ImproperlyConfigured("SITE_URL debe ser una URL HTTPS.")
DATABASES = {"default": env.db("DATABASE_URL")}  # noqa: F405
if DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
    raise ImproperlyConfigured("Producción requiere PostgreSQL.")
DATABASES["default"].update(CONN_MAX_AGE=60, CONN_HEALTH_CHECKS=True)
CSRF_TRUSTED_ORIGINS = [SITE_URL]
SECURE_SSL_REDIRECT = True
# Solo detrás del proxy descrito en docs/OPERACIONES.md, sin acceso directo al contenedor.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
# El club no ha confirmado HTTPS en todos sus subdominios ni solicitado precarga irreversible.
# Se aplica HSTS al dominio de esta web; estas dos opciones requieren decisión del propietario.
SILENCED_SYSTEM_CHECKS = ["axes.W006", "security.W005", "security.W021"]
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env("EMAIL_HOST")  # noqa: F405
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")  # noqa: F405
SERVER_EMAIL = DEFAULT_FROM_EMAIL
