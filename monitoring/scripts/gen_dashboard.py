#!/usr/bin/env python3
"""Grafana dashboard JSON generatori: python3 gen_dashboard.py > ../grafana/dashboards/arch-design.json"""
import json, sys

DS = {"type": "prometheus", "uid": "prom"}
panels = []
_id = [0]


def nid():
    _id[0] += 1
    return _id[0]


def tg(exprs):
    out = []
    for i, (e, l) in enumerate(exprs):
        out.append({"datasource": DS, "expr": e, "legendFormat": l, "refId": chr(65 + i)})
    return out


def row(title, y):
    panels.append({"id": nid(), "type": "row", "title": title, "collapsed": False,
                   "gridPos": {"h": 1, "w": 24, "x": 0, "y": y}})


def status(title, expr, x, y, w=4, h=4):
    panels.append({
        "id": nid(), "type": "stat", "title": title, "datasource": DS,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "targets": tg([(expr, "")]),
        "options": {"colorMode": "background", "graphMode": "none", "textMode": "value",
                    "reduceOptions": {"calcs": ["lastNotNull"]}},
        "fieldConfig": {"defaults": {
            "mappings": [{"type": "value", "options": {
                "0": {"text": "DOWN", "color": "red"},
                "1": {"text": "ISHLAYAPTI", "color": "green"}}}],
            "thresholds": {"mode": "absolute", "steps": [{"color": "red", "value": None}, {"color": "green", "value": 1}]},
        }, "overrides": []}})


def gauge(title, expr, x, y, w=4, h=5, unit="percent"):
    panels.append({
        "id": nid(), "type": "gauge", "title": title, "datasource": DS,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "targets": tg([(expr, "")]),
        "options": {"reduceOptions": {"calcs": ["lastNotNull"]}, "showThresholdMarkers": True},
        "fieldConfig": {"defaults": {"unit": unit, "min": 0, "max": 100, "thresholds": {"mode": "absolute", "steps": [
            {"color": "green", "value": None}, {"color": "orange", "value": 70}, {"color": "red", "value": 90}]}}, "overrides": []}})


def stat(title, expr, x, y, w=4, h=4, unit="short", legend=""):
    panels.append({
        "id": nid(), "type": "stat", "title": title, "datasource": DS,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "targets": tg([(expr, legend)]),
        "options": {"colorMode": "value", "graphMode": "area", "reduceOptions": {"calcs": ["lastNotNull"]}},
        "fieldConfig": {"defaults": {"unit": unit}, "overrides": []}})


def ts(title, exprs, x, y, w=12, h=8, unit="short"):
    panels.append({
        "id": nid(), "type": "timeseries", "title": title, "datasource": DS,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "targets": tg(exprs),
        "options": {"legend": {"displayMode": "table", "placement": "bottom", "calcs": ["lastNotNull", "max"]},
                    "tooltip": {"mode": "multi"}},
        "fieldConfig": {"defaults": {"unit": unit, "custom": {"fillOpacity": 12, "lineWidth": 2}}, "overrides": []}})


def table(title, exprs, x, y, w=24, h=8, unit="short"):
    panels.append({
        "id": nid(), "type": "table", "title": title, "datasource": DS,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "targets": [dict(t, format="table", instant=True) for t in tg(exprs)],
        "transformations": [{"id": "merge"}],
        "fieldConfig": {"defaults": {"unit": unit}, "overrides": []}})


# ---------------- 1. Umumiy holat ----------------
row("Umumiy holat", 0)
status("Asosiy sayt", 'probe_success{instance="https://archdesigin.rabola.uz/uz"}', 0, 1)
status("Admin panel", 'probe_success{instance="https://admin.archdesigin.rabola.uz"}', 4, 1)
status("Backend API", 'probe_success{instance="https://api.archdesigin.rabola.uz"}', 8, 1)
status("PostgreSQL", 'probe_success{job="tcp_probe"}', 12, 1)
status("MinIO", 'probe_success{kind="minio"}', 16, 1)
stat("Server uptime", "time() - node_boot_time_seconds", 20, 1, unit="s")

# ---------------- 2. Sayt, admin, API ----------------
row("Sayt, admin panel va backend (tashqaridan o'lchov)", 5)
ts("Javob vaqti", [('probe_duration_seconds{job=~"web_probe|api_probe"}', "{{instance}}")], 0, 6, unit="s")
ts("HTTP status kodi", [('probe_http_status_code{job=~"web_probe|api_probe"}', "{{instance}}")], 12, 6)
panels.append({
    "id": nid(), "type": "table", "title": "SSL sertifikat muddati", "datasource": DS,
    "gridPos": {"h": 6, "w": 12, "x": 0, "y": 14},
    "targets": [{"datasource": DS, "format": "table", "instant": True, "refId": "A",
                 "expr": '(probe_ssl_earliest_cert_expiry{job=~"web_probe|api_probe"} - time()) / 86400'}],
    "transformations": [{"id": "organize", "options": {"excludeByName": {"Time": True, "__name__": True, "job": True}, "renameByName": {"Value": "Qolgan kun"}}}],
    "fieldConfig": {"defaults": {"unit": "d", "thresholds": {"mode": "absolute", "steps": [
        {"color": "red", "value": None}, {"color": "orange", "value": 7}, {"color": "green", "value": 21}]},
        "custom": {"cellOptions": {"type": "color-background"}}}, "overrides": []}})
ts("Ishlash foizi (uptime, 24 soat)", [('avg_over_time(probe_success{job=~"web_probe|api_probe"}[24h]) * 100', "{{instance}}")], 12, 14, h=6, unit="percent")

# ---------------- 3. PM2 ----------------
row("Backend va frontend jarayonlari (PM2)", 20)
status("PM2 holati", 'pm2_process_up', 0, 21, w=6)
panels[-1]["options"]["textMode"] = "value_and_name"
panels[-1]["targets"] = tg([("pm2_process_up", "{{name}}")])
stat("Qayta ishga tushishlar", "pm2_process_restarts_total", 6, 21, w=6, legend="{{name}}")
stat("Jarayon uptime", "pm2_process_uptime_seconds", 12, 21, w=6, unit="s", legend="{{name}}")
stat("Jarayon RAM", "pm2_process_memory_bytes", 18, 21, w=6, unit="bytes", legend="{{name}}")
ts("PM2 CPU", [("pm2_process_cpu_percent", "{{name}}")], 0, 25, unit="percent")
ts("PM2 RAM", [("pm2_process_memory_bytes", "{{name}}")], 12, 25, unit="bytes")

# ---------------- 4. Server ----------------
row("Server resurslari (165.232.171.245)", 33)
gauge("CPU", '100 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100', 0, 34)
gauge("RAM", "(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100", 4, 34)
gauge("Disk /", '(1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}) * 100', 8, 34)
gauge("Swap", "(1 - node_memory_SwapFree_bytes / node_memory_SwapTotal_bytes) * 100", 12, 34)
stat("Load (1m)", "node_load1", 16, 34, h=5)
stat("TCP ulanishlar", "node_netstat_Tcp_CurrEstab", 20, 34, h=5)
ts("CPU", [('100 - avg(rate(node_cpu_seconds_total{mode="idle"}[2m])) * 100', "CPU %"),
           ('avg(rate(node_cpu_seconds_total{mode="iowait"}[2m])) * 100', "iowait %")], 0, 39, unit="percent")
ts("RAM", [("node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes", "ishlatilgan"),
           ("node_memory_MemTotal_bytes", "jami")], 12, 39, unit="bytes")
ts("Tarmoq (eth0)", [('rate(node_network_receive_bytes_total{device="eth0"}[2m]) * 8', "kiruvchi"),
                     ('rate(node_network_transmit_bytes_total{device="eth0"}[2m]) * 8', "chiquvchi")], 0, 47, unit="bps")
ts("Disk I/O", [('rate(node_disk_read_bytes_total[2m])', "o'qish {{device}}"),
                ('rate(node_disk_written_bytes_total[2m])', "yozish {{device}}")], 12, 47, unit="Bps")

# ---------------- 5. Servislar ----------------
row("Tizim servislari", 55)
for i, (svc, label) in enumerate([("nginx", "Nginx"), ("postgresql@16-main", "PostgreSQL"), ("docker", "Docker"),
                                   ("ssh", "SSH"), ("fail2ban", "Fail2ban"), ("ufw", "UFW")]):
    status(label, f'node_systemd_unit_state{{name="{svc}.service",state="active"}}', i * 4, 56, h=3)

# ---------------- 6. PostgreSQL ----------------
row("PostgreSQL", 59)
stat("Ulanishlar", "sum(pg_stat_activity_count)", 0, 60, w=6)
stat("Baza hajmi", 'pg_database_size_bytes{datname="appdb"}', 6, 60, w=6, unit="bytes")
ts("So'rovlar/s (commit + rollback)", [('rate(pg_stat_database_xact_commit{datname="appdb"}[2m])', "commit"),
                                       ('rate(pg_stat_database_xact_rollback{datname="appdb"}[2m])', "rollback")], 12, 60, h=4)
ts("Ulanishlar holati", [("pg_stat_activity_count", "{{state}}")], 0, 64)
ts("Cache hit %", [('pg_stat_database_blks_hit{datname="appdb"} / (pg_stat_database_blks_hit{datname="appdb"} + pg_stat_database_blks_read{datname="appdb"} + 1) * 100', "hit")], 12, 64, unit="percent")

# ---------------- 7. Docker ----------------
LOKI = {"type": "loki", "uid": "loki"}


def lt(exprs):
    return [{"datasource": LOKI, "expr": e, "legendFormat": l, "queryType": "range", "refId": chr(65 + i)}
            for i, (e, l) in enumerate(exprs)]


def logs(title, expr, x, y, w=12, h=9):
    panels.append({"id": nid(), "type": "logs", "title": title, "datasource": LOKI,
                   "gridPos": {"h": h, "w": w, "x": x, "y": y},
                   "targets": lt([(expr, "")]),
                   "options": {"showTime": True, "wrapLogMessage": True, "sortOrder": "Descending",
                               "enableLogDetails": True, "dedupStrategy": "none"}})


def lts(title, exprs, x, y, w=12, h=8, unit="short", stacked=False):
    custom = {"fillOpacity": 40 if stacked else 12, "lineWidth": 2}
    if stacked:
        custom["stacking"] = {"mode": "normal"}
    panels.append({"id": nid(), "type": "timeseries", "title": title, "datasource": LOKI,
                   "gridPos": {"h": h, "w": w, "x": x, "y": y}, "targets": lt(exprs),
                   "options": {"legend": {"displayMode": "table", "placement": "bottom", "calcs": ["sum"]},
                               "tooltip": {"mode": "multi"}},
                   "fieldConfig": {"defaults": {"unit": unit, "custom": custom}, "overrides": []}})


def lstat(title, expr, x, y, w=6, h=4, color="green"):
    panels.append({"id": nid(), "type": "stat", "title": title, "datasource": LOKI,
                   "gridPos": {"h": h, "w": w, "x": x, "y": y},
                   "targets": [{"datasource": LOKI, "expr": expr, "queryType": "instant", "refId": "A"}],
                   "options": {"colorMode": "background", "graphMode": "none", "reduceOptions": {"calcs": ["lastNotNull"]}},
                   "fieldConfig": {"defaults": {"unit": "short", "thresholds": {"mode": "absolute", "steps": [
                       {"color": "green", "value": None}, {"color": color, "value": 1}]}}, "overrides": []}})


row("Docker konteynerlar", 72)
stat("Ishlayotgan konteynerlar", 'count(container_last_seen{name!=""}) or vector(0)', 0, 73, w=4)
status("MinIO konteyner", 'count(time() - container_last_seen{name="minio"} < 60) or vector(0)', 4, 73, w=4)
stat("Konteyner uptime", 'time() - container_start_time_seconds{name!=""}', 8, 73, w=8, unit="s", legend="{{name}}")
stat("Konteyner RAM", 'container_memory_working_set_bytes{name!=""}', 16, 73, w=8, unit="bytes", legend="{{name}}")
ts("Konteyner CPU", [('sum by (name) (rate(container_cpu_usage_seconds_total{name!=""}[2m])) * 100', "{{name}}")], 0, 77, unit="percent")
ts("Konteyner RAM", [('container_memory_working_set_bytes{name!=""}', "{{name}}")], 12, 77, unit="bytes")
ts("Konteyner tarmoq", [('sum by (name) (rate(container_network_receive_bytes_total{name!=""}[2m]))', "{{name}} kiruvchi"),
                        ('sum by (name) (rate(container_network_transmit_bytes_total{name!=""}[2m]))', "{{name}} chiquvchi")], 0, 85, unit="Bps")
ts("Konteyner disk I/O", [('sum by (name) (rate(container_fs_reads_bytes_total{name!=""}[2m]))', "{{name}} o'qish"),
                          ('sum by (name) (rate(container_fs_writes_bytes_total{name!=""}[2m]))', "{{name}} yozish")], 12, 85, unit="Bps")

# ---------------- 8. Loglar ----------------
NGX = '{job="nginx", log_type="access"}'
ST = '| regexp `" (?P<status>\\d{3}) `'
row("Loglar: Nginx (sayt va admin so'rovlari)", 93)
lstat("So'rovlar (1 soat)", f'sum(count_over_time({NGX}[1h])) or vector(0)', 0, 94, w=6)
lstat("4xx xatolar (1 soat)", f'sum(count_over_time({NGX} {ST} | status=~"4.." [1h])) or vector(0)', 6, 94, w=6, color="orange")
lstat("5xx xatolar (1 soat)", f'sum(count_over_time({NGX} {ST} | status=~"5.." [1h])) or vector(0)', 12, 94, w=6, color="red")
lstat("Nginx error log (1 soat)", 'sum(count_over_time({job="nginx", log_type="error"}[1h])) or vector(0)', 18, 94, w=6, color="red")
lts("So'rovlar status kodi bo'yicha", [(f'sum by (status) (count_over_time({NGX} {ST} [1m]))', "{{status}}")], 0, 98, stacked=True)
panels.append({"id": nid(), "type": "table", "title": "Eng ko'p ochilgan sahifalar", "datasource": LOKI,
               "gridPos": {"h": 8, "w": 12, "x": 12, "y": 98},
               "targets": [{"datasource": LOKI, "queryType": "instant", "refId": "A",
                            "expr": f'topk(10, sum by (path) (count_over_time({NGX} | regexp `"(?P<method>[A-Z]+) (?P<path>[^ ?]+)[^ ]* HTTP` [$__range])))'}],
               "transformations": [{"id": "organize", "options": {"excludeByName": {"Time": True}, "renameByName": {"path": "Sahifa", "Value": "So'rovlar"}}}],
               "fieldConfig": {"defaults": {}, "overrides": []}})
logs("Nginx access log", NGX, 0, 106)
logs("Nginx error log", '{job="nginx", log_type="error"}', 12, 106)

row("Loglar: backend, baza, Docker va tizim", 115)
lts("Xato qatorlari (barcha manbalar)", [('sum by (job) (count_over_time({job=~"nginx|pm2|postgres|docker"} |~ "(?i)error|exception|fatal|panic" [5m]))', "{{job}}")], 0, 116, w=24, h=6)
logs("PM2: backend va frontend", '{job="pm2"}', 0, 122)
logs("Faqat xatolar (backend/frontend)", '{job="pm2"} |~ "(?i)error|exception|fatal|unhandled"', 12, 122)
logs("Docker konteyner loglari", '{job="docker"}', 0, 131)
logs("PostgreSQL loglari", '{job="postgres"}', 12, 131)
logs("SSH kirishlari va sudo buyruqlari", '{job="journal"} |~ "sshd|sudo"', 0, 140, w=24)

row("Ogohlantirishlar (Alertmanager)", 149)
status("Alertmanager", 'up{job="alertmanager"}', 0, 150, w=4, h=4)
stat("Hozir yonayotgan alertlar", 'count(ALERTS{alertstate="firing", alertname!="Watchdog"}) or vector(0)', 4, 150, w=4, h=4)
panels.append({"id": nid(), "type": "table", "title": "Faol ogohlantirishlar", "datasource": DS,
               "gridPos": {"h": 8, "w": 16, "x": 8, "y": 150},
               "targets": [{"datasource": DS, "format": "table", "instant": True, "refId": "A",
                            "expr": 'ALERTS{alertstate="firing", alertname!="Watchdog"}'}],
               "transformations": [{"id": "organize", "options": {"excludeByName": {"Time": True, "Value": True, "__name__": True, "alertstate": True, "job": True}}}],
               "fieldConfig": {"defaults": {}, "overrides": []}})

dash = {
    "uid": "arch-design", "title": "ARCH DESIGN — Server va servislar", "tags": ["arch-design"],
    "timezone": "Asia/Tashkent", "schemaVersion": 39, "version": 1, "refresh": "30s",
    "time": {"from": "now-6h", "to": "now"}, "panels": panels,
    "templating": {"list": []}, "annotations": {"list": []},
}
json.dump(dash, sys.stdout, indent=1, ensure_ascii=False)
