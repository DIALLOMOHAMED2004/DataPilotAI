"""Tests PostgreSQL préparés, à exécuter seulement après migrations autorisées."""

import pytest
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from apps.identity.accounts.backends import AccountBackend
from apps.identity.accounts.models import Account

pytestmark = pytest.mark.django_db
PASSWORD = "W7!river-orbit-copper-91"


def test_persistence_uniqueness_and_database_canonicalization():
    account = Account.objects.create_user(" MEMBER@EXAMPLE.ORG ", PASSWORD)
    account.refresh_from_db()
    assert account.created_at is not None
    assert account.email == "member@example.org"
    with pytest.raises(IntegrityError), transaction.atomic():
        Account.objects.create_user("member@example.org", PASSWORD)
    with pytest.raises(IntegrityError), transaction.atomic():
        Account.objects.filter(pk=account.pk).update(email="UPPER@EXAMPLE.ORG")


def test_authentication_and_revocation_with_persisted_accounts():
    account = Account.objects.create_user("member@example.org", PASSWORD)
    backend = AccountBackend()
    assert list(backend.with_perm("accounts.change_account")) == []
    assert backend.authenticate(None, email=account.email, password=PASSWORD) is None
    # Simulation de la future preuve de vérification, exclusivement en base de test.
    Account.objects.filter(pk=account.pk).update(verified_at=timezone.now())
    assert (
        backend.authenticate(None, email=" MEMBER@EXAMPLE.ORG ", password=PASSWORD).pk
        == account.pk
    )
    Account.objects.filter(pk=account.pk).update(is_active=False)
    assert backend.get_user(account.pk) is None


def test_physical_schema_matches_reference():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT column_name, data_type, is_nullable, column_default "
            "FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = 'account'"
        )
        columns = {
            name: (kind, nullable, default) for name, kind, nullable, default in cursor
        }
        assert len(columns) == 11
        assert columns["id"][0] == "uuid"
        assert "gen_random_uuid" in columns["id"][2].lower()
        assert columns["created_at"][0] == "timestamp with time zone"
        assert columns["created_at"][2].lower() in {"current_timestamp", "now()"}
        for name in ("email", "password", "locale", "timezone"):
            assert columns[name] == ("text", "NO", None)
        for name in ("is_active", "is_staff", "is_superuser"):
            assert columns[name] == ("boolean", "NO", None)
        for name in ("last_login", "verified_at"):
            assert columns[name] == ("timestamp with time zone", "YES", None)
        assert {n for n, v in columns.items() if v[1] == "YES"} == {
            "last_login",
            "verified_at",
        }
        assert {n for n, v in columns.items() if v[2] is not None} == {
            "id",
            "created_at",
        }
        cursor.execute(
            "SELECT count(*) FROM pg_indexes "
            "WHERE schemaname = 'public' AND tablename = 'account'"
        )
        assert cursor.fetchone()[0] == 2
        assert set(connection.introspection.table_names(cursor)) == {
            "account",
            "django_migrations",
            "django_content_type",
            "auth_permission",
            "auth_group",
            "auth_group_permissions",
            "django_session",
        }


def test_database_unicode_lower_matches_supported_application_addresses():
    for email in ("MEMBER@EXAMPLE.ORG", "member@ÉXAMPLE.org"):
        account = Account.objects.create_user(email, PASSWORD)
        with connection.cursor() as cursor:
            cursor.execute("SELECT lower(trim(%s))", [email])
            assert account.email == cursor.fetchone()[0]
