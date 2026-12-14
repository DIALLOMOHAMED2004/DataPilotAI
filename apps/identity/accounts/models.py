"""Identité globale conforme aux onze colonnes de la table account V2."""

import uuid

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.postgres.functions import RandomUUID, TransactionNow
from django.core.validators import validate_email
from django.db import models
from django.db.models.functions import Lower, Trim

from .managers import AccountManager


class Account(AbstractBaseUser):
    """Un compte global ne porte aucun droit organisationnel."""

    id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, db_default=RandomUUID(), editable=False
    )
    created_at = models.DateTimeField(db_default=TransactionNow(), editable=False)
    email = models.TextField(validators=[validate_email])
    password = models.TextField()
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    last_login = models.DateTimeField(null=True, blank=True, default=None)
    verified_at = models.DateTimeField(null=True, blank=True, default=None)
    locale = models.TextField(default="fr")
    timezone = models.TextField(default="UTC")

    objects = AccountManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "account"
        constraints = [
            models.UniqueConstraint(fields=["email"], name="account_email_key"),
            models.CheckConstraint(
                condition=models.Q(email=Lower(Trim("email"))),
                name="account_email_check",
            ),
        ]

    def clean(self):
        # AbstractBaseUser.clean appliquerait une NFKC non prévue par le SQL V2.
        self.email = AccountManager.normalize_email(self.email)

    def save(self, *args, **kwargs):
        """Valide le courriel ; save() ne déclenche pas full_clean()."""
        self.clean()
        return super().save(*args, **kwargs)

    def get_user_permissions(self, obj=None):
        return set()

    def get_group_permissions(self, obj=None):
        return set()

    def get_all_permissions(self, obj=None):
        return set()

    async def aget_user_permissions(self, obj=None):
        return set()

    async def aget_group_permissions(self, obj=None):
        return set()

    async def aget_all_permissions(self, obj=None):
        return set()

    def has_perm(self, perm, obj=None):
        return False

    def has_perms(self, perm_list, obj=None):
        return False

    def has_module_perms(self, app_label):
        return False

    async def ahas_perm(self, perm, obj=None):
        return False

    async def ahas_perms(self, perm_list, obj=None):
        return False

    async def ahas_module_perms(self, app_label):
        return False
