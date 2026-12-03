#!/usr/bin/env bash
# A hash of what the Field app is built from, in a checkout of the app's repository: same hash, same app.
# Usage: bash scripts/app_key.sh <checkout>
set -euo pipefail
git -C "$1" rev-parse HEAD:apps/field HEAD:packages HEAD:pnpm-lock.yaml HEAD:package.json HEAD:pnpm-workspace.yaml \
  HEAD:tsconfig.base.json | sha256sum | cut -c1-20
