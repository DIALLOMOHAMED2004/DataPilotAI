"""Les tests PostgreSQL utilisent un schéma déjà provisionné et migré."""

import os

import pytest
from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


@pytest.fixture(scope="session")
def django_db_setup(django_db_blocker):
    """Ne crée, ne migre ni ne détruit automatiquement une base de test."""
    if (
        settings.TEST_MODE != "postgres"
        or os.environ.get("DATAPILOT_TEST_DATABASE_READY") != "yes"
    ):
        pytest.fail("Tests PostgreSQL non autorisés : cible préprovisionnée requise.")
    if settings.DATABASES["default"]["USER"] != "datapilot_test_runtime":
        pytest.fail(
            "Les tests PostgreSQL exigent exclusivement datapilot_test_runtime."
        )
    with django_db_blocker.unblock():
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT current_database(), current_user, rolsuper, rolbypassrls, "
                "rolcreatedb, rolcreaterole, "
                "EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n "
                "ON n.oid = c.relnamespace WHERE n.nspname = 'public' "
                "AND c.relkind IN ('r', 'p') AND c.relowner = r.oid), "
                "has_schema_privilege(current_user, 'public', 'CREATE'), "
                "has_database_privilege(current_user, current_database(), 'CREATE'), "
                "EXISTS (SELECT 1 FROM pg_auth_members WHERE member = r.oid) "
                "FROM pg_roles r WHERE rolname = current_user"
            )
            name, user, *privileges = cursor.fetchone()
        assert name == settings.DATABASES["default"]["NAME"]
        assert user == settings.DATABASES["default"]["USER"]
        assert not any(privileges), "Les tests doivent utiliser le rôle runtime."
        assert connection.pg_version // 10000 == 16
        executor = MigrationExecutor(connection)
        assert not executor.migration_plan(executor.loader.graph.leaf_nodes()), (
            "Le schéma de test doit être migré séparément, après autorisation."
        )
    yield
