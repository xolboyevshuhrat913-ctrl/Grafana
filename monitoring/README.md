# ARCH DESIGN monitoring (server 165.232.171.245)

Prometheus + Grafana + node_exporter + blackbox + cAdvisor + postgres_exporter.
Hammasi faqat 127.0.0.1 da ochiladi (tashqaridan ko'rinmaydi, UFW'ga tegilmaydi).

## O'rnatish
```bash
scp -r monitoring ubuntu@165.232.171.245:~/
ssh ubuntu@165.232.171.245
cd ~/monitoring && bash install.sh     # 1-marta .env yaratadi
nano .env                              # parollarni o'zgartiring
bash install.sh                        # qayta ishga tushiring
```

## Ochish
```bash
ssh -L 3030:127.0.0.1:3030 ubuntu@165.232.171.245
```
Brauzerda http://localhost:3030 -> "ARCH DESIGN — Server va servislar" dashboard bosh sahifa bo'lib ochiladi.

## Dashboard nimalarni ko'rsatadi
1. Umumiy holat: asosiy sayt, admin panel, backend API, PostgreSQL, MinIO, server uptime
2. Sayt/admin/API: javob vaqti, HTTP status, SSL muddati, 24 soatlik uptime %
3. PM2: backend va arch-frontend holati, restartlar, RAM/CPU
4. Server: CPU, RAM, disk, swap, load, tarmoq, disk I/O
5. Tizim servislari: nginx, postgresql, docker, ssh, fail2ban, ufw
6. PostgreSQL: ulanishlar, hajm, so'rovlar, cache hit
7. Docker: konteynerlar CPU/RAM (minio)

## Eslatmalar
- Backend "/" da 404 qaytaradi, shuning uchun `http_api` moduli 404 ni ham "ishlayapti" deb hisoblaydi.
  Backendda /health bo'lsa, prometheus.yml dagi api_probe targetini shunga almashtiring.
- Tashqi probe serverning o'zidan domen orqali ketadi (DNS + nginx + SSL to'liq tekshiriladi).
- PM2 jarayon nomlari PM2'dagi nom bilan chiqadi (`pm2 ls`).
- Dashboardni o'zgartirish: `python3 scripts/gen_dashboard.py > grafana/dashboards/arch-design.json`
- Telegram ogohlantirish kerak bo'lsa, alerts.yml tayyor, Alertmanager yoki Grafana contact point qo'shish mumkin.

## Loglar va Docker (Loki + Alloy)
Alloy quyidagilarni o'qib Loki'ga yuboradi (14 kun saqlanadi):
- Nginx access/error: /var/log/nginx/*access*.log, *error*.log
- PM2 (backend, arch-frontend): /home/ubuntu/.pm2/logs
- PostgreSQL: /var/log/postgresql/*.log
- SSH/sudo va systemd: journal
- Docker konteynerlar (minio va boshqalar): docker.sock orqali

Dashboard pastki qismida "Docker konteynerlar" va "Loglar" bo'limlari bor.
Agar Nginx loglari boshqa joyda bo'lsa, alloy/config.alloy dagi yo'lni o'zgartiring.
Loglarni qidirish: Grafana -> Explore -> Loki, masalan {job="pm2"} |= "error".

## Ogohlantirishlar (Alertmanager -> Telegram)
`.env` ga TELEGRAM_BOT_TOKEN va TELEGRAM_CHAT_ID yozing (bot guruhga qo'shilgan bo'lishi kerak).
Chat ID topish: guruhga bot qo'shib, xabar yozing, so'ng
`curl -s https://api.telegram.org/bot<TOKEN>/getUpdates` natijasida `"chat":{"id":-100...}`.

Xabar keladigan holatlar (muammo chiqqanda va hal bo'lganda):
- Sayt/admin/API ochilmasa, 5xx bersa, sekin bo'lsa; SSL 14 kundan kam qolsa
- PM2 jarayon to'xtasa yoki qayta ishga tushsa (deploy/qulash)
- Docker konteyner yo'q bo'lsa yoki qayta ishga tushsa, RAM ko'p yesa
- Server qayta yuklansa; CPU/RAM/disk yuqori; nginx/postgres/docker servislari to'xtasa
- Nginx 5xx ko'paysa, backend/PostgreSQL loglarida xato ko'payib ketsa
- SSH brute-force; SSH kirish va sudo ishlatilishi (info darajasida)
- Monitoring komponentlari o'zi to'xtasa
- Har kuni 1 marta "Monitoring tirik" (Watchdog) xabari

Qoidalar: prometheus/alerts.yml va loki/rules/rules.yml. O'zgartirgach: `docker compose restart prometheus loki`.
