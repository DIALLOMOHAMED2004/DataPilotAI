"""Création contrôlée et recherche par courriel canonisé."""

from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email


class AccountManager(BaseUserManager):
    """Centralise la canonisation et interdit les privilèges implicites."""

    @classmethod
    def normalize_email(cls, email):
        """Reproduit lower(trim(email)), sans NFKC ni casefold additionnel."""
        if not isinstance(email, str):
            raise ValidationError("Une adresse électronique valide est obligatoire.")
        email = email.strip(" ").lower()
        validate_email(email)
        return email

    def get_by_natural_key(self, username):
        try:
            email = self.normalize_email(username)
        except ValidationError as exc:
            raise self.model.DoesNotExist from exc
        return self.get(email=email)

    async def aget_by_natural_key(self, username):
        try:
            email = self.normalize_email(username)
        except ValidationError as exc:
            raise self.model.DoesNotExist from exc
        return await self.aget(email=email)

    def _create_account(self, email, password, **extra_fields):
        if extra_fields.get("verified_at") is not None:
            raise ValueError(
                "La création ne constitue pas une vérification du courriel."
            )
        if not isinstance(password, str) or not password:
            raise ValidationError("Un mot de passe non vide est obligatoire.")
        account = self.model(email=self.normalize_email(email), **extra_fields)
        validate_password(password, user=account)
        account.set_password(password)
        # Les contraintes de base restent l'arbitre en cas d'écriture concurrente.
        account.full_clean(validate_unique=False, validate_constraints=False)
        account.save(using=self._db)
        return account

    def create_user(self, email, password=None, **extra_fields):
        """Crée un compte ordinaire sans privilège global ni vérification."""
        for flag in ("is_staff", "is_superuser"):
            if extra_fields.setdefault(flag, False) is not False:
                raise ValueError(f"{flag} doit être False pour un compte ordinaire.")
        return self._create_account(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        """Crée un compte privilégié qui reste non vérifié et sans permission."""
        for flag in ("is_active", "is_staff", "is_superuser"):
            if extra_fields.setdefault(flag, True) is not True:
                raise ValueError(f"{flag} doit être True pour un superutilisateur.")
        return self._create_account(email, password, **extra_fields)
