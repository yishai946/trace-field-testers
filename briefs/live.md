# One live search operation: a commander and two searchers

Three testers on three machines work in ONE mission at the same time: `command` (TRACE Command in a browser), and the
searchers `noa` (Android, Pixel 7) and `tamar` (iPhone). Behave like real people in a real operation.

## How you stay in step
- Everyone knows the script below. **Nobody announces steps and nothing tells you that the others are done.** Each step
  has a cue: something you can only learn from your own TRACE screen (or your own watch). Keep looking, and act when you
  notice it. Never ask the server whether a step is ready, and never send a message whose only purpose is to move the
  test on.
- The commander writes messages only where the script has one, in the words a real commander would use, in Hebrew.
- Waiting: `sleep 20`, look again, the way a person glances at the phone. Do not reload or restart the app just because
  you wait.
- A cue that did not come in **8 minutes** (searchers) or **4 minutes** (commander): record a finding (what you
  expected, since when), then do what a real user would (open other tabs, reopen the app) and note whether that showed
  it. Still nothing: go on to the next step whose cue you can see. Never stop the operation because one tester is
  missing.
- This is also a test of how understandable TRACE is. For every cue write down: the clock time you noticed it, how it
  reached you (by itself on the open screen, a badge, only after you went looking), and whether it was clear what had
  happened and what to do now.

## The script
| # | Who acts | Cue | What they do |
|---|----------|-----|--------------|
| 0 | command | start | Creates the mission and two polygons |
| 0 | noa | got the join code | Signs in, tries a wrong join code, then joins |
| 1 | command | noa appears | Assigns noa to polygon A |
| 1 | noa | sees an assignment | Starts the search and walks inside |
| 2 | tamar | 5 minutes after getting the join code | Arrives late: signs in and joins the running operation. Is it clear what is going on? |
| 2 | command | tamar appears | Assigns tamar to polygon B |
| 2 | tamar | sees an assignment | Starts and walks inside |
| 3 | command | both are searching | Sends a critical message to all, a normal one to noa only, an important one to polygon B only; watches delivery and acknowledgements |
| 3 | noa, tamar | messages arrive | Acknowledge. noa must not get the polygon B message, tamar must not get noa's |
| 4 | noa | acknowledged the critical message | Sends a report with a photo |
| 4 | tamar | acknowledged the critical message | Sends a sighting |
| 4 | command | report and sighting appear | Opens the report and its photo; accepts the sighting as the last known position |
| 5 | noa | the missing person details show a new position | Loses signal: network off, sends a report, waits 3 minutes, network on |
| 5 | command | 1 minute after accepting the sighting | Sends an important message to noa; later checks that it arrived, and the offline report arrived once with its real time |
| 6 | noa | the late message arrived and was acknowledged | Battery 10%, walks outside the polygon for 3 minutes, then back |
| 6 | command | warnings show up (low battery, outside the polygon) | Is it noticeable without looking for it? Tells noa in a message |
| 7 | tamar | 8 minutes after seeing the new last known position | Something happened: sends an SOS, with no warning to anyone |
| 7 | command | the SOS reaches the screen | Was it impossible to miss, wherever you were? Handles it as you would and closes it |
| 7 | tamar | sees the SOS was closed | Is it clear help was handled? |
| 7 | noa | back inside the polygon for 2 minutes | Sends an SOS by mistake and cancels it. Throughout: does tamar's SOS of another polygon reach this phone? |
| 8 | command | both SOS are over | Says it is about to pause, pauses the mission, resumes 3 minutes later |
| 8 | tamar | sees the pause | Tries to send a report while paused; works again after the resume |
| 8 | noa | sees the pause | Loses signal for 5 minutes: what does the phone show before and after it is back? |
| 9 | command | resumed for 3 minutes | Moves tamar to polygon A and changes its shape; marks polygon B completed; checks coverage and routes |
| 9 | noa, tamar | assignment or shape changes | Is the change noticed without restarting the app? Do you see the other searcher in your polygon? |
| 10 | command | tamar shows in polygon A | Sends tamar a message asking to finish the search |
| 10 | tamar | that message | Finishes the search (not the activity) |
| 11 | command | tamar's search shows finished | Removes tamar from the mission (a mistake); after the rejoin, assigns again |
| 11 | tamar | sees the removal | Tries to send something, rejoins with the code |
| 12 | command | tamar is back | Asks tamar to finish the activity and noa for a last report |
| 12 | tamar | that message | Finishes the activity |
| 12 | noa | that message | Sends the last report and walks into a dead zone: network off for 5 minutes |
| 13 | command | noa's last report arrived and tamar left | 1 minute later ends the mission (located) while noa is offline; checks it is read-only, the timeline tells the whole story, history opens it |
| 13 | noa | network back | Does the phone make clear that the mission ended? Tries SOS and messages |
| 13 | tamar | after finishing the activity | What does the phone still show, also once the mission ended? |

## Final report, in Hebrew
Your own `results/<you>/report.md`: the device; a table of your steps with PASS / FAIL / BLOCKED / SKIPPED, the cue, the
time you noticed it and how, what you did and what you saw; a short verdict on how clear the operation was to follow;
then the findings, most severe first (screenshot, steps, actual, expected, severity), including anything uncomfortable,
overlapping, cut or badly written on your screens. And `results/<you>/findings.json`:
`{"score": 7, "issues": [{"title": "...", "severity": "major", "screen": "SOS", "screens": ["12"]}]}`
