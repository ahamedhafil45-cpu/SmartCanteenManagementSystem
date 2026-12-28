#!/usr/bin/env bash
# One-click setup + start (macOS / Linux). Needs Python 3.10+ and a running MySQL.
set -e
cd "$(dirname "$0")"
[ -d venv ] || python3 -m venv venv
source venv/bin/activate
pip install -q -r backend/requirements.txt
cd backend
[ -f .env ] || { cp .env.example .env; echo ">> Created backend/.env - edit MYSQL_PASSWORD there, then run this script again."; exit 0; }
python init_db.py --check
if ! python - <<'PY'
import MySQLdb, config
c = MySQLdb.connect(host=config.Config.MYSQL_HOST, port=config.Config.MYSQL_PORT, user=config.Config.MYSQL_USER, passwd=config.Config.MYSQL_PASSWORD)
cur = c.cursor(); cur.execute("SHOW DATABASES LIKE 'smart_canteen'"); raise SystemExit(0 if cur.fetchone() else 1)
PY
then python init_db.py; fi
python app.py
