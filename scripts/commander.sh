#!/usr/bin/env bash
# The commander side of the tests (Trace's `pnpm commander`), for the agents. `otp` prints the test sign-in code of the
# test phones, `login` the commander account of Command. `start` also needs ADMIN_EMAIL and ADMIN_PASSWORD (an admin opens the mission).
set -euo pipefail
if [ "${1:-}" = otp ]; then echo "$TEST_OTP_CODE"; exit 0; fi
if [ "${1:-}" = login ]; then printf '%s\n%s\n%s\n' "$TRACE_ORIGIN" "$COMMANDER_EMAIL" "$COMMANDER_PASSWORD"; exit 0; fi
cd "$(dirname "$0")/../.trace"
exec pnpm -s commander "$@"
