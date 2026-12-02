# Mission: test TRACE Field as the searcher, end to end

TRACE Field is the Android app of a searcher in a search-and-rescue operation. The UI is in Hebrew, right to left.
You play ONE persona (personas.json, your PERSONA id). The app is installed and open. The server is a test
environment. The commander is a script that you run; it also checks what your phone sent.

## Tools (only these)
- See the screen: `python3 scripts/android/screen.py results/<persona> <NN>` (NN = 01, 02...), then Read the PNG.
- Tap: `adb shell input tap X Y` - Swipe: `adb shell input swipe X1 Y1 X2 Y2 400` - Back: `adb shell input keyevent KEYCODE_BACK`
- Type: `python3 scripts/android/type.py "text"` (type in English)
- Wait: `sleep 5`
- Commander: `bash scripts/commander.sh <step>`. `bash scripts/commander.sh otp` prints the sign-in code.
- Phone: GPS `adb emu geo fix 35.128 31.776` (longitude first), battery `adb emu power capacity 15`,
  network off `adb shell svc data disable` and `adb shell svc wifi disable`, on with `enable`.

## Rules
- Screenshot after every action and look at it. Never clear app data or reinstall.
- A blocked step is a finding. Try one other way, then go on to the next step that is still possible.
- A `FAIL` from the commander is a finding: wait 15 seconds and run it once more before you record it.
- If the keyboard hides a button, press Back once to close it (report it as a finding the first time only).
- Budget: about 150 actions. Write everything under `results/<persona>/`.

## The scenario, in order
Your searcher is number 1 in the commander commands. Your phone number is `phone` in your persona.
Every command below is `bash scripts/commander.sh <step>`.

1. `start` prints the join code. Set the GPS to 35.128 31.776.
2. In the app: sign in with your phone number (the app may add the +972 prefix itself) and the code from `otp`.
3. Fill in the name, join the mission with the join code. Then `verify searcher 1 available`.
4. `assign 1 A`. The app should show the polygon and a task that is ready.
5. In the app start the search. Move a little (`adb emu geo fix 35.129 31.777`), wait 40 seconds, then
   `verify searcher 1 searching` and `verify location 1`.
6. `message critical test 1`. In the app open and acknowledge it. `verify ack 1`.
7. In the app send a report with a photo. `verify report 1`.
8. In the app report a sighting. `verify sighting 1`.
9. Turn the network off, send another report, turn it on, wait 30 seconds: the app must say it was offline and send it.
10. In the app send an SOS. `verify sos 1`.
11. `pause`: the app should say the search is paused. `resume`: it should be ready again.
12. `assign 1 B`, then `reshape`: the app should show the new polygon.
13. `end`: the app should show that the mission ended. Finish the activity if the app asks.

## What else to check
Cut text, wrong right-to-left layout, hidden buttons, English leftovers, spinners that never stop, errors with no
explanation, anything a stressed searcher in the field would not understand.

## Final report
Write both files with the Write tool.
1. `results/<persona>/report.md`: a 5-line summary with the device; a table of the scenario steps with PASS / FAIL /
   BLOCKED and the commander output; issues, most severe first (screenshot numbers, steps, actual, expected,
   severity blocker / major / minor / cosmetic).
2. `results/<persona>/findings.json`:
   `{"score": 7, "issues": [{"title": "...", "severity": "major", "screen": "Sign-in", "screens": ["05", "06"]}]}`
