"""Tests sans base par défaut ; PostgreSQL exige un choix explicite séparé."""

import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = "datapilot-unit-tests-only-public-key-never-use-outside-tests-0123456789"
ALLOWED_HOSTS = ["testserver", "localhost"]
TEST_MODE = os.environ.get("DATAPILOT_TEST_MODE", "unit")
if TEST_MODE == "unit":
    # Le backend fictif Django refuse les requêtes ; aucun remplacement par SQLite.
    DATABASES = {"default": {"ENGINE": "django.db.backends.dummy"}}
elif TEST_MODE == "postgres":
    DATABASES = {
        "default": database_from_env("DATAPILOT_TEST_DB_", test=True)  # noqa: F405
    }
    if DATABASES["default"]["USER"] not in {
        "datapilot_test_migrator",
        "datapilot_test_runtime",
    }:
        raise ImproperlyConfigured(
            "DATAPILOT_TEST_DB_USER doit être datapilot_test_migrator "
            "pour les migrations ou datapilot_test_runtime pour les tests."
        )
    DATABASES["default"]["TEST"] = {"NAME": DATABASES["default"]["NAME"]}
else:
    raise ImproperlyConfigured("DATAPILOT_TEST_MODE doit être unit ou postgres.")
