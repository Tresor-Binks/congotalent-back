# Référence des endpoints

Préfixe : `/api/v1`. Authentification : `Authorization: Bearer <accessToken>`.
Erreurs : `{"error": {"code", "message", "fields"}}`. Listes : `?page=1&pageSize=20` (100 au plus) et réponse `{items, page, pageSize, total, pages}`.

Erreurs communes à toute route protégée : `401 not_authenticated / invalid_token`, `403 account_suspended`, `403 role_forbidden`. Validation : `422 validation_error`.

## Authentification

### `POST /auth/register/personal`
Inscription d'un particulier (compte actif immédiatement)

- Droits : Public
- Corps : `PersonalRegisterIn`
- Réponse : 201 `SessionOut`
- Erreurs : 409 email_taken, 422

### `POST /auth/register/company`
Inscription d'une entreprise (active et non vérifiée)

- Droits : Public
- Corps : `CompanyRegisterIn`
- Réponse : 201 `SessionOut`
- Erreurs : 409 email_taken, 422

### `POST /auth/email-available`
L'adresse est-elle libre ?

- Droits : Public
- Corps : `EmailIn`
- Réponse : 200 `AvailabilityOut`
- Erreurs : 422

### `POST /auth/login`
Connexion

- Droits : Public
- Corps : `LoginIn`
- Réponse : 200 `SessionOut`
- Erreurs : 401 invalid_credentials, 403 account_suspended, 429 too_many_attempts

### `POST /auth/refresh`
Renouveler les jetons (usage unique)

- Droits : Jeton de renouvellement
- Corps : `RefreshIn`
- Réponse : 200 `TokenOut`
- Erreurs : 401 invalid_refresh_token, 403 account_suspended

### `POST /auth/logout`
Révoquer le jeton de renouvellement

- Droits : Jeton de renouvellement
- Corps : `RefreshIn`
- Réponse : 204 `aucun contenu`

### `GET /auth/me`
Compte connecté

- Droits : Tout compte connecté
- Réponse : 200 `MeOut`

### `POST /auth/delete-account`
Supprimer définitivement son compte (mot de passe demandé)

- Droits : Connecté, hors administrateur
- Corps : `DeleteAccountIn`
- Réponse : 204 `aucun contenu`
- Erreurs : 400 wrong_password / admin_protected

### `POST /auth/password`
Changer le mot de passe (ferme les autres sessions)

- Droits : Tout compte connecté
- Corps : `PasswordChangeIn`
- Réponse : 200 `TokenOut`
- Erreurs : 400 wrong_password, 422

### `POST /auth/forgot-password`
Envoyer un code de réinitialisation par e-mail

- Droits : Public
- Corps : `EmailIn`
- Réponse : 204 `aucun contenu`
- Erreurs : 422, 503 email_unavailable

### `POST /auth/reset-password`
Choisir un nouveau mot de passe avec le code

- Droits : Public
- Corps : `ResetPasswordIn`
- Réponse : 204 `aucun contenu`
- Erreurs : 400 invalid_code, 422

## Profils personnels

### `PATCH /users/me`
Modifier son profil personnel et sa confidentialité

- Droits : Particulier
- Corps : `UserUpdateIn`
- Réponse : 200 `MeOut`
- Erreurs : 422

### `PUT /users/me/notification-preferences`
Activer ou couper des types de notifications

- Droits : Particulier ou entreprise
- Corps : `PreferencesIn`
- Réponse : 200 `MeOut`
- Erreurs : 422

### `GET /users/{user_id}`
Profil d'un particulier (selon sa confidentialité)

- Droits : Public (jeton facultatif)
- Paramètres : `user_id` (path, requis)
- Réponse : 200 `UserOut`
- Erreurs : 404

## Entreprises

### `GET /companies/me`
Son profil, son statut de vérification et ses justificatifs

- Droits : Entreprise
- Réponse : 200 `CompanyPrivateOut`

### `PATCH /companies/me`
Modifier son profil professionnel

- Droits : Entreprise
- Corps : `CompanyUpdateIn`
- Réponse : 200 `CompanyPrivateOut`
- Erreurs : 422

### `GET /companies/me/stats`
Tableau de bord recrutement

- Droits : Entreprise
- Paramètres : `period` (query)
- Réponse : 200 `CompanyStatsOut`
- Erreurs : 422

### `GET /companies/{company_id}`
Profil public d'une entreprise

- Droits : Public (jeton facultatif)
- Paramètres : `company_id` (path, requis)
- Réponse : 200 `CompanyOut`
- Erreurs : 404

## Fichiers

### `POST /files`
Envoyer une photo, un logo, une couverture, un CV ou un justificatif

- Droits : Connecté, types selon le rôle
- Corps : `Body_upload_api_v1_files_post` (multipart : `kind`, `file`)
- Réponse : 201 `FileOut`
- Erreurs : 403, 409 too_many_files, 413 file_too_large, 415 unsupported_file

### `GET /files/{file_id}`
Télécharger un fichier (droits vérifiés)

- Droits : Selon le fichier (voir plus bas)
- Paramètres : `file_id` (path, requis)
- Réponse : 200 `fichier`
- Erreurs : 404 (aussi si interdit)

### `DELETE /files/{file_id}`
Retirer un de ses fichiers

- Droits : Propriétaire
- Paramètres : `file_id` (path, requis)
- Réponse : 204 `aucun contenu`
- Erreurs : 404

## Publications

### `GET /posts`
Fil public : recherche et filtres

- Droits : Public (jeton facultatif)
- Paramètres : `q` (query), `type` (query), `kind` (query), `sector` (query), `city` (query), `location` (query), `contract` (query), `experience` (query), `salaryMin` (query), `salaryMax` (query), `maxAgeDays` (query), `companyId` (query), `authorId` (query), `sort` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_PostOut_`
- Erreurs : 422

### `POST /posts`
Publier une offre ou une demande (visible immédiatement)

- Droits : Particulier ou entreprise (demande : particulier seulement)
- Corps : `PostCreateIn`
- Réponse : 201 `PostOut`
- Erreurs : 403 role_forbidden, 404 CV, 422

### `GET /posts/mine`
Mes publications, tous statuts

- Droits : Particulier ou entreprise
- Paramètres : `status` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_PostOut_`

### `GET /posts/{post_id}`
Détail d'une publication

- Droits : Public (jeton facultatif)
- Paramètres : `post_id` (path, requis)
- Réponse : 200 `PostOut`
- Erreurs : 404

### `PUT /posts/{post_id}`
Modifier sa publication

- Droits : Auteur
- Paramètres : `post_id` (path, requis)
- Corps : `PostUpdateIn`
- Réponse : 200 `PostOut`
- Erreurs : 403 not_owner, 404, 422

### `DELETE /posts/{post_id}`
Supprimer sa publication

- Droits : Auteur
- Paramètres : `post_id` (path, requis)
- Réponse : 204 `aucun contenu`
- Erreurs : 403, 404

### `PATCH /posts/{post_id}/status`
Clôturer ou remettre en ligne

- Droits : Auteur
- Paramètres : `post_id` (path, requis)
- Corps : `PostStatusIn`
- Réponse : 200 `PostOut`
- Erreurs : 403, 404, 409 invalid_transition

### `POST /posts/{post_id}/view`
Compter une consultation

- Droits : Public (jeton facultatif)
- Paramètres : `post_id` (path, requis)
- Réponse : 204 `aucun contenu`
- Erreurs : 404

### `PUT /posts/{post_id}/like`
Aimer

- Droits : Particulier ou entreprise
- Paramètres : `post_id` (path, requis)
- Réponse : 200 `PostOut`
- Erreurs : 404

### `DELETE /posts/{post_id}/like`
Ne plus aimer

- Droits : Particulier ou entreprise
- Paramètres : `post_id` (path, requis)
- Réponse : 200 `PostOut`
- Erreurs : 404

### `PUT /posts/{post_id}/favorite`
Ajouter aux favoris (particuliers)

- Droits : Particulier
- Paramètres : `post_id` (path, requis)
- Réponse : 204 `aucun contenu`
- Erreurs : 404

### `DELETE /posts/{post_id}/favorite`
Retirer des favoris

- Droits : Particulier
- Paramètres : `post_id` (path, requis)
- Réponse : 204 `aucun contenu`

### `POST /posts/{post_id}/reports`
Signaler une publication

- Droits : Particulier ou entreprise
- Paramètres : `post_id` (path, requis)
- Corps : `ReportIn`
- Réponse : 201 `objet`
- Erreurs : 403 (sa propre annonce), 404, 409 already_reported, 422

### `GET /posts/{post_id}/comments`
Commentaires

- Droits : Public (jeton facultatif)
- Paramètres : `post_id` (path, requis), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_CommentOut_`
- Erreurs : 404

### `POST /posts/{post_id}/comments`
Commenter

- Droits : Particulier ou entreprise
- Paramètres : `post_id` (path, requis)
- Corps : `CommentIn`
- Réponse : 201 `CommentOut`
- Erreurs : 404, 422

### `DELETE /comments/{comment_id}`
Supprimer un commentaire

- Droits : Auteur ou administrateur
- Paramètres : `comment_id` (path, requis)
- Réponse : 204 `aucun contenu`
- Erreurs : 403, 404

## Candidatures

### `POST /posts/{post_id}/applications`
Postuler (transmis immédiatement au recruteur)

- Droits : Particulier
- Paramètres : `post_id` (path, requis)
- Corps : `ApplyIn`
- Réponse : 201 `ApplicationOut`
- Erreurs : 403 own_offer, 404, 409 offer_closed / deadline_passed / already_applied

### `GET /applications/mine`
Mes candidatures

- Droits : Particulier
- Paramètres : `status` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_ApplicationOut_`

### `GET /applications/received`
Candidatures reçues sur mes offres (entreprise ou particulier)

- Droits : Particulier ou entreprise (ses offres)
- Paramètres : `status` (query), `postId` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_ApplicationOut_`
- Erreurs : 403 not_owner, 404

### `GET /applications/{application_id}`
Détail

- Droits : Candidat, auteur de l’offre ou administrateur
- Paramètres : `application_id` (path, requis)
- Réponse : 200 `ApplicationOut`
- Erreurs : 404

### `PATCH /applications/{application_id}/status`
Traiter une candidature reçue

- Droits : Auteur de l’offre
- Paramètres : `application_id` (path, requis)
- Corps : `ApplicationStatusIn`
- Réponse : 200 `ApplicationOut`
- Erreurs : 403 not_owner, 404, 422

## Favoris

### `GET /favorites`
Mes favoris

- Droits : Particulier
- Paramètres : `page` (query), `pageSize` (query)
- Réponse : 200 `Page_PostOut_`

## Notifications

### `GET /notifications`
Mes notifications

- Droits : Tout compte connecté (les siennes)
- Paramètres : `unreadOnly` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_NotificationOut_`

### `GET /notifications/unread-count`
Nombre de notifications non lues

- Droits : Tout compte connecté
- Réponse : 200 `UnreadOut`

### `POST /notifications/read-all`
Tout marquer comme lu

- Droits : Tout compte connecté
- Réponse : 200 `UnreadOut`

### `POST /notifications/{notification_id}/read`
Marquer comme lue

- Droits : Destinataire
- Paramètres : `notification_id` (path, requis)
- Réponse : 200 `UnreadOut`
- Erreurs : 404

### `DELETE /notifications/{notification_id}`
Supprimer

- Droits : Destinataire
- Paramètres : `notification_id` (path, requis)
- Réponse : 204 `aucun contenu`
- Erreurs : 404

### `GET /push/public-key`
Clé publique nécessaire à l'abonnement aux notifications push

- Droits : Public
- Réponse : 200 `PushKeyOut`
- Erreurs : 503 push_unavailable

### `POST /devices`
Recevoir les notifications push sur cet appareil

- Droits : Connecté
- Corps : `DeviceIn`
- Réponse : 204 `aucun contenu`
- Erreurs : 422

### `POST /devices/remove`
Ne plus recevoir de notifications sur cet appareil

- Droits : Connecté
- Corps : `DeviceRemoveIn`
- Réponse : 204 `aucun contenu`
- Erreurs : 422

## Listes de référence

### `GET /reference`
Secteurs, villes, contrats et autres listes des formulaires

- Droits : Public
- Réponse : 200 `ReferenceOut`

## Application mobile

### `GET /sync`
Données visibles par le compte, au format de l'application Flutter

- Droits : Public (jeton facultatif) (données filtrées selon le rôle)
- Réponse : 200 `objet`
- Erreurs : 401

## Administration

### `GET /admin/users`
Comptes

- Droits : Administrateur
- Paramètres : `q` (query), `role` (query), `status` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_AdminUserOut_`

### `GET /admin/users/{user_id}`
Un compte

- Droits : Administrateur
- Paramètres : `user_id` (path, requis)
- Réponse : 200 `AdminUserOut`
- Erreurs : 404

### `DELETE /admin/users/{user_id}`
Supprimer définitivement un compte

- Droits : Administrateur
- Paramètres : `user_id` (path, requis)
- Réponse : 204 `aucun contenu`
- Erreurs : 404

### `POST /admin/users/{user_id}/suspend`
Suspendre un compte (motif obligatoire)

- Droits : Administrateur
- Paramètres : `user_id` (path, requis)
- Corps : `ReasonIn`
- Réponse : 200 `AdminUserOut`
- Erreurs : 403 admin_protected, 404, 409 already_suspended, 422

### `POST /admin/users/{user_id}/reactivate`
Réactiver

- Droits : Administrateur
- Paramètres : `user_id` (path, requis)
- Réponse : 200 `AdminUserOut`
- Erreurs : 403, 404, 409 already_active

### `GET /admin/companies`
Entreprises

- Droits : Administrateur
- Paramètres : `q` (query), `verification` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_CompanyPrivateOut_`

### `GET /admin/companies/{company_id}`
Dossier d'une entreprise

- Droits : Administrateur
- Paramètres : `company_id` (path, requis)
- Réponse : 200 `CompanyPrivateOut`
- Erreurs : 404

### `POST /admin/companies/{company_id}/verify`
Accorder le badge

- Droits : Administrateur
- Paramètres : `company_id` (path, requis)
- Réponse : 200 `CompanyPrivateOut`
- Erreurs : 404

### `POST /admin/companies/{company_id}/reject`
Refuser la vérification (le compte reste actif)

- Droits : Administrateur
- Paramètres : `company_id` (path, requis)
- Corps : `ReasonIn`
- Réponse : 200 `CompanyPrivateOut`
- Erreurs : 404

### `GET /admin/posts`
Toutes les publications

- Droits : Administrateur
- Paramètres : `q` (query), `type` (query), `kind` (query), `status` (query), `moderation` (query), `reported` (query), `authorId` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_PostOut_`

### `POST /admin/posts/{post_id}/hide`
Masquer (motif obligatoire)

- Droits : Administrateur
- Paramètres : `post_id` (path, requis)
- Corps : `ReasonIn`
- Réponse : 200 `PostOut`
- Erreurs : 404

### `POST /admin/posts/{post_id}/restore`
Rétablir

- Droits : Administrateur
- Paramètres : `post_id` (path, requis)
- Réponse : 200 `PostOut`
- Erreurs : 404, 409 not_hidden

### `POST /admin/posts/{post_id}/dismiss-reports`
Classer les signalements

- Droits : Administrateur
- Paramètres : `post_id` (path, requis)
- Réponse : 204 `aucun contenu`
- Erreurs : 404

### `DELETE /admin/posts/{post_id}`
Supprimer une publication

- Droits : Administrateur
- Paramètres : `post_id` (path, requis)
- Réponse : 204 `aucun contenu`
- Erreurs : 404

### `GET /admin/reports`
Signalements

- Droits : Administrateur
- Paramètres : `status` (query), `postId` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_ReportOut_`

### `GET /admin/applications`
Candidatures (lecture seule)

- Droits : Administrateur
- Paramètres : `status` (query), `applicantId` (query), `postId` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_ApplicationOut_`

### `GET /admin/stats`
Indicateurs et graphiques

- Droits : Administrateur
- Paramètres : `period` (query)
- Réponse : 200 `AdminStatsOut`

### `GET /admin/activity`
Journal d'activité

- Droits : Administrateur
- Paramètres : `category` (query), `userId` (query), `adminOnly` (query), `page` (query), `pageSize` (query)
- Réponse : 200 `Page_ActivityOut_`

### `PUT /admin/reference/{kind}`
Modifier la liste des secteurs, villes ou contrats

- Droits : Administrateur
- Paramètres : `kind` (path, requis)
- Corps : `ReferenceIn`
- Réponse : 200 `object`
- Erreurs : 404

## Supervision

### `GET /health`
Serveur et base joignables

- Droits : Public
- Réponse : 200 `objet`
- Erreurs : 503

## Accès aux fichiers

| Type | Lecture |
|---|---|
| photo, logo, cover | tout le monde |
| cv, attachment | propriétaire, administrateur, recruteur ayant reçu une candidature avec ce fichier ; membres connectés si joint à une demande publique |
| document, verification | propriétaire et administrateur |

## Schémas

Champs obligatoires marqués `*`.

- **AccountStatus** : `active`, `suspended`
- **ActivityOut** : `id`*: string, `at`*: string, `category`*: string, `type`*: string, `userId`*: string | null, `actorId`*: string | null, `description`*: string
- **AdminStatsOut** : `period`*: string, `users`*: object, `companies`*: object, `posts`*: object, `applications`*: object, `signupsOverTime`*: SeriesPoint[], `postsOverTime`*: SeriesPoint[], `applicationsOverTime`*: SeriesPoint[], `activityOverTime`*: SeriesPoint[], `usersByCity`*: SeriesPoint[], `offersBySector`*: SeriesPoint[]
- **AdminUserOut** : `id`*: string, `role`*: Role, `name`*: string, `firstName`*: string, `lastName`*: string, `email`*: string, `phone`*: string, `city`*: string, `headline`*: string, `status`*: AccountStatus, `suspensionReason`*: string, `companyId`*: string | null, `postsCount`*: integer, `applicationsCount`*: integer, `lastLoginAt`*: string | null, `createdAt`*: string
- **ApplicantOut** : `id`*: string, `name`*: string, `headline`*: string, `city`*: string, `photoUrl`*: string | null, `phone`*: string, `email`*: string
- **ApplicationOut** : `id`*: string, `postId`*: string, `applicantId`*: string, `post`*: PostRef, `applicant`*: ApplicantOut, `message`*: string, `cv`*: FileOut | null, `status`*: ApplicationStatus, `history`*: StatusEventOut[], `createdAt`*: string
- **ApplicationStatus** : `pending`, `review`, `interview`, `rejected`, `accepted`
- **ApplicationStatusIn** : `status`*: ApplicationStatus, `note`: string
- **ApplyIn** : `message`: string, `cvFileId`: integer | null
- **AuthorBrief** : `id`*: string, `role`*: Role, `name`*: string, `firstName`*: string, `photoUrl`*: string | null, `verified`*: boolean, `phone`: string | null
- **AvailabilityOut** : `available`*: boolean
- **CommentIn** : `text`*: string
- **CommentOut** : `id`*: string, `postId`*: string, `authorId`*: string, `authorName`*: string, `authorPhotoUrl`*: string | null, `text`*: string, `createdAt`*: string
- **CompanyBrief** : `id`*: string, `name`*: string, `verification`*: VerificationStatus, `logoUrl`*: string | null
- **CompanyOut** : `id`*: string, `ownerId`*: string, `name`*: string, `legalName`*: string, `email`*: string, `phone`*: string, `sector`*: string, `city`*: string, `address`*: string, `legalForm`*: string, `description`*: string, `presentation`*: string, `missions`*: string, `size`*: string, `website`*: string, `socials`*: string, `logoUrl`*: string | null, `coverUrl`*: string | null, `verification`*: VerificationStatus, `isActive`*: boolean, `activeOffers`: integer, `createdAt`*: string
- **CompanyPrivateOut** : `id`*: string, `ownerId`*: string, `name`*: string, `legalName`*: string, `email`*: string, `phone`*: string, `sector`*: string, `city`*: string, `address`*: string, `legalForm`*: string, `description`*: string, `presentation`*: string, `missions`*: string, `size`*: string, `website`*: string, `socials`*: string, `logoUrl`*: string | null, `coverUrl`*: string | null, `verification`*: VerificationStatus, `isActive`*: boolean, `activeOffers`: integer, `createdAt`*: string, `rccm`*: string, `niu`*: string, `representative`*: string, `representativeRole`*: string, `rejectionReason`*: string, `suspensionReason`*: string, `documents`*: FileOut[]
- **CompanyRegisterIn** : `name`*: string, `legalName`*: string, `email`*: string, `phone`*: string, `sector`*: string, `city`*: string, `address`*: string, `legalForm`*: string, `rccm`*: string, `niu`: string, `representative`*: string, `representativeRole`*: string, `description`*: string, `presentation`: string, `missions`: string, `size`: string, `website`: string, `socials`: string, `password`*: string
- **CompanyStatsOut** : `period`*: string, `offers`*: object, `applications`*: object, `applicationsOverTime`*: SeriesPoint[], `applicationsPerOffer`*: SeriesPoint[], `viewsPerOffer`*: SeriesPoint[]
- **CompanyUpdateIn** : `name`: string | null, `legalName`: string | null, `email`: string | null, `phone`: string | null, `sector`: string | null, `city`: string | null, `address`: string | null, `legalForm`: string | null, `rccm`: string | null, `niu`: string | null, `representative`: string | null, `representativeRole`: string | null, `description`: string | null, `presentation`: string | null, `missions`: string | null, `size`: string | null, `website`: string | null, `socials`: string | null
- **DeleteAccountIn** : `password`*: string
- **DeviceIn** : `endpoint`*: string, `p256Dh`*: string, `auth`*: string
- **DeviceRemoveIn** : `endpoint`*: string
- **EmailIn** : `email`*: string
- **EntryIO** : `title`*: string, `place`: string, `period`: string, `details`: string
- **FileKind** : `photo`, `logo`, `cover`, `cv`, `attachment`, `document`, `verification`
- **FileOut** : `id`*: string, `kind`*: FileKind, `name`*: string, `size`*: integer, `contentType`*: string, `url`*: string, `createdAt`*: string
- **Gender** : `male`, `female`
- **LoginIn** : `email`*: string, `password`*: string
- **MeOut** : `id`*: string, `role`*: Role, `firstName`*: string, `lastName`*: string, `email`*: string, `phone`*: string, `city`*: string, `status`*: AccountStatus, `gender`: Gender | null, `headline`: string, `bio`: string, `skills`: string[], `certifications`: string[], `experiences`: EntryIO[], `educations`: EntryIO[], `photoUrl`: string | null, `cv`: FileOut | null, `phonePublic`: boolean, `emailPublic`: boolean, `profileSearchable`: boolean, `verified`: boolean, `company`: CompanyPrivateOut | null, `notificationPrefs`*: object, `createdAt`*: string
- **ModerationStatus** : `visible`, `hidden`
- **NotificationOut** : `id`*: string, `userId`*: string, `role`*: Role, `type`*: NotificationType, `category`*: string, `title`*: string, `body`*: string, `route`*: string | null, `actorId`*: string | null, `actorName`*: string | null, `actorPhotoUrl`*: string | null, `actorCompanyId`*: string | null, `postId`*: string | null, `status`*: ApplicationStatus | null, `read`*: boolean, `createdAt`*: string
- **NotificationType** : `application`, `status`, `interaction`, `comment`, `info`, `offer`, `verification`, `moderation`, `admin`
- **Page_ActivityOut_** : `items`*: ActivityOut[], `page`*: integer, `pageSize`*: integer, `total`*: integer, `pages`*: integer
- **Page_AdminUserOut_** : `items`*: AdminUserOut[], `page`*: integer, `pageSize`*: integer, `total`*: integer, `pages`*: integer
- **Page_ApplicationOut_** : `items`*: ApplicationOut[], `page`*: integer, `pageSize`*: integer, `total`*: integer, `pages`*: integer
- **Page_CommentOut_** : `items`*: CommentOut[], `page`*: integer, `pageSize`*: integer, `total`*: integer, `pages`*: integer
- **Page_CompanyPrivateOut_** : `items`*: CompanyPrivateOut[], `page`*: integer, `pageSize`*: integer, `total`*: integer, `pages`*: integer
- **Page_NotificationOut_** : `items`*: NotificationOut[], `page`*: integer, `pageSize`*: integer, `total`*: integer, `pages`*: integer
- **Page_PostOut_** : `items`*: PostOut[], `page`*: integer, `pageSize`*: integer, `total`*: integer, `pages`*: integer
- **Page_ReportOut_** : `items`*: ReportOut[], `page`*: integer, `pageSize`*: integer, `total`*: integer, `pages`*: integer
- **PasswordChangeIn** : `currentPassword`*: string, `newPassword`*: string
- **PersonalRegisterIn** : `firstName`*: string, `lastName`*: string, `email`*: string, `phone`*: string, `city`*: string, `gender`*: Gender, `password`*: string
- **PostCreateIn** : `title`*: string, `description`: string, `sector`*: string, `city`*: string, `location`: string, `contract`*: string, `experience`*: string, `salaryMin`: integer | null, `salaryMax`: integer | null, `skills`: string[], `qualifications`: string, `responsibilities`: string, `benefits`: string, `contact`: string, `deadline`: string | null, `positions`: integer, `studyLevel`: string, `background`: string, `education`: string, `mobility`: string, `availability`: string, `cvFileId`: integer | null, `type`*: PostType, `draft`: boolean
- **PostOut** : `id`*: string, `type`*: PostType, `kind`*: string, `authorId`*: string, `companyId`*: string | null, `employerName`*: string, `authorName`*: string, `author`*: AuthorBrief, `company`*: CompanyBrief | null, `title`*: string, `description`*: string, `sector`*: string, `city`*: string, `location`*: string, `contract`*: string, `experience`*: string, `salaryMin`*: integer | null, `salaryMax`*: integer | null, `skills`*: string[], `qualifications`*: string, `responsibilities`*: string, `benefits`*: string, `contact`*: string, `deadline`*: string | null, `positions`*: integer, `studyLevel`*: string, `background`*: string, `education`*: string, `mobility`*: string, `availability`*: string, `cv`*: FileOut | null, `views`*: integer, `status`*: string, `publicationStatus`*: PostStatus, `moderationStatus`*: ModerationStatus, `moderationReason`*: string, `likesCount`*: integer, `commentsCount`*: integer, `applicationsCount`*: integer | null, `liked`*: boolean, `favorite`*: boolean, `applied`*: boolean, `createdAt`*: string, `updatedAt`*: string
- **PostRef** : `id`*: string, `title`*: string, `employerName`*: string, `authorId`*: string, `city`*: string, `contract`*: string, `status`*: string
- **PostStatus** : `draft`, `active`, `closed`
- **PostStatusIn** : `status`*: string
- **PostType** : `offer`, `request`
- **PostUpdateIn** : `title`*: string, `description`: string, `sector`*: string, `city`*: string, `location`: string, `contract`*: string, `experience`*: string, `salaryMin`: integer | null, `salaryMax`: integer | null, `skills`: string[], `qualifications`: string, `responsibilities`: string, `benefits`: string, `contact`: string, `deadline`: string | null, `positions`: integer, `studyLevel`: string, `background`: string, `education`: string, `mobility`: string, `availability`: string, `cvFileId`: integer | null, `publish`: boolean
- **PreferencesIn** : `preferences`*: object
- **PushKeyOut** : `publicKey`*: string
- **ReasonIn** : `reason`*: string
- **ReferenceIn** : `values`*: string[]
- **ReferenceKind** : `sector`, `city`, `contract`
- **ReferenceOut** : `sectors`*: string[], `cities`*: string[], `contracts`*: string[], `experienceLevels`*: string[], `availabilities`*: string[], `companySizes`*: string[], `legalForms`*: string[], `studyLevels`*: string[], `reportReasons`*: string[]
- **RefreshIn** : `refreshToken`*: string
- **ReportIn** : `reason`*: string, `details`: string
- **ReportOut** : `id`*: string, `postId`*: string, `postTitle`*: string, `postStatus`*: string, `reporterId`*: string, `reporterName`*: string, `reason`*: string, `details`*: string, `status`*: ReportStatus, `createdAt`*: string
- **ReportStatus** : `open`, `dismissed`
- **ResetPasswordIn** : `email`*: string, `code`*: string, `password`*: string
- **Role** : `personal`, `company`, `admin`
- **SeriesPoint** : `label`*: string, `value`*: integer
- **SessionOut** : `accessToken`*: string, `refreshToken`*: string, `tokenType`: string, `expiresIn`*: integer, `user`*: MeOut
- **StatusEventOut** : `status`*: ApplicationStatus, `at`*: string, `note`*: string
- **TokenOut** : `accessToken`*: string, `refreshToken`*: string, `tokenType`: string, `expiresIn`*: integer
- **UnreadOut** : `unread`*: integer
- **UserOut** : `id`*: string, `role`*: Role, `firstName`*: string, `lastName`*: string, `city`*: string, `gender`: Gender | null, `headline`*: string, `bio`*: string, `skills`*: string[], `certifications`*: string[], `experiences`*: EntryIO[], `educations`*: EntryIO[], `photoUrl`*: string | null, `verified`*: boolean, `phone`*: string | null, `email`*: string | null, `careerVisible`*: boolean, `createdAt`*: string
- **UserUpdateIn** : `gender`: Gender | null, `firstName`: string | null, `lastName`: string | null, `phone`: string | null, `city`: string | null, `headline`: string | null, `bio`: string | null, `skills`: string[] | null, `certifications`: string[] | null, `experiences`: EntryIO[] | null, `educations`: EntryIO[] | null, `phonePublic`: boolean | null, `emailPublic`: boolean | null, `profileSearchable`: boolean | null
- **VerificationStatus** : `unverified`, `verified`, `rejected`
