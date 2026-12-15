#!/usr/bin/env bash
# PM2 jarayonlarini Prometheus formatiga o'giradi (node_exporter textfile collector).
# ubuntu foydalanuvchisi cron'ida har minut ishlaydi.
set -euo pipefail
OUT_DIR=/var/lib/node_exporter/textfile
TMP="$OUT_DIR/pm2.prom.$$"
export PATH="$PATH:/usr/local/bin:/usr/bin:$HOME/.nvm/versions/node/$(ls "$HOME/.nvm/versions/node" 2>/dev/null | tail -1)/bin"

pm2 jlist 2>/dev/null | python3 -c '
import sys, json
raw = sys.stdin.read()
raw = raw[raw.find("["):] if "[" in raw else "[]"
procs = json.loads(raw)
print("# TYPE pm2_process_up gauge")
for p in procs:
    n = p["name"]; e = p.get("pm2_env", {}); m = p.get("monit", {})
    up = 1 if e.get("status") == "online" else 0
    print(f"pm2_process_up{{name=\"{n}\"}} {up}")
    print(f"pm2_process_cpu_percent{{name=\"{n}\"}} {m.get(\"cpu\", 0)}")
    print(f"pm2_process_memory_bytes{{name=\"{n}\"}} {m.get(\"memory\", 0)}")
    print(f"pm2_process_restarts_total{{name=\"{n}\"}} {e.get(\"restart_time\", 0)}")
    start = e.get("pm_uptime", 0) / 1000
    import time
    print(f"pm2_process_uptime_seconds{{name=\"{n}\"}} {int(time.time()-start) if up and start else 0}")
' > "$TMP"
mv "$TMP" "$OUT_DIR/pm2.prom"
