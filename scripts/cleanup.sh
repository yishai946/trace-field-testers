#!/usr/bin/env bash
# Deletes the missions the QA commander opened in a time window, with everything in them (the database cascades).
# Usage: DATABASE_URL=... COMMANDER_EMAIL=... bash cleanup.sh <since> [until] [--apply]
# Without --apply it deletes inside a transaction and rolls back: it only says how many missions would go.
# shortcut: anything the same commander opens by hand during the window goes too; give QA its own account if that hurts.
set -euo pipefail
SINCE=${1:?since, e.g. 2026-12-03T08:00:00Z}
shift
UNTIL=infinity
END=rollback
for arg in "$@"; do
  if [ "$arg" = --apply ]; then END=commit; else UNTIL=$arg; fi
done
psql "${DATABASE_URL:?}" -v ON_ERROR_STOP=1 -v email="${COMMANDER_EMAIL:?}" -v since="$SINCE" -v until="$UNTIL" <<SQL
begin;
delete from missions
 where commander_id = (select id from users where email = :'email' and role = 'commander')
   and created_at >= :'since' and created_at < :'until';
$END;
SQL
echo "cleanup: $END"
