"""Tests sans base : validation, hachage et politique des comptes."""

import uuid
from unittest.mock import Mock

import pytest
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.identity.accounts.managers import AccountManager
from apps.identity.accounts.models import Account

PASSWORD = "W7!river-orbit-copper-91"


@pytest.fixture
def persistence(monkeypatch):
    save = Mock()
    monkeypatch.setattr(Account, "save", save)
    return save


def test_create_user_validates_and_hashes_without_granting_privileges(persistence):
    account = Account.objects.create_user("  MEMBER@EXAMPLE.ORG  ", PASSWORD)
    assert account.email == "member@example.org"
    assert isinstance(account.id, uuid.UUID)
    assert account.is_active is True
    assert account.is_staff is False
    assert account.is_superuser is False
    assert account.locale == "fr" and account.timezone == "UTC"
    assert account.last_login is None and account.verified_at is None
    assert account.password != PASSWORD and account.check_password(PASSWORD)
    persistence.assert_called_once_with(using=None)


def test_superuser_remains_unverified_and_has_no_permission(persistence):
    account = Account.objects.create_superuser("operator@example.org", PASSWORD)
    assert account.is_active and account.is_staff and account.is_superuser
    assert account.verified_at is None
    assert account.check_password(PASSWORD)
    assert not account.has_perm("accounts.change_account")


@pytest.mark.parametrize("flag", ["is_staff", "is_superuser"])
def test_ordinary_creation_refuses_privileges(flag, persistence):
    with pytest.raises(ValueError):
        Account.objects.create_user("member@example.org", PASSWORD, **{flag: True})
    persistence.assert_not_called()


@pytest.mark.parametrize("flag", ["is_active", "is_staff", "is_superuser"])
def test_superuser_refuses_contradictory_flags(flag, persistence):
    with pytest.raises(ValueError):
        Account.objects.create_superuser(
            "operator@example.org", PASSWORD, **{flag: False}
        )
    persistence.assert_not_called()


@pytest.mark.parametrize("method", ["create_user", "create_superuser"])
def test_creation_does_not_accept_artificial_verification(method, persistence):
    with pytest.raises(ValueError):
        getattr(Account.objects, method)(
            "member@example.org", PASSWORD, verified_at=timezone.now()
        )
    persistence.assert_not_called()


@pytest.mark.parametrize("password", [None, "", "short", "123456789012"])
def test_password_policy_is_applied_by_the_manager(password, persistence):
    with pytest.raises(ValidationError):
        Account.objects.create_user("member@example.org", password)
    persistence.assert_not_called()


@pytest.mark.parametrize("email", [None, "", "  ", "invalid", "a@", "a@b.org\n"])
def test_invalid_email_is_rejected(email, persistence):
    with pytest.raises(ValidationError):
        Account.objects.create_user(email, PASSWORD)
    persistence.assert_not_called()


def test_clean_and_save_share_normalization_without_nfkc(monkeypatch):
    account = Account(email="  MEMBER@EXAMPLE.ORG  ")
    account.clean()
    assert account.email == "member@example.org"
    account.email = "  SECOND@EXAMPLE.ORG  "
    saved = Mock()
    monkeypatch.setattr(models.Model, "save", saved)
    account.save()
    assert account.email == "second@example.org"
    saved.assert_called_once()
    # Le domaine conserve sa représentation Unicode, hors conversion en minuscules.
    assert (
        AccountManager.normalize_email("member@ＥＸＡＭＰＬＥ.org")
        == "member@ｅｘａｍｐｌｅ.org"
    )
    with pytest.raises(ValidationError):
        Account(email="invalid").save()
