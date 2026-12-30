#!/usr/bin/env bash
# Starts the newest CISO Assistant in Docker, runs test/live.py on the given folder and stops it.
set -euo pipefail
cd "$(dirname "$0")/.."

dist=${1:?Give the folder with the YAML files}
image=ghcr.io/intuitem/ciso-assistant-community/backend:latest
email=test@example.com
password=$(openssl rand -hex 16)

docker pull --quiet "$image"
# The image expects a mount for its database and its secret key.
container=$(docker run --detach --publish 127.0.0.1::8000 --tmpfs /code/db \
  --env DJANGO_SUPERUSER_EMAIL="$email" --env DJANGO_SUPERUSER_PASSWORD="$password" "$image")
trap 'docker rm --force --volumes "$container" >/dev/null' EXIT
url=http://$(docker port "$container" 8000)

for _ in $(seq 120); do
  status=$(curl --silent --max-time 5 --output /dev/null --write-out '%{http_code}' "$url/api/health/" || true)
  case $status in
    200)
      uv run test/live.py "$dist" --url "$url" --email "$email" --password "$password"
      exit
      ;;
    5??) break ;;
  esac
  sleep 5
done
docker logs --tail 50 "$container"
echo "CISO Assistant did not start. Its health check answered $status." >&2
exit 1
