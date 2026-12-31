#!/bin/sh
# Sauvegarde de la base et des fichiers envoyés. À lancer depuis deploy/, chaque jour.
set -eu
dir=${1:-./sauvegardes}
day=$(date +%F)
mkdir -p "$dir"
docker compose exec -T db sh -c 'exec mysqldump --single-transaction --no-tablespaces -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' > "$dir/base-$day.sql"
docker compose exec -T api tar -C /data -cz . > "$dir/fichiers-$day.tar.gz"
echo "Sauvegarde écrite dans $dir"
