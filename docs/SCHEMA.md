# Phase 2 : modèle de données MySQL 8

Définition exacte : `alembic/versions/0001_initial.py` (types, longueurs, contraintes, index).
Toutes les tables sont en InnoDB, `utf8mb4_0900_ai_ci`, avec clé primaire `BIGINT`. Dates en `DATETIME(6)` UTC.

## Schéma relationnel

```
users 1─1 personal_profiles          users 1─n profile_entries
users 1─1 companies                  users 1─n files, refresh_tokens, notification_preferences
users 1─n posts n─1 companies        posts 1─n post_skills, comments, reports
users n─n posts  (post_likes, favorites)
posts 1─n applications n─1 users     applications 1─n application_events
users 1─n notifications              users 1─n activity_events (compte concerné et auteur)
reference_values (autonome)
```

## Tables

| Table | Colonnes | Clés, contraintes, index |
|---|---|---|
| users | role, email, password_hash, first_name, last_name, phone, city, status, suspension_reason, suspended_at, suspended_by_id, token_version, last_login_at, created_at, updated_at | e-mail unique ; index (role, status), city, created_at |
| personal_profiles | user_id, gender (male, female ; vide pour les anciens comptes), headline, bio, skills (JSON), certifications (JSON), photo_file_id, cv_file_id, phone_public, email_public, profile_searchable, verified_badge | PK = user_id |
| profile_entries | user_id, kind, title, place, period, details, position | index (user_id, kind) |
| companies | user_id, name, legal_name, email, phone, sector, city, address, legal_form, rccm, niu, representative, representative_role, description, presentation, missions, size, website, socials, logo_file_id, cover_file_id, verification_status, rejection_reason, verification_decided_at/by | user_id unique ; index verification_status, sector, city |
| files | owner_id, kind, original_name, storage_path, content_type, size_bytes, deleted_at | storage_path unique ; index (owner_id, kind) |
| posts | type, author_id, company_id, title, description, sector, city, location, contract, experience, salary_min, salary_max, views, status, moderation_status, moderation_reason, moderated_at/by, qualifications, responsibilities, benefits, contact, deadline, positions, study_level, background, education, mobility, availability, cv_file_id, published_at | CHECK salaires et postes ; index (status, moderation_status, created_at), (type, status, created_at), (city, status), (sector, status), (author_id, created_at) |
| post_skills | post_id, position, name | PK (post_id, position) |
| post_likes, favorites | user_id, post_id | PK composite ; index post_id |
| comments | post_id, author_id, body | index (post_id, created_at) |
| reports | post_id, reporter_id, reason, details, status, handled_by_id, handled_at | unique (post_id, reporter_id) ; index (status, created_at) |
| applications | post_id, applicant_id, message, cv_file_id, status | unique (post_id, applicant_id) ; index (applicant_id, created_at), status |
| application_events | application_id, status, note, changed_by_id | index application_id |
| notifications | user_id, type, title, body, route, actor_id, post_id, application_status, read_at | index (user_id, created_at), (user_id, read_at) |
| notification_preferences | user_id, type, enabled | PK composite |
| activity_events | category, type, user_id, actor_id, description | index created_at, (category, created_at) |
| reference_values | kind, label, position | unique (kind, label) |
| refresh_tokens | user_id, token_hash, expires_at, revoked_at, rotated | token_hash unique (SHA-256, jamais le jeton) |
| password_resets | user_id, code_hash, expires_at, sent_at, attempts | PK = user_id |
| push_subscriptions | id, user_id, endpoint, p256dh, auth, created_at | endpoint unique ; index user_id |

## Intégrité

Supprimer un compte ou une publication emporte ses dépendances (`ON DELETE CASCADE`). Les références de
traçabilité (auteur d'une action, modérateur, fichier) passent à `NULL`.

## Choix importants

- **Une seule table `posts`.** Les trois publications partagent le fil, la recherche, les favoris, les
  j'aime, les commentaires, les signalements et la modération. Trois tables auraient triplé ces relations.
  `type` distingue offre et demande ; `company_id` distingue offre d'entreprise et offre personnelle.
- **Cinq statuts séparés** : `users.status`, `companies.verification_status`, `posts.status`,
  `applications.status`, `posts.moderation_status`.
- **Profil personnel et entreprise séparés** du compte de connexion.
- **Compétences des annonces en table** (recherchées) ; compétences et certifications du profil en JSON
  (simplement affichées).
- **Pas de table de vérifications** : l'état courant est sur `companies`, l'historique dans le journal.
- **Secteur, ville et contrat en texte**, comme dans Flutter : retirer une valeur de la liste ne casse pas
  les anciennes annonces.
- **Aucun binaire dans MySQL** : fichiers sur disque, métadonnées dans `files`.
