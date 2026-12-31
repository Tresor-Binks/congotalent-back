# Mise en ligne

Ces fichiers Docker n'ont **pas** été exécutés pendant la préparation (aucun
démon Docker disponible) : faites un premier essai avant d'ouvrir au public.

Il faut un serveur Linux avec Docker, et un nom de domaine qui pointe dessus
(ports 80 et 443 ouverts).

```sh
cd deploy
cp .env.example .env        # puis remplir chaque ligne
mkdir -p web                # y déposer le contenu de build/web du front-end
docker compose up -d --build
docker compose exec api python -m app.cli create-admin
curl https://VOTRE-DOMAINE/health     # {"status":"ok"}
```

Ensuite, effacez `ADMIN_PASSWORD` du fichier `.env` puis `docker compose up -d`.

- **Migration depuis une version précédente** : les données sont conservées.
- **Notifications push** (gratuit, sans compte tiers) : affichez une clé avec
  `docker compose run --rm --no-deps api python -m app.cli vapid-key`, copiez la ligne dans `.env`
  puis `docker compose up -d`.
- **Mot de passe oublié** : renseignez les lignes `SMTP_*` et `MAIL_FROM` de `.env`. Sans serveur d'e-mail :
  `docker compose exec api python -m app.cli reset-password adresse@exemple.cg`
- **Sauvegardes** : `sh backup.sh`, à programmer chaque jour (cron) et à copier hors du serveur.
- **Mise à jour** : remplacer le code puis `docker compose up -d --build` (les migrations s'appliquent seules).

## La version web (PWA)

1. Sur votre PC, dans le front-end : laissez `API_URL` vide dans `.env` puis `dart tool/build.dart web`.
2. Copiez le **contenu** de `build/web` dans `deploy/web` sur le serveur, par exemple :
   `scp -r build/web/* UTILISATEUR@ADRESSE_DU_VPS:/chemin/vers/deploy/web/`
3. Ouvrez `https://VOTRE-DOMAINE`. Application et API partagent le même domaine : aucun réglage CORS.

L'installation et les notifications exigent HTTPS (géré ici par Caddy).
Si un autre serveur web occupe déjà les ports 80 et 443 du VPS, arrêtez-le ou servez
`build/web` avec lui en renvoyant `/api/`, `/health` et `/legal/` vers l'API.

Sans Docker : voir `../README.md`.
