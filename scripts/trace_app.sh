#!/usr/bin/env bash
# Builds TRACE Field from the app repo checked out in .trace, against the test deployment.
# Usage (as android_build / ios_build, run from the workflow app folder): bash trace_app.sh android|ios
# The result is copied to dist/ in the folder it was started from.
set -euxo pipefail
OUT="$PWD/dist"
mkdir -p "$OUT"
cd "$GITHUB_WORKSPACE/.trace"
git log --oneline -1
pnpm install --frozen-lockfile
export EXPO_PUBLIC_API_URL=https://api-production-fabb12e4.up.railway.app
cd apps/field
npx expo prebuild --platform "$1" --no-install
if [ "$1" = android ]; then
  cd android
  ./gradlew assembleRelease -PreactNativeArchitectures=x86_64 --build-cache
  cp app/build/outputs/apk/release/*.apk "$OUT/TraceField.apk"
else
  cd ios
  pod install
  WORKSPACE=$(ls -d ./*.xcworkspace | head -n 1)
  SCHEME=$(basename "$WORKSPACE" .xcworkspace)
  xcodebuild -workspace "$WORKSPACE" -scheme "$SCHEME" -configuration Release -sdk iphonesimulator \
    -destination 'generic/platform=iOS Simulator' -derivedDataPath "$RUNNER_TEMP/dd" \
    EXCLUDED_ARCHS=x86_64 ONLY_ACTIVE_ARCH=YES CODE_SIGNING_ALLOWED=NO build
  cp -R "$RUNNER_TEMP/dd/Build/Products/Release-iphonesimulator/$SCHEME.app" "$OUT/TraceField.app"
fi
