# Mission: device checks left from #435 (issue 463) in TRACE Field

First read `briefs/field.md`: its **Tools** and **Rules** sections apply here, and its scenario is only the way to reach the
screens (steps 1-5 are enough to be a searcher with a task; use `message normal|important|critical <text>` for messages).
Your searcher is number 1. Android only.

## Check 1: alert banners and the map banner (UI)
On the map screen with a message pop-up showing, at the phone's size, in night (`adb shell cmd uimode night yes`) and day (`no`):
- `AlertBanners` must not cover `MapBanner` (the banner of the map).
- A message with a very long body (send one of 400+ characters, then a critical one) is truncated, not growing past the screen.
Screenshot each case, say PASS or FAIL for each theme.

## Check 2: the #377 screens (UI)
Visit: messages (empty, normal, critical), new report, edit a report, sighting, SOS (before, active, cancel), paused, moved to
another polygon (`assign 1 B`), finish-activity dialog, activity ended, my missions. In both themes check: Hebrew right to
left, nothing overlapping or cut, touch targets about 44 dp or more (the accessibility line of `screen.py`).

## Check 3: the Messages tab (logic)
1. Send `message normal first 1` while on the map; a pop-up appears.
2. Open the Messages tab: the pop-up goes away and none is raised while the tab is open (send another message while in it).
3. Go to the map tab, send another message (a pop-up appears), come back to Messages: it must be dismissed again.
Repeat the return to Messages three times. PASS only if it is dismissed every time.

## Final report
As in `briefs/field.md`: `results/<persona>/report.md` with a PASS / FAIL table of the three checks (and each theme), and
`results/<persona>/findings.json`.
