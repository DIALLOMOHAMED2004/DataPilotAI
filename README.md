# DataPilotAI

Socle P1.1-C : identité globale, authentification Django par courriel et sessions,
permissions refusées par défaut. Aucun endpoint public, Admin, organisation ou
traitement analytique n'est activé. Le projet ne provisionne aucune base automatiquement.

## État validé de P1.1-C

Environnement local Ubuntu : Python 3.12.3, Django 5.2.20, uv 0.13.15,
`.venv/` et PostgreSQL 16.16 natif. L'ancien `venv/` est préservé.
Docker reste prévu dans l'architecture cible ; son intégration est volontairement
reportée. Les bases ci-dessous ont été provisionnées manuellement.

| Usage | Cluster et connexion | Base | Identités SQL |
| --- | --- | --- | --- |
| Développement | `16/main`, `127.0.0.1:5432` | `datapilot_dev` | `datapilot_migrator`, `datapilot_runtime` |
| Tests | `16/datapilottest`, `localhost:55433`, démarrage manuel | `test_datapilot_accounts` | `datapilot_test_migrator`, `datapilot_test_runtime` |

Résultats historiques, non réexécutés lors de la clôture documentaire :

- 70 tests sans base réussis lors de l'intervention corrective de l'agent.
- 4 tests PostgreSQL réussis en 7,27 s depuis le terminal du développeur.
- Sur chaque base, le développeur a confirmé 16 migrations appliquées, sept
  tables, onze colonnes dans `account`, deux index (clé primaire et unicité du
  courriel) et la contrainte de canonisation. Aucun `auth_user` ni table métier
  supplémentaire ; tables détenues par le migrator, runtime non privilégié.
- Encodage UTF8, locale `C.utf8`, contrôle Django sans problème ni avertissement
  masqué et démarrage local avec `datapilot_runtime` confirmés par le développeur.

## Installation initiale : Python

Python 3.12, Django 5.2 LTS, dépendances dans `pyproject.toml` et `uv.lock`.
L'ancien `venv/` est conservé. Vérifier que `.venv/` n'est pas un lien vers lui.
Vérifier aussi `UV_PROJECT_ENVIRONMENT`. Ne pas utiliser l'option `--active`.
uv doit être disponible ; aucune installation globale n'est effectuée par le projet.

```bash
UV_PROJECT_ENVIRONMENT=.venv uv sync --locked --python 3.12
UV_PROJECT_ENVIRONMENT=.venv uv run --locked python --version
UV_PROJECT_ENVIRONMENT=.venv uv run --locked python -m django --version
```

Sur une nouvelle machine, préparer et valider PostgreSQL avant de lancer Django :
voir le [provisionnement initial](#installation-initiale--postgresql).

## Utilisation quotidienne : configuration et démarrage

Cette procédure suppose la base de développement déjà provisionnée et migrée.
Les paramètres Django ne chargent automatiquement aucun fichier `.env`.
Le fichier [`.env.example`](.env.example) contient uniquement des valeurs fictives.

Pour une future configuration persistante, créer personnellement, avec un
`umask 077`, un fichier local de confiance `.env.local`, ignoré par Git,
contenant une clé Django stable,
secrète et forte d'au moins 50 caractères et les seuls identifiants SQL du runtime.
Ne pas y placer de mot de passe migrator ni activer les tests PostgreSQL par défaut.
Exemple de contenu Bash à adapter ; les deux secrets ci-dessous sont fictifs
et volontairement refusés par les settings :

```bash
DJANGO_SETTINGS_MODULE=config.settings.local
DJANGO_SECRET_KEY='example-only-replace-with-a-stable-secret'
DATAPILOT_DB_HOST=127.0.0.1
DATAPILOT_DB_PORT=5432
DATAPILOT_DB_NAME=datapilot_dev
DATAPILOT_DB_USER=datapilot_runtime
DATAPILOT_DB_PASSWORD='example-only-replace-with-the-runtime-password'
```

Respecter les règles de citation Bash pour les caractères spéciaux des secrets.
Restreindre les permissions du fichier à son propriétaire, puis le charger
explicitement dans un sous-shell dédié ; `set -a` exporte les affectations :

```bash
(
  set -e
  chmod 600 .env.local
  set -a
  . ./.env.local
  set +a
  .venv/bin/python -B manage.py check --fail-level WARNING
  .venv/bin/python -B manage.py runserver 127.0.0.1:8000
)
```

Le chargement ne nécessite aucune dépendance supplémentaire et ne modifie pas
l'environnement du shell parent. Ce fichier et les secrets restent à fournir
personnellement ; ils n'ont pas été créés pendant la clôture documentaire.
Le serveur de développement reste limité à la boucle locale. Avec le routage
vide et `DEBUG=True`, `/` et `/favicon.ico` affichent la page d'installation
Django avec HTTP 200 : aucun endpoint métier n'est ainsi validé.
Les scripts de démarrage n'appliquent aucune migration ; `runserver` peut lire
leur historique. Pour la production, une clé dédiée et `DJANGO_ALLOWED_HOSTS`
explicite sont requis, avec HTTPS ; le déploiement reste hors de ce sous-lot.

## Vérifications sans base

```bash
DJANGO_SETTINGS_MODULE=config.settings.test DATAPILOT_TEST_MODE=unit \
  .venv/bin/python -B manage.py check --fail-level WARNING
DJANGO_SETTINGS_MODULE=config.settings.test DATAPILOT_TEST_MODE=unit \
  .venv/bin/python -B -m pytest \
  apps/identity/accounts/tests/test_models.py \
  apps/identity/accounts/tests/test_backends.py \
  apps/identity/accounts/tests/test_schema.py tests/test_settings.py
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

Le mode `unit` emploie le backend fictif Django : toute requête SQL est refusée.
Il ne teste pas PostgreSQL au moyen de SQLite. Les tests du gestionnaire simulent
uniquement la sauvegarde ; ils ne prouvent pas la persistance ou l'unicité physique.
Les tests de settings chargent des valeurs publiques de test, sans connexion.
Avec Django 5.2.20, la contrainte `account_email_key` de `Meta.constraints`
est reconnue par le contrôle d'unicité de `USERNAME_FIELD` : aucun `auth.W004`.
Il n'est nécessaire ni d'ajouter `unique=True`, ni de masquer cet avertissement.

La [migration initiale](apps/identity/accounts/migrations/0001_initial.py) a été
générée hors connexion, puis appliquée personnellement par le développeur sur
les deux bases identifiées. Aucun test fonctionnel n'est relancé pour cette
mise à jour documentaire.

## Installation initiale : PostgreSQL

Les commandes suivantes décrivent la préparation d'une nouvelle installation.
Ne pas les rejouer sur les bases et rôles déjà provisionnés. Toute opération
nécessite l'inventaire et la validation de sa cible par le développeur.
Les rôles sont globaux au cluster. Si un nom existe déjà, s'arrêter et examiner
son usage : ne pas le remplacer, le modifier ou réutiliser sa base implicitement.
La locale constatée est `C.utf8` ; vérifier sa disponibilité sur chaque nouvelle
machine, ainsi que PostgreSQL 16, les noms et les ports disponibles.

<details>
<summary>Provisionner les rôles, les bases et le cluster de test sur une nouvelle installation</summary>

```bash
pg_lsclusters
locale -a
ss -ltn
sudo -u postgres psql -X -p 5432 -d postgres -c '\l'
sudo -u postgres psql -X -p 5432 -d postgres -c '\du'
```

Développement, seulement si les deux rôles et la base sont absents : ouvrir
`sudo -u postgres psql -X -v ON_ERROR_STOP=1 -p 5432 -d postgres`, puis examiner
et exécuter personnellement :

```sql
CREATE ROLE datapilot_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS NOREPLICATION;
\password datapilot_migrator
CREATE ROLE datapilot_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS NOREPLICATION;
\password datapilot_runtime
CREATE DATABASE datapilot_dev OWNER datapilot_migrator TEMPLATE template0
  ENCODING 'UTF8' LC_COLLATE 'C.utf8' LC_CTYPE 'C.utf8';
\connect datapilot_dev
REVOKE ALL ON DATABASE datapilot_dev FROM PUBLIC;
GRANT CONNECT ON DATABASE datapilot_dev TO datapilot_runtime;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO datapilot_runtime;
```

Ne donner aucun accès au rôle de migration depuis le rôle runtime.
Utiliser des secrets distincts et une authentification TCP adaptée ; ne pas
modifier automatiquement les règles d'authentification du cluster partagé.

Le cluster de test distinct isole les tests des autres projets. La commande
ci-dessous a été utilisée par le développeur : elle configure le démarrage
manuel et démarre le cluster lors de sa création. Sur une nouvelle machine,
vérifier personnellement `pg_lsclusters` et `ss -ltn`, puis valider le nom et
la disponibilité du port 55433 avant toute création. Conserver l'écoute locale.

```bash
sudo pg_createcluster --port 55433 --start-conf=manual --start 16 datapilottest
sudo -u postgres psql -X -v ON_ERROR_STOP=1 -p 55433 -d postgres
```

Aux utilisations suivantes, si le cluster de test est arrêté :

```bash
sudo pg_ctlcluster 16 datapilottest start
```

Dans cette seule nouvelle instance de test :

```sql
CREATE ROLE datapilot_test_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS NOREPLICATION;
\password datapilot_test_migrator
CREATE ROLE datapilot_test_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS NOREPLICATION;
\password datapilot_test_runtime
CREATE DATABASE test_datapilot_accounts OWNER datapilot_test_migrator TEMPLATE template0
  ENCODING 'UTF8' LC_COLLATE 'C.utf8' LC_CTYPE 'C.utf8';
\connect test_datapilot_accounts
REVOKE ALL ON DATABASE test_datapilot_accounts FROM PUBLIC;
GRANT CONNECT ON DATABASE test_datapilot_accounts TO datapilot_test_runtime;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO datapilot_test_runtime;
```

</details>

## Migrations : identité distincte du runtime

Les migrations initiales sont déjà appliquées sur l'installation validée.
Les commandes ci-dessous servent à une nouvelle cible autorisée ou à une future
migration approuvée, après examen du SQL. Utiliser les seuls identifiants du
migrator de la cible ; ne jamais exécuter le SQL V2 intégral.

Développement : après validation de `datapilot_dev`, utiliser les settings locaux,
les variables `DATAPILOT_DB_*` et le rôle `datapilot_migrator`. La clé
`DJANGO_SECRET_KEY` forte dédiée doit déjà être injectée dans l'environnement.
Exemple Bash à examiner, puis à exécuter seulement après autorisation :

```bash
(
  export DJANGO_SETTINGS_MODULE=config.settings.local
  export DATAPILOT_DB_HOST=127.0.0.1 DATAPILOT_DB_PORT=5432
  export DATAPILOT_DB_NAME=datapilot_dev DATAPILOT_DB_USER=datapilot_migrator
  read -r -s -p 'Mot de passe du migrator de développement : ' DATAPILOT_DB_PASSWORD
  export DATAPILOT_DB_PASSWORD
  .venv/bin/python -B manage.py migrate
)
```

Test : utiliser **`config.settings.test`**, `DATAPILOT_TEST_MODE=postgres` et
uniquement les variables **`DATAPILOT_TEST_DB_*`**, avec le rôle
**`datapilot_test_migrator`**. Les settings locaux refusent le préfixe
`test_datapilot_` et ne conviennent donc pas à cette opération. Aucune clé ni
configuration PostgreSQL de développement n'est requise par les settings de test.
La cible effective est `test_datapilot_accounts`, sans ajout d'un autre `test_`.
Exemple Bash, soumis à la même autorisation préalable :

```bash
(
  export DJANGO_SETTINGS_MODULE=config.settings.test DATAPILOT_TEST_MODE=postgres
  export DATAPILOT_TEST_DB_HOST=127.0.0.1 DATAPILOT_TEST_DB_PORT=55433
  export DATAPILOT_TEST_DB_NAME=test_datapilot_accounts
  export DATAPILOT_TEST_DB_USER=datapilot_test_migrator
  read -r -s -p 'Mot de passe du migrator de test : ' DATAPILOT_TEST_DB_PASSWORD
  export DATAPILOT_TEST_DB_PASSWORD
  .venv/bin/python -B manage.py migrate
)
```

Les sous-shells isolent les identifiants de migration du processus runtime.
Sur une base neuve, `migrate` crée les sept tables approuvées : `account`,
`django_migrations`, `django_content_type`, `auth_permission`, `auth_group`,
`auth_group_permissions` et `django_session`.

### Privilèges runtime après migration

<details>
<summary>Attribuer les droits sur une nouvelle cible et contrôler les identités runtime</summary>

Ces droits sont déjà attribués sur les bases validées. Sur une nouvelle
installation, après migration et contrôle du schéma, les attribuer en tant
que propriétaire ou administrateur dans la seule base de développement :

```sql
GRANT SELECT, INSERT, UPDATE ON account TO datapilot_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON django_session TO datapilot_runtime;
GRANT SELECT ON django_migrations TO datapilot_runtime;
```

Dans la seule nouvelle base de test :

```sql
GRANT SELECT, INSERT, UPDATE ON account TO datapilot_test_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON django_session TO datapilot_test_runtime;
GRANT SELECT ON django_migrations TO datapilot_test_runtime;
```

Aucun droit sur les tables de permissions n'est requis pour la politique actuelle.
Les clés d'Account et de session ne nécessitent pas de séquence pour le runtime.
Ces droits n'incluent ni suppression des comptes, ni DDL, ni propriété des tables.

Après attribution des droits, vérifier personnellement chaque identité runtime
par TCP et saisie interactive du mot de passe, dans sa seule base dédiée :

```bash
psql -X -W -h 127.0.0.1 -p 5432 -U datapilot_runtime -d datapilot_dev
psql -X -W -h 127.0.0.1 -p 55433 -U datapilot_test_runtime -d test_datapilot_accounts
```

Ouvrir ces sessions séparément. Dans chacune, cette lecture doit confirmer la
base et le rôle attendus, avec tous les indicateurs de privilèges à `false` :

```sql
SELECT current_database(), current_user, rolsuper, rolbypassrls,
       rolcreatedb, rolcreaterole, rolreplication,
       has_schema_privilege(current_user, 'public', 'CREATE') AS schema_create,
       has_database_privilege(current_user, current_database(), 'CREATE') AS db_create,
       EXISTS (SELECT 1 FROM pg_auth_members WHERE member = r.oid) AS role_membership,
       EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
               WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p')
                 AND c.relowner = r.oid) AS owns_tables
FROM pg_roles r WHERE rolname = current_user;
\dt+ public.*
\dp public.*
```

Vérifier aussi les propriétaires et les privilèges des sept tables : seuls les
migrators doivent être propriétaires. Ces lectures ont été réalisées par le
développeur sur son installation ; elles restent à reproduire sur une nouvelle
cible et ne remplacent pas l'examen des droits effectifs.

</details>

## Tests PostgreSQL : runtime de test uniquement

Après migration séparée, attribution des droits et vérification personnelle de
la cible, utiliser exclusivement **`datapilot_test_runtime`**, avec son propre
mot de passe. Le migrator est refusé par pytest avant toute connexion :

```bash
(
  export DJANGO_SETTINGS_MODULE=config.settings.test DATAPILOT_TEST_MODE=postgres
  export DATAPILOT_TEST_DB_HOST=127.0.0.1 DATAPILOT_TEST_DB_PORT=55433
  export DATAPILOT_TEST_DB_NAME=test_datapilot_accounts
  export DATAPILOT_TEST_DB_USER=datapilot_test_runtime
  read -r -s -p 'Mot de passe du runtime de test : ' DATAPILOT_TEST_DB_PASSWORD
  export DATAPILOT_TEST_DB_PASSWORD DATAPILOT_TEST_DATABASE_READY=yes
  .venv/bin/python -B -m pytest apps/identity/accounts/tests/test_database.py
)
```

La fixture refuse une cible non préparée, un rôle privilégié ou propriétaire de
tables, une autre version majeure et des migrations en attente. Elle ne crée,
ne migre et ne supprime aucune base. Les tests PostgreSQL utilisent des transactions
annulées ; aucun `--reuse-db`, `--no-migrations`, `--fake` ou `flush` n'est nécessaire.
Les contrôles de noms et de ports ne remplacent pas l'inventaire du serveur réel.

## Limites et suites

Le cluster `16/main` est partagé avec d'autres projets. Le développeur a constaté
que `datapilot_runtime` dispose encore de `CONNECT` sur d'autres bases du cluster.
`PUBLIC`, qui concerne tous les rôles, reçoit par défaut `CONNECT` et `TEMPORARY`
sur les bases : cela peut expliquer ce résultat, sans établir l'origine exacte
des droits observés. `CONNECT` ne démontre ni une connexion acceptée par
`pg_hba.conf`, ni un droit de lecture des tables. Retirer un droit au seul rôle
runtime ne neutralise pas un droit qui reste accordé à `PUBLIC`.
Voir les [privilèges PostgreSQL 16](https://www.postgresql.org/docs/16/ddl-priv.html).

Cette limite est provisoirement acceptée pour le développement local de confiance.
Une isolation renforcée doit être examinée avant un déploiement partagé ou des
données sensibles. Aucun privilège des autres projets ni réglage PostgreSQL
n'est modifié par cette documentation.

Les quatre tests PostgreSQL couvrent la persistance, les contraintes, le schéma,
l'authentification synchrone et des cas représentatifs de canonisation. Ils ne
valident pas toutes les adresses Unicode, l'authentification asynchrone avec ORM
réel, les parcours ASGI, ni les sessions HTTP complètes et leur protection CSRF.
La vérification réelle du courriel reste à implémenter ; un premier superutilisateur
non vérifié ne peut pas s'authentifier. Ces limites restent à traiter dans les lots
concernés. Redis, Celery et P1.1-D ne sont pas engagés par cette clôture.

Voir [ADR 0001](docs/adr/0001-account.md) pour les décisions Account,
les limites des écritures ORM directes et la distinction activation/vérification.
