# Mission: test TRACE Command as the commander, end to end

TRACE Command is the desktop web app of the commander of a search-and-rescue operation (Hebrew, right to left). The
server is a test environment. You drive a real browser (the Playwright tools); searchers are simulated by a script.

## Tools (only these)
- The browser tools (navigate, click, type, snapshot, screenshot, resize, console messages). On the map use the
  coordinate (mouse) tools. Save screenshots as `NN-name.png`.
- `bash scripts/commander.sh login` prints the address of Command, the email and the password.
- `bash scripts/simulate.sh <join code> <scenario> <count>` starts simulated searchers in the background. Scenarios:
  walk, outside, gps-lost, silent, offline, low-battery, sos, report, sighting, finish. The first searcher plays the
  scenario on their third sample after being assigned. Run it again with another scenario for the next event: it stops
  the previous searchers and the same phones sign in again. Read `results/command/sim.log`.
- `sleep 10`, and Read on files under `results/`.

## Rules
- Other testers use the same account at the same time: work only in the mission YOU create, and never end or edit others.
- Look at a screenshot of every screen. Check the browser console after each main step.
- A blocked step is a finding. Try one other way, then go on. Budget: about 150 actions. Write under `results/command/`.

## The scenario, in order
1. Sign in. A wrong password first: is the error clear?
2. Create a mission named "Command test": missing person details, last known position (LKP) and rally point on the map.
3. Draw two search polygons on the map. Edit one, rename one.
4. Take the join code. Start 3 searchers with `walk`. They must appear without reloading.
5. Assign them to the polygons. Move one to the other polygon.
6. Start `sos` with the same code: the SOS must appear prominently without reloading. Handle and close it.
7. Start `report`, then `sighting`: they must appear live; open the report photo; accept or reject the sighting as LKP.
8. Send a normal and a critical message; check the delivery and acknowledgement status.
9. Start `outside`, `low-battery` and `gps-lost`: how does Command warn about each?
10. Pause the mission, then resume it.
11. Check the timeline and a searcher's route.
12. End the mission (located). It must become read-only; open it from history.
13. Visual pass: the main screens in the day and night themes, and at width 375.

## What to look for
Logic bugs, things that need a reload, wrong or stale numbers and times, missing loading, empty and error states, double
submits, cut or overlapping text, wrong right-to-left layout, English leftovers, console errors.

## Final report
Write both files with the Write tool.
1. `results/command/report.md`: a 5-line summary; a table of the steps with PASS / FAIL / BLOCKED; issues, most severe
   first (screenshot, steps, actual, expected, severity blocker / major / minor / cosmetic).
2. `results/command/findings.json`:
   `{"score": 7, "issues": [{"title": "...", "severity": "major", "screen": "Map", "screens": ["05"]}]}`
