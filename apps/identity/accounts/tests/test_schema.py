"""Conformité statique et SQL prévisionnel, sans connexion PostgreSQL."""

from unittest.mock import Mock

from django.apps import apps
from django.contrib.postgres.functions import RandomUUID, TransactionNow
from django.db import models
from django.db.backends.postgresql.base import DatabaseWrapper
from django.db.migrations.loader import MigrationLoader

from apps.identity.accounts.models import Account


def test_account_has_only_reference_columns_and_defaults():
    fields = {field.name: field for field in Account._meta.local_fields}
    assert set(fields) == {
        "id",
        "created_at",
        "email",
        "password",
        "is_active",
        "is_staff",
        "is_superuser",
        "last_login",
        "verified_at",
        "locale",
        "timezone",
    }
    assert Account._meta.db_table == "account"
    assert not Account._meta.many_to_many
    assert {name for name, field in fields.items() if field.null} == {
        "last_login",
        "verified_at",
    }
    assert {name for name, field in fields.items() if field.has_db_default()} == {
        "id",
        "created_at",
    }
    assert isinstance(fields["id"].db_default, RandomUUID)
    assert isinstance(fields["created_at"].db_default, TransactionNow)
    for name in ("email", "password", "locale", "timezone"):
        assert isinstance(fields[name], models.TextField)
    assert not fields["email"].unique and not Account._meta.indexes


def test_only_expected_tables_are_registered():
    tables = {m._meta.db_table for m in apps.get_models(include_auto_created=True)}
    assert tables == {
        "account",
        "auth_permission",
        "auth_group",
        "auth_group_permissions",
        "django_content_type",
        "django_session",
    }
    # django_migrations est gérée par le recorder, hors registre applicatif.


def test_initial_migration_matches_model_state():
    loader = MigrationLoader(None)
    migration = loader.disk_migrations[("accounts", "0001_initial")]
    assert migration.initial and len(migration.operations) == 1
    state = loader.project_state()
    account = state.apps.get_model("accounts", "Account")
    assert account._meta.db_table == "account"
    assert len(account._meta.local_fields) == 11


def test_postgresql_ddl_is_generated_without_connecting():
    connection = DatabaseWrapper({"ENGINE": "django.db.backends.postgresql"})
    connection.ensure_connection = Mock(
        side_effect=AssertionError("Connexion interdite")
    )
    with connection.schema_editor(collect_sql=True, atomic=False) as editor:
        editor.create_model(Account)
    sql = "\n".join(editor.collected_sql)
    assert 'CREATE TABLE "account"' in sql
    assert '"id" uuid DEFAULT (GEN_RANDOM_UUID())' in sql
    assert '"created_at" timestamp with time zone DEFAULT (CURRENT_TIMESTAMP)' in sql
    assert 'CONSTRAINT "account_email_key" UNIQUE ("email")' in sql
    assert 'CONSTRAINT "account_email_check" CHECK' in sql
    assert "LOWER(TRIM(" in sql
    assert "CREATE INDEX" not in sql
    connection.ensure_connection.assert_not_called()
