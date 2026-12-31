# CongoTalent : backend FastAPI + MySQL

API de l'application mobile CongoTalent. L'application Flutter fonctionne encore avec ses données locales :
ce backend n'y est **pas encore branché**.

- [Modèle de données](docs/SCHEMA.md) · [Endpoints](docs/API.md)

## Prérequis

- Python 3.12 ou plus récent (testé avec 3.13)
- MySQL 8.0 ou plus récent (testé avec 8.0.46). MariaDB n'est pas pris en charge.

## Installation

Windows (PowerShell), depuis le dossier `backend` :

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

macOS / Linux : `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements-dev.txt && cp .env.example .env`

Si PowerShell refuse le script d'activation : `Set-ExecutionPolicy -Scope Process RemoteSigned`.

## Configuration MySQL

Dans le client MySQL, avec un mot de passe de votre choix :

```sql
CREATE DATABASE congotalent CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE congotalent_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'congotalent'@'localhost' IDENTIFIED BY 'votre_mot_de_passe';
CREATE USER 'congotalent'@'127.0.0.1' IDENTIFIED BY 'votre_mot_de_passe';
GRANT ALL ON congotalent.* TO 'congotalent'@'localhost';
GRANT ALL ON congotalent.* TO 'congotalent'@'127.0.0.1';
GRANT ALL ON congotalent_test.* TO 'congotalent'@'localhost';
GRANT ALL ON congotalent_test.* TO 'congotalent'@'127.0.0.1';
```

## Variables d'environnement (`.env`)

| Variable | Rôle |
|---|---|
| `APP_ENV` | `development`, `test` ou `production` |
| `DATABASE_URL`, `TEST_DATABASE_URL` | connexions MySQL (remplacez `CHANGEZ_MOI`) ; la base de test doit finir par `_test` et elle est **vidée** par les tests |
| `JWT_SECRET` | obligatoire, 32 caractères au moins : `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ACCESS_TOKEN_MINUTES`, `REFRESH_TOKEN_DAYS` | durées des jetons (30 min, 30 jours) |
| `UPLOAD_DIR` | dossier des fichiers envoyés, à sauvegarder avec la base |
| `MAX_PDF_MB`, `MAX_IMAGE_MB` | tailles maximales (8 et 5) |
| `CORS_ORIGINS` | origines web de développement |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | administrateur à créer |
| `LOGIN_MAX_FAILURES`, `LOGIN_WINDOW_SECONDS` | frein aux essais de connexion (8 en 900 s) |

## Mot de passe oublié, notifications push, pages légales
- **E-mails** : renseignez `SMTP_HOST`, `SMTP_PORT` (587), `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`.
- **Push** (Web Push, gratuit) : `python -m app.cli vapid-key` affiche `VAPID_PRIVATE_KEY=…` à copier dans `.env`,
  une seule fois. Renseignez aussi `VAPID_SUBJECT=mailto:vous@exemple.cg`.
- **Pages publiques** : `/legal/privacy`, `/legal/terms`, `/legal/delete-account` (liens demandés par les magasins
  d'applications). Renseignez `SUPPORT_EMAIL` et faites relire les textes avant publication.

**Mise à jour d'une installation existante** : lancez `pip install -r requirements.txt` puis `alembic upgrade head` (les données sont conservées).

## Migrations et données

```bash
alembic upgrade head                # crée les tables
python -m app.cli init              # listes de référence
python -m app.cli create-admin      # compte défini par ADMIN_EMAIL et ADMIN_PASSWORD
```

Autre possibilité pour une base vide : importer `database/congotalent_schema.sql`.

Après un changement de modèle : `alembic revision --autogenerate -m "description"`, relire le fichier, puis
`alembic upgrade head`.

## Lancement et Swagger

```bash
uvicorn app.main:app --reload
```

- Swagger : http://127.0.0.1:8000/docs (bouton **Authorize** : collez un `accessToken`)
- État du serveur et de la base : http://127.0.0.1:8000/health

Depuis l'émulateur Android, l'ordinateur est `http://10.0.2.2:8000`. Depuis un téléphone du même réseau,
lancez avec `--host 0.0.0.0` et utilisez l'adresse IP de l'ordinateur.

## Tests

```bash
python -m pytest
```

42 tests sur un vrai MySQL, avec les tables créées par la migration.

## Avant une mise en production

La mise en ligne avec Docker, HTTPS et sauvegardes est décrite dans [`deploy/README.md`](deploy/README.md).
`APP_ENV=production` masque Swagger.

Mot de passe oublié : `python -m app.cli reset-password adresse@exemple.cg`.

Reste à prévoir :

- le compteur d'essais de connexion est en mémoire : un seul processus, ou un stockage partagé (Redis) ;
- analyse antivirus des fichiers reçus ;
- confirmation de l'adresse e-mail à l'inscription ;
- durée de conservation des données personnelles.

## Application Flutter

L'application mobile (projet séparé) utilise cette API : `GET /api/v1/sync` lui renvoie, selon le rôle,
les données de ses écrans ; chaque action passe par les autres routes.
