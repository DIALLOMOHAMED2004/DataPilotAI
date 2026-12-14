"""Déclaration de l'application des comptes."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "apps.identity.accounts"
    label = "accounts"
    verbose_name = "Comptes"
