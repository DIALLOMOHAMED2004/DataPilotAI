"""Chargement isolé des settings, sans secret réel ni connexion SQL."""

import os
import subprocess
import sys
from unittest.mock import Mock

import pytest
from django.core.checks import WARNING, run_checks
from django.core.exceptions import ImproperlyConfigured

from config.settings.base import database_from_env
from conftest import django_db_setup

LOCAL_ENV = {
    "DJANGO_SECRET_KEY": (
        "unit-tests-public-configuration-key-0123456789-abcdefghijklmno"
    ),
    "DATAPILOT_DB_HOST": "127.0.0.1",
    "DATAPILOT_DB_PORT": "5432",
    "DATAPILOT_DB_NAME": "datapilot_dev",
    "DATAPILOT_DB_USER": "datapilot_runtime",
    "DATAPILOT_DB_PASSWORD": "unit-tests-not-a-real-password",
}
TEST_ENV = {
    "DATAPILOT_TEST_MODE": "postgres",
    "DATAPILOT_TEST_DB_HOST": "127.0.0.1",
    "DATAPILOT_TEST_DB_PORT": "55433",
    "DATAPILOT_TEST_DB_NAME": "test_datapilot_accounts",
    "DATAPILOT_TEST_DB_USER": "datapilot_test_runtime",
    "DATAPILOT_TEST_DB_PASSWORD": "unit-tests-not-a-real-password",
}


def load_settings(module, values, assertion=""):
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("DJANGO_", "DATAPILOT_"))
    }
    env.update(values)
    code = (
        "from unittest.mock import patch\n"
        "with patch('django.db.backends.base.base."
        "BaseDatabaseWrapper.ensure_connection', "
        "side_effect=AssertionError('Connexion SQL interdite')) as connect:\n"
        f"    import importlib; m=importlib.import_module('config.settings.{module}')\n"
        f"    {assertion or 'pass'}\n"
        "    connect.assert_not_called()\n"
    )
    return subprocess.run(
        [sys.executable, "-B", "-c", code], env=env, capture_output=True, text=True
    )


def test_local_settings_load_without_opening_a_database():
    result = load_settings("local", LOCAL_ENV, "assert m.DEBUG is True")
    assert result.returncode == 0, result.stderr


def test_production_requires_explicit_hosts_and_https():
    values = {**LOCAL_ENV, "DJANGO_ALLOWED_HOSTS": "datapilot.invalid"}
    result = load_settings(
        "production",
        values,
        "assert not m.DEBUG and m.SESSION_COOKIE_SECURE and m.CSRF_COOKIE_SECURE; "
        "assert m.SECURE_SSL_REDIRECT; "
        "assert not hasattr(m, 'SECURE_PROXY_SSL_HEADER')",
    )
    assert result.returncode == 0, result.stderr
    for hosts in ("", "*"):
        result = load_settings("production", {**values, "DJANGO_ALLOWED_HOSTS": hosts})
        assert result.returncode != 0 and "ImproperlyConfigured" in result.stderr


@pytest.mark.parametrize("name", list(LOCAL_ENV))
def test_local_settings_refuse_missing_required_values(name):
    values = LOCAL_ENV.copy()
    values.pop(name)
    result = load_settings("local", values)
    assert result.returncode != 0 and name in result.stderr


@pytest.mark.parametrize("key", ["short", "example-only-replace-me", "a" * 60])
def test_settings_reject_weak_or_example_secret_keys(key):
    result = load_settings("local", {**LOCAL_ENV, "DJANGO_SECRET_KEY": key})
    assert result.returncode != 0 and "DJANGO_SECRET_KEY" in result.stderr


def test_unit_settings_are_independent_of_development_secrets():
    result = load_settings(
        "test",
        {},
        "assert m.DATABASES['default']['ENGINE'] == 'django.db.backends.dummy'",
    )
    assert result.returncode == 0, result.stderr
    result = load_settings("test", {**LOCAL_ENV, "DATAPILOT_TEST_MODE": "postgres"})
    assert result.returncode != 0 and "DATAPILOT_TEST_DB_HOST" in result.stderr


@pytest.mark.parametrize(
    "key,value",
    [
        ("HOST", "/var/run/postgresql"),
        ("HOST", "127.0.0.1,other-host"),
        ("PORT", "not-a-port"),
        ("PORT", "0"),
        ("NAME", "postgres"),
        ("USER", "postgres"),
    ],
)
def test_database_settings_reject_unsafe_or_implicit_targets(key, value, monkeypatch):
    for name, entry in LOCAL_ENV.items():
        monkeypatch.setenv(name, entry)
    monkeypatch.setenv("DATAPILOT_DB_" + key, value)
    with pytest.raises(ImproperlyConfigured):
        database_from_env("DATAPILOT_DB_")


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "::1"])
@pytest.mark.parametrize("port", ["5432", "5433"])
def test_postgres_tests_refuse_existing_native_cluster_ports(host, port):
    values = {
        **TEST_ENV,
        "DATAPILOT_TEST_DB_HOST": host,
        "DATAPILOT_TEST_DB_PORT": port,
    }
    result = load_settings("test", values)
    assert result.returncode != 0 and "instance native distincte" in result.stderr


@pytest.mark.parametrize("role", ["datapilot_test_migrator", "datapilot_test_runtime"])
def test_postgres_settings_accept_explicit_test_target_and_role(role):
    values = {**TEST_ENV, "DATAPILOT_TEST_DB_USER": role}
    result = load_settings(
        "test",
        values,
        "assert m.DATABASES['default']['NAME'] == 'test_datapilot_accounts'; "
        "assert m.DATABASES['default']['TEST']['NAME'] == 'test_datapilot_accounts'; "
        f"assert m.DATABASES['default']['USER'] == '{role}'",
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    "name",
    [
        key
        for key in TEST_ENV
        if key.endswith(("_HOST", "_PORT", "_NAME", "_USER", "_PASSWORD"))
    ],
)
def test_postgres_settings_refuse_incomplete_configuration(name):
    values = TEST_ENV.copy()
    values.pop(name)
    result = load_settings("test", values)
    assert result.returncode != 0 and name in result.stderr


@pytest.mark.parametrize(
    "key,value",
    [
        ("DATAPILOT_TEST_MODE", "migration"),
        ("DATAPILOT_TEST_DB_HOST", "127.0.0.1,localhost"),
        ("DATAPILOT_TEST_DB_NAME", "datapilot_dev"),
        ("DATAPILOT_TEST_DB_USER", "datapilot_migrator"),
        ("DATAPILOT_TEST_DB_USER", "datapilot_test_owner"),
        ("DATAPILOT_TEST_DB_USER", "datapilot_test_runtime,datapilot_test_migrator"),
    ],
)
def test_postgres_settings_refuse_ambiguous_or_wrong_configuration(key, value):
    result = load_settings("test", {**TEST_ENV, key: value})
    assert result.returncode != 0 and "ImproperlyConfigured" in result.stderr
    assert key in result.stderr


def test_postgres_fixture_refuses_migrator_before_database_access(
    settings, monkeypatch
):
    settings.TEST_MODE = "postgres"
    monkeypatch.setitem(
        settings.DATABASES["default"], "USER", "datapilot_test_migrator"
    )
    monkeypatch.setenv("DATAPILOT_TEST_DATABASE_READY", "yes")
    blocker = Mock()
    # Appel du générateur décoré sans engager la fixture de session PostgreSQL.
    setup = django_db_setup.__wrapped__(blocker)
    with pytest.raises(
        pytest.fail.Exception, match="exclusivement datapilot_test_runtime"
    ):
        next(setup)
    blocker.unblock.assert_not_called()


def test_django_checks_recognize_email_unique_constraint():
    issues = run_checks()
    assert not [issue for issue in issues if issue.level >= WARNING]
