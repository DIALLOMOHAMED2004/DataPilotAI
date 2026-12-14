"""Authentification Django native ; aucune permission autorisée dans P1.1-C."""

from django.contrib.auth.backends import BaseBackend, ModelBackend

from .models import Account


class AccountBackend(ModelBackend):
    """Refuse les comptes non vérifiés et toute permission implicite."""

    def user_can_authenticate(self, user):
        return super().user_can_authenticate(user) and user.verified_at is not None

    # BaseBackend fournit des méthodes publiques sans recherche de relations M2M.
    get_user_permissions = BaseBackend.get_user_permissions
    get_group_permissions = BaseBackend.get_group_permissions
    get_all_permissions = BaseBackend.get_all_permissions
    aget_all_permissions = BaseBackend.aget_all_permissions
    has_perm = BaseBackend.has_perm
    ahas_perm = BaseBackend.ahas_perm

    async def aget_user_permissions(self, user_obj, obj=None):
        # Aucun calcul synchrone ni accès SQL ne justifie un passage en thread.
        return set()

    async def aget_group_permissions(self, user_obj, obj=None):
        return set()

    def with_perm(self, perm, is_active=True, include_superusers=True, obj=None):
        """Renvoie un queryset vide, sans recherche de groupes ou permissions."""
        return Account.objects.none()
