# One live search operation: a commander and three searchers

Four testers on four machines work in ONE mission at the same time: `command` (TRACE Command in a browser), and the
searchers `noa` (Android, Pixel 7), `avi` (Android, small phone, large text) and `tamar` (iPhone). The server is the
only link between you: you learn what the others did from your own screen.

## How you stay in step
- The commander announces every phase with a mission message to everyone, starting with `PHASE <n>`. That message is
  also under test: it should reach the phones inside the app (there are no push notifications).
- Searchers do not depend on the phone to know when to go on: `python3 scripts/live.py phase <n>` asks the server (it
  works while your phone is offline or before you joined) and says how long ago it was sent. Then look at the phone:
  did the app show it by itself (badge, list), and after how long? Sent but not on the phone within 1 minute, while
  online and joined, is a finding.
- Waiting: run it again, or `sleep 20` and look again. Searchers wait for a phase up to **8 minutes**, the commander
  waits for the searchers' actions up to **4 minutes**. When time is up, record a finding (what you waited for, since when), and go on.
  Never stop the mission because one tester is missing.
- Every time you see something the others caused (a join, a message, a report, SOS, a status), write down the time on
  your screen and how long it took. Something that needs a reload or a tab switch to appear is a finding.

## The phases
| # | Commander | noa | avi | tamar |
|---|-----------|-----|-----|-------|
| 0 | Creates the mission and two polygons | Signs in, tries a wrong join code, then joins | Signs in, joins | Signs in, does NOT join yet |
| 1 | Sees noa and avi appear; assigns noa to the first polygon, avi to the second; announces | Sees the polygon, starts the search, walks inside | Same, in the second | Joins now, in the middle of the operation (`PHASE 1` is not visible before joining) |
| 2 | Sees tamar appear; assigns her to the first polygon; announces | Sees that another searcher is in the polygon | - | Sees the polygon, starts, walks inside |
| 3 | Sends: a critical message to all, a normal one to noa only, an important one to the second polygon only; checks delivery and acknowledgement of each | Acknowledges; must NOT get the polygon message | Acknowledges; gets the polygon message, not noa's | Acknowledges; must get neither of the targeted ones |
| 4 | Opens the report and its photo; accepts the sighting as the last known position; announces | Sends a report with a photo | Sends a sighting | Checks the missing person details show the new position (after the announcement) |
| 5 | While noa is offline sends an important message to noa; later checks the offline report arrived once, with its real time | Turns the network off, sends a report, waits 2 minutes, turns it on | - | Sends a report without a photo |
| 6 | Checks the warnings: low battery, outside the polygon | - | Battery 10%, then walks outside the polygon for 2 minutes, then back | - |
| 7 | From the Reports tab: is the SOS impossible to miss? Handles and closes tamar's | Sees tamar's SOS (same polygon); after it is closed, sends an SOS and cancels it | Says whether an SOS of another polygon reaches this phone | Sends an SOS; sees it was closed |
| 8 | Pauses the mission, later resumes | Sees it paused; tries to send a report while paused | Turns the network off before the pause, on after the resume: what does the phone show? | Sees paused, then resumed; starts again |
| 9 | Moves avi to the first polygon and changes that polygon's shape | Sees the new shape without restarting | Sees the new assignment | Sees the new shape |
| 10 | Marks the second polygon completed; checks coverage and routes of all three | - | - | Finishes the search (not the activity) |
| 11 | Removes avi from the mission; after avi rejoins, assigns again | - | Sees the removal, tries to send something, then rejoins with the code | - |
| 12 | Sees noa leave | Finishes the activity | - | - |
| 13 | While avi is offline ends the mission (located); checks it is read-only, the timeline tells the whole story, history opens it | Says what the phone shows after leaving | Network off before `PHASE 13`, on 2 minutes later: sees the mission ended | Sees the mission ended; tries SOS and messages |

Searchers: for phase 13 avi turns the network off right after `PHASE 12`.

## Final report, in Hebrew
Your own `results/<you>/report.md`: the device; a table of the phases with PASS / FAIL / BLOCKED / SKIPPED, what you
did, what you saw and the delay; then the findings, most severe first (screenshot, steps, actual, expected, severity),
including anything uncomfortable, overlapping, cut or badly written on your screens. And `results/<you>/findings.json`:
`{"score": 7, "issues": [{"title": "...", "severity": "major", "screen": "SOS", "screens": ["12"]}]}`
