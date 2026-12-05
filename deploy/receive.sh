#!/bin/bash
set -euo pipefail
cd /opt/wish

IFS= read -r digest
IFS= read -r actor
IFS= read -r token
[[ "$digest" =~ ^sha256:[0-9a-f]{64}$ && "$actor" =~ ^[a-zA-Z0-9_-]+(\[bot\])?$ && -n "$token" ]]

exec 9>.update.lock
flock 9
umask 077
export DOCKER_CONFIG
DOCKER_CONFIG=$(mktemp -d)
temporary_backup=''
trap 'rm -rf -- "$DOCKER_CONFIG"; if [[ -n "$temporary_backup" ]]; then rm -f -- "$temporary_backup"; fi' EXIT

printf '%s\n' "$token" | docker login ghcr.io --username "$actor" --password-stdin
unset token
image="ghcr.io/jakobdo/wish-web@$digest"
docker pull "$image"

# These commands share the existing project and named database volume.
previous=$(docker compose ps --quiet web)
if [[ -n "$previous" ]]; then
  [[ "$(docker inspect --format '{{.State.Health.Status}}' "$previous")" == healthy ]]
  docker tag "$(docker inspect --format '{{.Image}}' "$previous")" wish-web:rollback

  mkdir -p backups
  temporary_backup=$(mktemp backups/.wish-XXXXXXXX)
  docker compose exec -T db sh -ec 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$temporary_backup"
  docker compose exec -T db pg_restore --list < "$temporary_backup" > /dev/null
  mv -- "$temporary_backup" "backups/wish-$(date -u +%Y%m%dT%H%M%SZ)-${temporary_backup##*-}.dump"
  temporary_backup=''
fi

if WISH_IMAGE="$image" docker compose up -d --no-build --pull never --wait --wait-timeout 120 web \
    && docker compose exec -T web python /app/deploy/smoke.py; then
  docker tag "$image" wish-web:latest
else
  docker compose logs --tail 60 web >&2
  if [[ -n "$previous" ]]; then
    echo 'Udgivelsen fejlede. Genskaber den forrige webcontainer.' >&2
    WISH_IMAGE=wish-web:rollback docker compose up -d --no-deps --no-build --pull never --wait --wait-timeout 120 web
  else
    docker compose rm --stop --force web
  fi
  exit 1
fi
