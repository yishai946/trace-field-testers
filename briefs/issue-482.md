# Mission: device-only map checks left from #452 (issue 482) in TRACE Field

First read `briefs/field.md`: its **Tools** and **Rules** sections apply here, and its scenario is only the way to reach the
screens (steps 1-5 are enough to be a searcher with a task assigned to polygon A). Your searcher is number 1. Android only.
Do each check in night (`adb shell cmd uimode night yes`) and day (`adb shell cmd uimode night no`); screenshot each case and
write PASS or FAIL per theme.

## Check 1: reports-in-polygon map mode (UI)
On the map screen use the view toggle labelled "דיווחים בפוליגון" (reports in polygon). Send one report first
(step 7 of `briefs/field.md`) so there is something to show. PASS only if the whole screen is the map (the top half is not
black or empty) and the toggle can be switched back. Also look at the status bar while it is on.

## Check 2: status bar in the night theme (UI)
On the map screen and one other screen (messages), in night: the status bar must be readable (light icons on a dark bar,
not dark on dark). In day: dark icons on a light bar. Check the app's own theme, then also with the system dark mode
the opposite of the app's theme if the app lets you pick.

## Check 3: mission map (Map tab), UI
With the report button and a message banner showing (`message normal first 1`): neither covers any label on the map,
and the "LKP" labels are not clipped by the screen edge or by the banner. Move the map with a swipe and look again.

## Final report
As in `briefs/field.md`: `results/<persona>/report.md` with a PASS / FAIL table of the three checks (each theme) and, for every
FAIL, the screenshot number and the exact screen size, and `results/<persona>/findings.json`.
