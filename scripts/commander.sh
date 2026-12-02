#!/usr/bin/env bash
# The commander side of the Field test (Trace's `pnpm commander`), for the agent. `otp` prints the test sign-in code.
set -euo pipefail
if [ "${1:-}" = otp ]; then echo "$TEST_OTP_CODE"; exit 0; fi
cd "$(dirname "$0")/../.trace"
exec pnpm -s commander "$@"
