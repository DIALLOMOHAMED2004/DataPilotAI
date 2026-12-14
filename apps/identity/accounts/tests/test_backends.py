"""Contrats natifs d'authentification testés sans persistance PostgreSQL."""

import asyncio
from unittest.mock import AsyncMock, Mock

import pytest
from django.db.models.query import EmptyQuerySet
from django.utils import timezone

from apps.identity.accounts.backends import AccountBackend
from apps.identity.accounts.models import Account

PASSWORD = "W7!river-orbit-copper-91"


@pytest.mark.parametrize(
    "active,verified", [(True, True), (True, False), (False, True)]
)
def test_authentication_and_session_restoration_sync_and_async(
    active, verified, monkeypatch
):
    account = Account(
        email="member@example.org",
        is_active=active,
        verified_at=timezone.now() if verified else None,
    )
    account.set_password(PASSWORD)
    get = Mock(return_value=account)
    aget = AsyncMock(return_value=account)
    monkeypatch.setattr(Account.objects, "get", get)
    monkeypatch.setattr(Account.objects, "aget", aget)
    backend = AccountBackend()
    expected = account if active and verified else None
    assert (
        backend.authenticate(None, email=" MEMBER@EXAMPLE.ORG ", password=PASSWORD)
        is expected
    )
    get.assert_called_with(email="member@example.org")
    assert (
        asyncio.run(
            backend.aauthenticate(None, email=" MEMBER@EXAMPLE.ORG ", password=PASSWORD)
        )
        is expected
    )
    aget.assert_awaited_with(email="member@example.org")
    assert backend.get_user(account.pk) is expected
    assert asyncio.run(backend.aget_user(account.pk)) is expected
    assert backend.authenticate(None, email=account.email, password="wrong") is None
    assert (
        asyncio.run(backend.aauthenticate(None, email=account.email, password="wrong"))
        is None
    )


def test_unknown_and_invalid_credentials_fail_without_exposing_validation(monkeypatch):
    monkeypatch.setattr(Account.objects, "get", Mock(side_effect=Account.DoesNotExist))
    monkeypatch.setattr(
        Account.objects, "aget", AsyncMock(side_effect=Account.DoesNotExist)
    )
    backend = AccountBackend()
    for email in ("unknown@example.org", "invalid", ""):
        assert backend.authenticate(None, email=email, password=PASSWORD) is None
        assert (
            asyncio.run(backend.aauthenticate(None, email=email, password=PASSWORD))
            is None
        )
    assert backend.get_user("missing") is None
    assert asyncio.run(backend.aget_user("missing")) is None


@pytest.mark.parametrize(
    "superuser,active", [(False, True), (True, True), (True, False)]
)
def test_all_permissions_are_denied_without_relations_or_queries(superuser, active):
    account = Account(
        email="member@example.org",
        is_superuser=superuser,
        is_staff=True,
        is_active=active,
        verified_at=timezone.now(),
    )
    assert not hasattr(account, "groups") and not hasattr(account, "user_permissions")
    account._perm_cache = {"accounts.change_account"}
    backend = AccountBackend()
    for obj in (None, account):
        for name in (
            "get_user_permissions",
            "get_group_permissions",
            "get_all_permissions",
        ):
            assert getattr(account, name)(obj) == set()
            assert asyncio.run(getattr(account, "a" + name)(obj)) == set()
            assert getattr(backend, name)(account, obj) == set()
            assert asyncio.run(getattr(backend, "a" + name)(account, obj)) == set()
        assert not account.has_perm("accounts.change_account", obj)
        assert not asyncio.run(account.ahas_perm("accounts.change_account", obj))
        assert not account.has_perms(["accounts.change_account"], obj)
        assert not asyncio.run(account.ahas_perms(["accounts.change_account"], obj))
        assert not backend.has_perm(account, "accounts.change_account", obj)
        assert not asyncio.run(
            backend.ahas_perm(account, "accounts.change_account", obj)
        )
        # L'évaluation SQL nécessite un vrai backend, même pour QuerySet.none().
        assert isinstance(
            backend.with_perm("accounts.change_account", obj=obj), EmptyQuerySet
        )
    assert not account.has_module_perms("accounts")
    assert not asyncio.run(account.ahas_module_perms("accounts"))
    assert not backend.has_module_perms(account, "accounts")
    assert not asyncio.run(backend.ahas_module_perms(account, "accounts"))
