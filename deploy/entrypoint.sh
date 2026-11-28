#!/bin/sh
# Start of the web container (Dockerfile ENTRYPOINT).
# With MIGRATE_ON_START=1 (docker-compose.yml) the database schema is brought
# up to date first; then the command runs — gunicorn unless another is given.
set -e

if [ "${MIGRATE_ON_START:-0}" = "1" ]; then
    python manage.py migrate --noinput
fi

exec "$@"
