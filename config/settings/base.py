"""Socle commun ; chaque environnement choisit explicitement sa connexion."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent

DEBUG = False
ALLOWED_HOSTS = []
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

INSTALLED_APPS = [
    "apps.identity.accounts.apps.AccountsConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
]
AUTH_USER_MODEL = "accounts.Account"
AUTHENTICATION_BACKENDS = ["apps.identity.accounts.backends.AccountBackend"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
]
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
        ),
        "OPTIONS": {"user_attributes": ["email"]},
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication"
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


def required_env(name):
    """Refuse une valeur absente, vide ou provenant des exemples publics."""
    value = os.environ.get(name, "")
    if not value.strip() or any(
        token in value.lower() for token in ("example", "replace-me", "change-me")
    ):
        raise ImproperlyConfigured(f"{name} doit être défini explicitement.")
    return value


def secret_key_from_env():
    key = required_env("DJANGO_SECRET_KEY")
    if len(key) < 50 or len(set(key)) < 5 or key.startswith("django-insecure-"):
        raise ImproperlyConfigured("DJANGO_SECRET_KEY doit être une clé forte dédiée.")
    return key


def database_from_env(prefix, *, test=False):
    """Exige une cible DataPilot TCP explicite, sans socket ni base implicite."""
    values = {
        key: required_env(f"{prefix}{key}")
        for key in ("HOST", "PORT", "NAME", "USER", "PASSWORD")
    }
    host = values["HOST"]
    if host != host.strip() or any(c in host for c in ("/", ",", " ", "\t", "\n")):
        raise ImproperlyConfigured(f"{prefix}HOST doit désigner un seul hôte TCP.")
    try:
        port = int(values["PORT"])
    except ValueError as exc:
        raise ImproperlyConfigured(f"{prefix}PORT doit être un entier.") from exc
    if not 1 <= port <= 65535:
        raise ImproperlyConfigured(f"{prefix}PORT est hors plage.")
    name_prefix = "test_datapilot_" if test else "datapilot_"
    role_prefix = "datapilot_test_" if test else "datapilot_"
    if not values["NAME"].startswith(name_prefix):
        raise ImproperlyConfigured(f"{prefix}NAME doit commencer par {name_prefix}.")
    if not values["USER"].startswith(role_prefix):
        raise ImproperlyConfigured(f"{prefix}USER doit commencer par {role_prefix}.")
    if test and host in {"localhost", "127.0.0.1", "::1"} and port in {5432, 5433}:
        raise ImproperlyConfigured("Les tests exigent une instance native distincte.")
    return {"ENGINE": "django.db.backends.postgresql", **values}
