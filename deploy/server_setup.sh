#!/usr/bin/env bash
# One-time setup of a fresh Ubuntu 24.04 VPS (Django 6 needs Python 3.12+). Run as root:
#   bash server_setup.sh example.com
set -euo pipefail

DOMAIN="${1:?usage: server_setup.sh <domain>}"
REPO="https://github.com/avvaan/michael_angel.git"
ROOT=/srv/michael_angel
DB_PASS="$(openssl rand -hex 16)"

apt-get update
apt-get install -y python3-venv python3-dev build-essential git nginx postgresql certbot python3-certbot-nginx

id shop &>/dev/null || adduser --system --group --home "$ROOT" shop
usermod -aG www-data shop
mkdir -p "$ROOT/media"

sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='michael_angel'" | grep -q 1 || \
  sudo -u postgres psql -c "CREATE USER michael_angel WITH PASSWORD '$DB_PASS';"
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='michael_angel'" | grep -q 1 || \
  sudo -u postgres createdb -O michael_angel michael_angel

[ -d "$ROOT/app/.git" ] || git clone "$REPO" "$ROOT/app"
python3 -m venv "$ROOT/venv"
"$ROOT/venv/bin/pip" install -q --upgrade pip
"$ROOT/venv/bin/pip" install -q -r "$ROOT/app/requirements.txt"

if [ ! -f "$ROOT/app/.env" ]; then
  cp "$ROOT/app/.env.example" "$ROOT/app/.env"
  sed -i "s|^SECRET_KEY=.*|SECRET_KEY=$(openssl rand -hex 32)|" "$ROOT/app/.env"
  sed -i "s|^ALLOWED_HOSTS=.*|ALLOWED_HOSTS=$DOMAIN,www.$DOMAIN|" "$ROOT/app/.env"
  sed -i "s|^CSRF_TRUSTED_ORIGINS=.*|CSRF_TRUSTED_ORIGINS=https://$DOMAIN,https://www.$DOMAIN|" "$ROOT/app/.env"
  sed -i "s|^DATABASE_URL=.*|DATABASE_URL=postgres://michael_angel:$DB_PASS@127.0.0.1:5432/michael_angel|" "$ROOT/app/.env"
  echo ">>> Created $ROOT/app/.env — fill in Stripe keys and EMAIL_URL there."
fi
chown -R shop:www-data "$ROOT"
chmod 640 "$ROOT/app/.env"

sed "s/example.com/$DOMAIN/g" "$ROOT/app/deploy/nginx.conf" > /etc/nginx/sites-available/michael_angel
ln -sf /etc/nginx/sites-available/michael_angel /etc/nginx/sites-enabled/michael_angel
rm -f /etc/nginx/sites-enabled/default
cp "$ROOT/app/deploy/michael_angel.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable michael_angel
echo "shop ALL=(root) NOPASSWD: /bin/systemctl restart michael_angel" > /etc/sudoers.d/michael_angel
chmod 440 /etc/sudoers.d/michael_angel

sudo -u shop bash "$ROOT/app/deploy/deploy.sh"
nginx -t && systemctl reload nginx

echo ">>> Done. Point DNS for $DOMAIN to this server, then run:"
echo "    certbot --nginx -d $DOMAIN -d www.$DOMAIN"
echo "    sudo -u shop $ROOT/venv/bin/python $ROOT/app/manage.py createsuperuser"
