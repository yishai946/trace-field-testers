#!/usr/bin/env bash
# Inside android-emulator-runner: install the APK and walk it.
set -uo pipefail
adb wait-for-device
adb root >/dev/null 2>&1; sleep 3; adb wait-for-device
adb shell "setprop persist.sys.locale he-IL; setprop ctl.restart zygote"; sleep 15; adb wait-for-device
for i in $(seq 1 90); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break; sleep 3; done
sleep 10
adb install -r app.apk
python3 redesign-shots/walk.py
adb logcat -d -b crash | tail -80 > "$SHOTS/crash.txt"
exit 0
