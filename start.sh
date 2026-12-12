#!/bin/sh
set -e
cd "$(dirname "$0")"

python -m config.check

# Railway'da baza tarmog'i bir necha soniya kechikishi mumkin.
attempt=1
until alembic upgrade head; do
  if [ "$attempt" -ge 10 ]; then
    echo "XATO: bazaga ulanib bo'lmadi. DATABASE_URL ni tekshiring." >&2
    exit 1
  fi
  echo "Baza hali tayyor emas, qayta urinish ($attempt/10)..."
  attempt=$((attempt + 1))
  sleep "${DB_RETRY_DELAY:-3}"
done

exec python main.py
