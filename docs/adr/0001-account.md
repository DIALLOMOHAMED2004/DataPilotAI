# ADR 0001 — Identité globale et permissions refusées

Décision approuvée pour P1.1-C, 14 décembre 2026.

`accounts.Account` hérite d'`AbstractBaseUser`, sans `PermissionsMixin`.
La table `account` conserve les onze colonnes du SQL V2. Le mot de passe
reste haché avec Django ; son champ est redéfini en `text`.

L'UUID possède un défaut Python et un défaut PostgreSQL `gen_random_uuid()`.
`created_at` utilise `TransactionNow()` pour conserver la sémantique de `now()`.
Les autres valeurs initiales sont applicatives et ne deviennent pas des défauts SQL.
L'unicité explicite du courriel évite l'index LIKE ajouté par un champ text unique.

La création par le gestionnaire exige un mot de passe d'au moins 12 caractères,
non courant, non exclusivement numérique et non similaire au courriel, selon
les validateurs Django. `set_password()` et les écritures ORM directes ne sont
pas des points d'entrée de création validés : le code appelant doit utiliser
le gestionnaire ou assurer explicitement la validation appropriée.

La canonisation enlève les espaces ASCII périphériques et applique `lower()`.
Elle est commune au gestionnaire, à `clean()`, à `save()` et aux recherches
synchrones/asynchrones. La NFKC d'`AbstractBaseUser.clean()` et `casefold()`
ne sont pas appliquées. Les adresses invalides sont rejetées.
`save()` valide le courriel, sans prétendre valider l'ensemble du modèle.
`update_fields` conserve sa portée habituelle : le courriel doit y figurer
pour persister sa modification.

`bulk_create`, `bulk_update`, `QuerySet.update` et le SQL direct contournent
ces méthodes. Les contraintes SQL restent obligatoires, mais ne vérifient ni
la syntaxe complète d'une adresse ni la qualité d'un mot de passe.
Python et PostgreSQL peuvent différer pour certaines minuscules Unicode selon
la collation. Les cas représentatifs du test PostgreSQL de canonisation ont
réussi sur la cible PostgreSQL 16.16, UTF8, locale `C.utf8`. Ce résultat ne
garantit pas l'équivalence pour toutes les adresses Unicode ni d'autres collations.

Le backend réutilise l'authentification de `ModelBackend` et les méthodes
publiques de permissions vides de `BaseBackend`. Il exige un compte actif
et un courriel vérifié, y compris à la restauration d'une session.
Toutes les permissions sont refusées, même pour les superutilisateurs.
Les méthodes du modèle suivent la même politique, y compris `has_perms([])`.
`with_perm()` renvoie un queryset vide. Django 5.2 ne fournit pas `awith_perm()`.
Aucune relation `groups` ou `user_permissions` n'est consultée.
Les deux getters asynchrones de permissions vides retournent directement leur
résultat, sans passage en thread. Les essais d'adaptation imbriquée sync/async
ont bloqué dans l'environnement d'exécution ; les passerelles réelles avec ORM
et les requêtes ASGI complètes restent à valider. Les quatre tests PostgreSQL
réussis n'exercent pas l'authentification asynchrone avec ORM réel, ni les
parcours HTTP complets de sessions et de protection CSRF.

`create_user` interdit les privilèges globaux. `create_superuser` exige les
trois indicateurs actifs et refuse une vérification fournie à la création.
Un premier superutilisateur reste donc non authentifiable jusqu'à une vraie
procédure de vérification, à définir dans un autre lot.

Les tables techniques prévues sont `django_migrations`, `django_content_type`,
`auth_permission`, `auth_group`, `auth_group_permissions` et `django_session`.
Les groupes Django ne représentent jamais une adhésion organisationnelle.
Django Admin n'est pas activé. Son ajout et toute permission positive
nécessiteront une décision explicite.

La migration initiale est générée hors connexion avec les settings de tests
unitaires et le backend fictif natif de Django. Aucun historique de base réelle
n'est alors contrôlé. Sa génération ne vaut pas autorisation d'exécution.

Les tests PostgreSQL utilisent un schéma préprovisionné et déjà migré :
la fixture de préparation ne crée, ne migre et ne détruit aucune base.
Elle vérifie la cible, PostgreSQL 16, les privilèges runtime et l'absence de
migrations en attente. Les tests utilisent des transactions annulées.

Le développeur a confirmé leur exécution réelle sur `test_datapilot_accounts`
avec `datapilot_test_runtime` : les quatre tests d'intégration ont réussi
en 7,27 s (persistance et contraintes, authentification et révocation, schéma
physique, canonisation représentative). Il a également confirmé 16 migrations
appliquées sur chaque base dédiée de développement et de test, sept tables
conformes et onze colonnes et deux index pour `account`. Ces résultats sont
rapportés à la clôture documentaire, sans nouvelle exécution des tests.
