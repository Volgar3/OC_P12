# Epic Events — CRM

Application CRM (Customer Relationship Management) en ligne de commande pour Epic Events,
entreprise d'organisation d'événements. Elle permet de gérer de façon sécurisée les clients,
les contrats et les événements, avec des droits différents selon le département du
collaborateur (gestion, commercial, support).

Fonctionnalités : connexion sécurisée (mots de passe hachés, jeton JWT d'une heure),
permissions par département, lecture filtrée, création et modification des clients,
contrats et événements, gestion des collaborateurs, affichage en tableaux et
journalisation des erreurs avec Sentry.

## Technologies

- Python 3.10 ou plus récent
- PostgreSQL (testé avec la version 18)
- SQLAlchemy 2 (ORM) et psycopg 3 (driver PostgreSQL)
- Argon2 (hachage des mots de passe)
- click (commandes) et rich (tableaux et couleurs dans le terminal)
- Sentry (journalisation des erreurs et des événements importants)
- python-dotenv (configuration par variables d'environnement)

## Installation

### 1. Prérequis

- **Python 3.10+** : vérifier avec `python3 --version`.
- **PostgreSQL** installé et démarré, avec un compte **super-utilisateur** dont vous
  connaissez le nom (et le mot de passe s'il en a un).
  - macOS (Homebrew) :
    ```bash
    brew install postgresql@18
    brew services start postgresql@18
    ```
    Le super-utilisateur porte alors votre nom d'utilisateur macOS, sans mot de passe.
  - Windows / Linux : installer PostgreSQL depuis https://www.postgresql.org/download/.
    Le super-utilisateur s'appelle généralement `postgres`.

### 2. Récupérer le projet et installer les dépendances

```bash
git clone <url-du-depot>
cd <dossier-du-projet>
python3 -m venv env
source env/bin/activate          # Windows : env\Scripts\activate
pip install -r requirements.txt
```

### 3. Configurer le fichier `.env`

Copier le modèle, puis l'ouvrir et renseigner **toutes** les valeurs :

```bash
cp .env.example .env
```

| Variable | Rôle |
|---|---|
| `DB_HOST`, `DB_PORT` | Adresse du serveur PostgreSQL (`localhost`, `5432` par défaut). |
| `DB_NAME` | Nom de la base à créer (`epicevents`). |
| `DB_ADMIN_USER`, `DB_ADMIN_PASSWORD` | Super-utilisateur PostgreSQL **existant**. Utilisé uniquement par `init_db.py` pour créer les comptes et la base. Laisser le mot de passe vide s'il n'en a pas. |
| `DB_OWNER_USER`, `DB_OWNER_PASSWORD` | Compte **propriétaire** de la base, créé par `init_db.py` avec ce mot de passe. Sert uniquement à créer les tables. |
| `DB_APP_USER`, `DB_APP_PASSWORD` | Compte **applicatif**, créé par `init_db.py` avec ce mot de passe. Utilisé par le CRM, avec des droits limités. |
| `JWT_SECRET` | Clé secrète qui **signe** les jetons de connexion : un jeton modifié ou fabriqué sans elle est refusé. À générer (voir ci-dessous) et à ne jamais partager. |
| `SENTRY_DSN` | Adresse du projet Sentry (sentry.io > *Settings* > *Client Keys (DSN)*). **Facultatif** : vide, la journalisation est désactivée. Secret : ne jamais l'écrire dans le code. |
| `SENTRY_ENVIRONMENT` | Environnement affiché dans Sentry (`development` par défaut, `production`…). |

Choisissez des mots de passe robustes pour les comptes propriétaire et applicatif :
c'est `init_db.py` qui crée ces comptes avec les mots de passe que vous inscrivez ici.

Générez ensuite la valeur de `JWT_SECRET` (une longue chaîne aléatoire) et collez-la
dans le `.env` :

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

> Le fichier `.env` contient des secrets : il est ignoré par Git et ne doit **jamais**
> être versionné.

### 4. Initialiser la base de données

```bash
python -m scripts.init_db
```

(À lancer depuis la racine du projet : les scripts sont dans le dossier `scripts/`.)

Le script effectue, dans l'ordre :

1. la création des comptes `DB_OWNER_USER` et `DB_APP_USER` (sans aucun privilège
   global) avec les mots de passe du `.env` ;
2. la création de la base `DB_NAME`, dont seul le compte applicatif peut se connecter,
   et l'attribution à ce compte des seuls droits de lecture/écriture des données ;
3. le lancement de `seed.py`, qui crée les tables (avec le compte propriétaire) puis
   insère les 3 départements et leurs permissions.

Résultat attendu :

```
1/3 Comptes epicevents_owner et epicevents_app prêts.
2/3 Base epicevents prête, droits du compte applicatif appliqués.
3/3 Tables, départements et permissions créés.
```

Le script peut être relancé sans risque : il ne recrée pas ce qui existe déjà.

**Changer le mot de passe d'un compte** : modifier `DB_APP_PASSWORD` ou
`DB_OWNER_PASSWORD` dans le `.env`, puis relancer `python -m scripts.init_db`. Le script
met à jour le mot de passe du compte existant ; l'ancien ne fonctionne plus.

### 5. Vérifier la connexion

```bash
python -m crm.database
```

Doit afficher `Connexion OK : epicevents_app sur la base epicevents (...)`.

### 6. (Recommandé) Exiger les mots de passe côté PostgreSQL

Certaines installations (notamment Homebrew) acceptent les connexions locales **sans mot
de passe** (méthode `trust`). Pour l'interdire, remplacer `trust` par `scram-sha-256` dans
le fichier `pg_hba.conf` (son emplacement s'obtient avec `psql postgres -c 'SHOW hba_file'`),
puis redémarrer PostgreSQL. Pensez à définir d'abord un mot de passe pour le
super-utilisateur (`\password` dans `psql`) et à le reporter dans `DB_ADMIN_PASSWORD`.

### Dépannage

- **« Connexion à PostgreSQL impossible »** : le serveur n'est pas démarré
  (`brew services list` sur macOS) ou les identifiants du `.env` sont faux.
- **PostgreSQL refuse de démarrer** (état `error`, journal :
  `lock file "postmaster.pid" already exists`) : après un redémarrage brutal du Mac,
  un ancien verrou est resté. Vérifier qu'aucun PostgreSQL ne tourne
  (`pgrep -fl postgres` ne doit rien afficher), puis supprimer
  `$(brew --prefix)/var/postgresql@18/postmaster.pid` et relancer
  `brew services restart postgresql@18`.

## Utilisation

```bash
python epicevents.py --help          # liste des commandes
python epicevents.py user --help     # actions sur les collaborateurs
```

Les commandes de session sont au premier niveau, les autres sont rangées par entité
(`python epicevents.py <entité> <action>`) :

| Commande | Rôle | Réservé à |
|---|---|---|
| `login` | Se connecter (3 essais) ; la session dure 1 h | — |
| `logout` | Se déconnecter | — |
| `user create` | Créer un collaborateur | gestion |
| `user update` | Modifier un collaborateur (département, mot de passe…) | gestion |
| `user delete` | Supprimer un collaborateur | gestion |
| `client list` | Afficher tous les clients | tous |
| `client create` | Créer un client (associé au commercial connecté) | commercial |
| `client update` | Modifier un de ses clients | commercial |
| `contract list` | Afficher tous les contrats | tous |
| `contract unsigned` | Contrats non signés | tous |
| `contract unpaid` | Contrats pas entièrement payés | tous |
| `contract create` | Créer un contrat pour un client | gestion |
| `contract update` | Modifier un contrat, client compris (commercial : ceux de ses clients) | gestion, commercial |
| `event list` | Afficher tous les événements | tous |
| `event no-support` | Événements sans support associé | tous |
| `event mine` | Mes événements (dont je suis le support) | tous |
| `event create` | Créer un événement pour un de ses clients, contrat signé | commercial |
| `event update` | Modifier un événement dont on est le support | support |
| `event assign` | Associer un collaborateur support à un événement | gestion |

`user create` demande le nom, l'email, le département (gestion, commercial ou support)
et le mot de passe (saisi deux fois, sans affichage). Le mot de passe est enregistré
haché avec Argon2. **Le tout premier compte peut être créé sans être connecté : créez un
collaborateur du département gestion**, c'est lui qui gérera ensuite les autres comptes.

Les clients, contrats et événements se désignent par leur numéro (colonne « N° » des
tableaux) : la liste des éléments que vous pouvez choisir s'affiche avant la question. Chaque saisie est vérifiée avant l'écriture en base (email, téléphone,
montants, dates `jj/mm/aaaa hh:mm`, nombre de participants…) et redemandée si elle est
invalide ; en modification, Entrée seule garde la valeur actuelle.

### Données de démonstration (facultatif)

Pour essayer l'application sans tout saisir, ce script ajoute des collaborateurs de
chaque département, 5 clients, 5 contrats et 5 événements, chacun illustrant un cas
différent (contrat non signé, événement sans support…) :

```bash
python -m scripts.test_data            # --reset pour les supprimer et les recréer
```

Comptes créés (mot de passe `Test1234`) : `gestion@test.io`, `commercial1@test.io`,
`commercial2@test.io`, `support1@test.io`, `support2@test.io`, `support3@test.io`.

## Sécurité

- **Moindre privilège** : le CRM se connecte avec un compte qui peut seulement lire et
  écrire des données (`SELECT`, `INSERT`, `UPDATE`, `DELETE`). Il ne peut ni créer, ni
  modifier, ni supprimer de tables, et lui seul peut se connecter à la base du CRM.
- **Aucun secret dans le code** : identifiants lus depuis le `.env`, ignoré par Git.
- **Mots de passe des collaborateurs** : jamais stockés en clair, uniquement leur
  empreinte Argon2id salée (`security.py`).
- **Affichage** : les données sont affichées en texte brut par rich ; un nom contenant
  des balises de style (`[red]`…) s'affiche tel quel au lieu d'être interprété.
- **Injections SQL** : toutes les requêtes passent par l'ORM SQLAlchemy ou par des
  requêtes paramétrées.
- **Cohérence des données** : contraintes vérifiées par PostgreSQL (montant restant
  compris entre 0 et le montant total, date de fin après la date de début, nombre de
  participants positif).
- **Journalisation (Sentry)** : les exceptions inattendues, la création, la
  modification et la suppression d'un collaborateur, et la signature d'un contrat sont
  envoyées à Sentry. Seuls des identifiants sont transmis (aucun mot de passe, email ni
  nom), et le DSN est lu depuis le `.env`.

## Rôles et permissions

Chaque collaborateur appartient à un département, qui détermine ses permissions :

| Permission | Gestion | Commercial | Support |
|---|:---:|:---:|:---:|
| `read_clients`, `read_contracts`, `read_events` | ✅ | ✅ | ✅ |
| `create_own_client`, `update_own_client` | | ✅ | |
| `update_own_contract` | | ✅ | |
| `create_event` | | ✅ | |
| `create_contract`, `update_contract` | ✅ | | |
| `update_event` | ✅ | | |
| `create_user`, `update_user`, `delete_user` | ✅ | | |
| `update_own_event` | | | ✅ |

Les permissions `own` ne s'appliquent qu'aux éléments dont le collaborateur est
responsable (ses clients, les contrats de ses clients, ses événements).

## Schéma de la base de données

![Schéma de la base de données](docs/schema_bdd.png)

| Table | Contenu |
|---|---|
| `users` | Collaborateurs (nom, email, empreinte du mot de passe, département) |
| `groups` | Départements : gestion, commercial, support |
| `permissions` | Permissions |
| `group_permissions` | Association départements ↔ permissions |
| `clients` | Clients, rattachés à leur commercial |
| `contracts` | Contrats, rattachés à un client |
| `events` | Événements, rattachés à un contrat et (éventuellement) à un support |

## Structure du projet

Architecture **MVC** avec une couche d'accès aux données (les **managers**) :

```
├── epicevents.py         # point d'entrée : python epicevents.py <entité> <action>
├── crm/                  # code de l'application
│   ├── models/           # M : modèles SQLAlchemy (tables, relations, contraintes)
│   ├── views/            # V : affichage dans le terminal et saisie
│   ├── controllers/      # C : logique métier et vérification des permissions
│   ├── managers/         # seul point d'accès à la base de données
│   ├── exceptions.py     # erreurs de saisie (ValidationError)
│   ├── database.py       # connexion à PostgreSQL à partir du .env
│   ├── security.py       # hachage et vérification des mots de passe (Argon2)
│   └── sentry.py         # journalisation Sentry (DSN lu dans le .env)
├── tests/                # tests unitaires et d'intégration (pytest)
├── scripts/              # outillage (à lancer depuis la racine)
│   ├── init_db.py        # initialisation complète : comptes, base, droits, puis seed
│   ├── seed.py           # tables, départements, permissions et leurs associations
│   ├── test_data.py      # données de démonstration (comptes @test.io)
│   └── check.sh          # vérification qualité : Ruff
├── .githooks/pre-push    # lance scripts/check.sh avant chaque git push
├── pyproject.toml        # configuration de Ruff, pytest et de la couverture
├── docs/schema_bdd.png   # schéma de la base de données
├── .env.example          # modèle de configuration
└── requirements.txt
```

## Tests

Les tests utilisent **pytest** et la base PostgreSQL configurée dans le `.env` (étape 4
de l'installation). Chaque test tourne dans une **transaction annulée** à la fin :
la base n'est jamais modifiée, et les données de test (emails en `@pytest.local`) sont
créées puis effacées à chaque fois. Le token est écrit dans un dossier temporaire et
Sentry est remplacé par un faux : rien n'est envoyé.

```bash
pytest                                 # lancer tous les tests
pytest --cov                           # avec le rapport de couverture
pytest --cov --cov-report=html         # rapport détaillé dans htmlcov/index.html
```

| Fichier | Type | Ce qui est vérifié |
|---|---|---|
| `test_validators.py` | unitaire | validations : emails, téléphones, montants, dates, participants, notes |
| `test_security.py` | unitaire | hachage Argon2, fichier token, JWT (expiré, invalide, autre clé) |
| `test_sentry.py` | unitaire | démarrage de Sentry, données personnelles exclues, envoi des événements |
| `test_auth.py` | intégration | login (3 essais, session déjà ouverte), logout, permissions lues en base |
| `test_user.py` | intégration | création, modification, suppression des collaborateurs, journalisation |
| `test_client.py` | intégration | lecture, création, modification (ses clients uniquement) |
| `test_contract.py` | intégration | filtres, création, modification, propriété, journalisation de la signature |
| `test_event.py` | intégration | filtres, création (contrat signé), modification, association du support |
| `test_cli.py` | intégration | commandes click, aide, capture des erreurs inattendues |

Couverture actuelle : **94 %** (115 tests).

## Qualité du code

**Ruff** vérifie le respect de PEP 8, l'ordre des imports, le nommage et les bugs
fréquents, et formate le code (longueur de ligne : 88).

```bash
ruff check . --fix && ruff format .   # corriger le style automatiquement
./scripts/check.sh                    # tout vérifier, comme avant un push
```

**Aucun push de code non conforme** : un hook Git lance `scripts/check.sh` avant chaque
`git push` et l'annule si Ruff signale un problème. Il s'active **une fois par clone** :

```bash
git config core.hooksPath .githooks
```
