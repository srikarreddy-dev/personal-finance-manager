#!/usr/bin/env bash
# Only for the disposable GitHub Actions PostgreSQL service. Never accepts Neon URLs.
set -euo pipefail
if [[ "${GITHUB_ACTIONS:-}" != "true" || "${ENVIRONMENT:-}" != "test" ||
      "${DATABASE_URL:-}" != "postgresql+psycopg://postgres:finance_ci_only@127.0.0.1:5432/finance_ci" ||
      "${TEST_DATABASE_URL:-}" != "$DATABASE_URL" || -n "${MIGRATION_DATABASE_URL:-}" ]]; then
    echo "Refusing to run outside the isolated CI database." >&2
    exit 1
fi
container="${1:?PostgreSQL service container ID required}"
[[ "$container" =~ ^[0-9a-f]{12,64}$ ]] || exit 1
[[ "$(docker inspect --format '{{.Config.Image}}' "$container")" =~ ^postgres:(16|18)$ ]] || exit 1
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
psql_ci() {
    local db="$1"
    shift
    [[ "$db" == finance_ci || "$db" == finance_restore_ci ]] || return 1
    docker exec -i "$container" psql -X -qAt -v ON_ERROR_STOP=1 -U postgres -d "$db" "$@"
}

# Prove a failing Alembic revision is atomic, without altering tracked revisions.
cp -R migrations "$tmp/migrations"
sed "s|^script_location = migrations$|script_location = $tmp/migrations|" alembic.ini > "$tmp/alembic.ini"
cat > "$tmp/migrations/versions/9999_rehearsal_failure.py" <<'PY'
from alembic import op

revision = "9999_rehearsal_failure"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE TABLE recovery_rollback_probe (id integer PRIMARY KEY)")
    raise RuntimeError("INTENTIONAL_RECOVERY_REHEARSAL_FAILURE")


def downgrade():
    pass
PY
if alembic -c "$tmp/alembic.ini" upgrade head > "$tmp/failure.log" 2>&1; then
    echo "Expected migration failure did not occur." >&2
    exit 1
fi
grep -q INTENTIONAL_RECOVERY_REHEARSAL_FAILURE "$tmp/failure.log"
[[ "$(psql_ci finance_ci -c 'SELECT version_num FROM alembic_version')" == 0001_initial ]]
[[ "$(psql_ci finance_ci -c "SELECT to_regclass('public.recovery_rollback_probe') IS NULL")" == t ]]
alembic check
echo "PASS: failed Alembic revision rolled back both schema and version."

# Only synthetic records, in the runner's already-migrated database.
psql_ci finance_ci <<'SQL'
BEGIN;
INSERT INTO users (id,email,password_hash) VALUES
('00000000-0000-4000-8000-000000000001','recovery@example.invalid','not-a-valid-password-hash');
INSERT INTO transactions (id,owner_id,amount,kind,category,occurred_at) VALUES
('00000000-0000-4000-8000-000000000002','00000000-0000-4000-8000-000000000001',125.75,'income','Synthetic','2026-12-01');
INSERT INTO budgets (id,owner_id,category,monthly_limit,year,month) VALUES
('00000000-0000-4000-8000-000000000003','00000000-0000-4000-8000-000000000001','Synthetic',99.99,2026,12);
INSERT INTO goals (id,owner_id,name,target_amount,status) VALUES
('00000000-0000-4000-8000-000000000004','00000000-0000-4000-8000-000000000001','Synthetic goal',1000.00,'active');
INSERT INTO goal_entries (id,goal_id,amount,entry_type,occurred_at) VALUES
('00000000-0000-4000-8000-000000000005','00000000-0000-4000-8000-000000000004',50.25,'contribution','2026-12-01'),
('00000000-0000-4000-8000-000000000006','00000000-0000-4000-8000-000000000004',10.10,'withdrawal','2026-12-02');
COMMIT;
SQL
# Same major-version tools as the server, custom archive, separate destination.
docker exec "$container" pg_dump -U postgres -d finance_ci -Fc > "$tmp/finance.dump"
test -s "$tmp/finance.dump"
docker exec "$container" createdb -U postgres finance_restore_ci
docker exec -i "$container" pg_restore -U postgres -d finance_restore_ci --exit-on-error --no-owner --no-privileges < "$tmp/finance.dump"
query="SELECT version_num FROM alembic_version;
SELECT email FROM users ORDER BY id;
SELECT amount FROM transactions ORDER BY id;
SELECT monthly_limit FROM budgets ORDER BY id;
SELECT target_amount FROM goals ORDER BY id;
SELECT sum(CASE WHEN entry_type='contribution' THEN amount ELSE -amount END) FROM goal_entries;
SELECT count(*) FROM login_failures;
SELECT count(*) FROM pg_trigger WHERE tgname='trg_goal_entries_append_only' AND NOT tgisinternal AND tgenabled='O';"
psql_ci finance_ci -c "$query" > "$tmp/source.txt"
psql_ci finance_restore_ci -c "$query" > "$tmp/restore.txt"
diff -u "$tmp/source.txt" "$tmp/restore.txt"
printf '%s\n' 0001_initial recovery@example.invalid 125.75 99.99 1000.00 40.15 0 1 > "$tmp/expected.txt"
diff -u "$tmp/expected.txt" "$tmp/restore.txt"
if psql_ci finance_restore_ci -c "UPDATE goal_entries SET note='forbidden' WHERE id='00000000-0000-4000-8000-000000000005'" > "$tmp/trigger.log" 2>&1; then
    echo "Restored ledger accepted an update." >&2
    exit 1
fi
grep -q 'goal_entries is append-only' "$tmp/trigger.log"
echo "PASS: pg_dump/pg_restore preserved revision, synthetic data, exact decimals and ledger enforcement."
