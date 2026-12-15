#!/usr/bin/env bash
# Serverda (ubuntu@myserver) ishga tushiring: bash install.sh
set -euo pipefail
cd "$(dirname "$0")"

[ -f .env ] || { cp .env.example .env; echo ">> .env yaratildi. Parollarni o'zgartirib, install.sh ni qayta ishga tushiring."; exit 0; }
set -a; . ./.env; set +a

if [ -z "${TELEGRAM_BOT_TOKEN:-}" ] || [ "$TELEGRAM_BOT_TOKEN" = "CHANGE_ME" ] || [ -z "${TELEGRAM_CHAT_ID:-}" ]; then
  echo ">> .env ichida TELEGRAM_BOT_TOKEN va TELEGRAM_CHAT_ID ni to'ldiring (.env.example ga qarang), keyin qayta ishga tushiring."
  exit 1
fi

# 0) Alertmanager konfiguratsiyasi (token alohida faylda, chat_id shablondan)
command -v envsubst >/dev/null || sudo apt-get install -y gettext-base
envsubst '${TELEGRAM_CHAT_ID}' < alertmanager/alertmanager.yml.tmpl > alertmanager/alertmanager.yml
printf '%s' "$TELEGRAM_BOT_TOKEN" > alertmanager/telegram_token
sudo chown 65534:65534 alertmanager/telegram_token alertmanager/alertmanager.yml
sudo chmod 600 alertmanager/telegram_token

# 1) PostgreSQL: faqat o'qish huquqli monitoring foydalanuvchisi
sudo -u postgres psql -v ON_ERROR_STOP=1 <<SQL
DO \$\$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='${PG_USER}') THEN
    CREATE ROLE ${PG_USER} LOGIN PASSWORD '${PG_PASSWORD}';
  END IF;
END \$\$;
GRANT pg_monitor TO ${PG_USER};
SQL

# 2) PM2 metrikalari (textfile collector)
sudo mkdir -p /var/lib/node_exporter/textfile
sudo chown "$USER":"$USER" /var/lib/node_exporter/textfile
sudo install -m 755 scripts/pm2_metrics.sh /usr/local/bin/pm2_metrics.sh
( crontab -l 2>/dev/null | grep -v pm2_metrics.sh; echo "* * * * * /usr/local/bin/pm2_metrics.sh" ) | crontab -
/usr/local/bin/pm2_metrics.sh || echo "PM2 skripti xato berdi: pm2 o'rnatilganini tekshiring"

# 3) Stack
docker compose up -d
docker compose ps
echo
echo "Telegram test: 1-2 daqiqada guruhga \"Monitoring tirik\" xabari keladi."
echo "Grafana: ssh -L 3030:127.0.0.1:3030 ubuntu@165.232.171.245  ->  http://localhost:3030"
