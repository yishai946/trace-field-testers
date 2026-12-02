#!/usr/bin/env bash
# Fake searchers for the Command test, in the background: they join, walk once assigned, and play one scenario.
# Usage: bash scripts/simulate.sh <join code> [walk|outside|gps-lost|silent|offline|low-battery|sos|report|sighting|finish] [count]
# The output goes to results/command/sim.log.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$ROOT/results/command"
cd "$ROOT/.trace"
pkill -f "scripts/simulate/index.ts" && sleep 2 || true
nohup pnpm -s simulate --join "$1" --api "$TRACE_API" --code "$TEST_OTP_CODE" --scenario "${2:-walk}" \
  --count "${3:-3}" --ticks 60 --interval 5 >> "$ROOT/results/command/sim.log" 2>&1 &
echo "searchers started (scenario ${2:-walk}); read results/command/sim.log"
