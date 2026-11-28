#!/usr/bin/env bash
# Pull the latest code and restart. Run on the server as the "shop" user:
#   sudo -u shop bash /srv/michael_angel/app/deploy/deploy.sh
set -euo pipefail
ROOT=/srv/michael_angel
cd "$ROOT/app"

git pull --ff-only
"$ROOT/venv/bin/pip" install -q -r requirements.txt
"$ROOT/venv/bin/python" manage.py migrate --noinput
"$ROOT/venv/bin/python" manage.py collectstatic --noinput
"$ROOT/venv/bin/python" manage.py check --deploy --fail-level ERROR

sudo /bin/systemctl restart michael_angel 2>/dev/null || echo ">>> Restart the service as root: systemctl restart michael_angel"
