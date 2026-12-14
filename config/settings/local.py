"""Développement natif ; aucune connexion n'est ouverte au chargement."""

from .base import *  # noqa: F403

DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
SECRET_KEY = secret_key_from_env()  # noqa: F405
DATABASES = {"default": database_from_env("DATAPILOT_DB_")}  # noqa: F405
