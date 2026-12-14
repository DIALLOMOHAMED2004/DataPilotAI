"""Production HTTPS, sans hypothèse sur un proxy de confiance."""

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = secret_key_from_env()  # noqa: F405
DATABASES = {"default": database_from_env("DATAPILOT_DB_")}  # noqa: F405
ALLOWED_HOSTS = [
    host.strip()
    for host in required_env("DJANGO_ALLOWED_HOSTS").split(",")  # noqa: F405
]
if any(not host or "*" in host for host in ALLOWED_HOSTS):
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS doit fournir des hôtes précis.")  # noqa: F405
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
