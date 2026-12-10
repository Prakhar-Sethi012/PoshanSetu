#!/usr/bin/env bash
set -euo pipefail

alembic upgrade head

if [ "${AUTO_SEED_SANDBOXES:-false}" = "true" ]; then
  python -m scripts.seed_sandboxes
fi

if [ -n "${APP_DATABASE_URL:-}" ]; then
  python - <<'PY'
import os
from urllib.parse import unquote, urlsplit
import psycopg
from psycopg import sql

admin_url = os.environ["DATABASE_URL"]
for prefix in ("postgresql+asyncpg://", "postgresql+psycopg://", "postgresql+psycopg2://"):
    if admin_url.startswith(prefix):
        admin_url = "postgresql://" + admin_url[len(prefix):]
        break
if admin_url.startswith("postgres://"):
    admin_url = "postgresql://" + admin_url[len("postgres://"):]

app_parts = urlsplit(os.environ["APP_DATABASE_URL"])
app_user = unquote(app_parts.username or "")
app_pass = unquote(app_parts.password or "")
db_name = (app_parts.path or "").lstrip("/") or "poshan_setu"

if not app_user:
    raise RuntimeError("APP_DATABASE_URL must include a username")

with psycopg.connect(admin_url, autocommit=True) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (app_user,))
        exists = cur.fetchone() is not None
        verb = sql.SQL("ALTER ROLE") if exists else sql.SQL("CREATE ROLE")
        cur.execute(
            sql.SQL("{} {} WITH LOGIN PASSWORD {} NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE").format(
                verb,
                sql.Identifier(app_user),
                sql.Literal(app_pass),
            )
        )
        cur.execute(
            sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                sql.Identifier(db_name),
                sql.Identifier(app_user),
            )
        )
        for schema in ("public", "clinical_core", "pii_vault"):
            s_id = sql.Identifier(schema)
            u_id = sql.Identifier(app_user)
            cur.execute(sql.SQL("GRANT USAGE ON SCHEMA {} TO {}").format(s_id, u_id))
            cur.execute(
                sql.SQL(
                    "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {} TO {}"
                ).format(s_id, u_id)
            )
            cur.execute(
                sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {} TO {}").format(
                    s_id, u_id
                )
            )
            cur.execute(
                sql.SQL(
                    "ALTER DEFAULT PRIVILEGES IN SCHEMA {} GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {}"
                ).format(s_id, u_id)
            )
            cur.execute(
                sql.SQL(
                    "ALTER DEFAULT PRIVILEGES IN SCHEMA {} GRANT USAGE, SELECT ON SEQUENCES TO {}"
                ).format(s_id, u_id)
            )
PY
  export DATABASE_URL="$APP_DATABASE_URL"
fi

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
