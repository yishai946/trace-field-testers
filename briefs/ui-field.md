# Mission: a UI/UX hunt in TRACE Field

TRACE Field is the Hebrew (right to left) phone app of a searcher in a search-and-rescue operation. You are a picky UI/UX
reviewer who plays ONE persona (personas.json, your PERSONA id). You are NOT checking that the logic works. You are
hunting for anything on a screen that is uncomfortable, overlapping, badly written or confusing.

First read `briefs/field.md`: its **Tools** and **Rules** sections apply here too. Its scenario is only the way to reach
the screens; you need no `verify` commands. Your searcher is number 1.

## Visit every screen and state
Sign-in (phone, code, a wrong code, empty field) - name - join (empty, wrong code, camera area) - permissions -
waiting without assignment - assigned - searching - the map (zoom, pan, full sheet and closed sheet) - missing person
details - messages (empty, normal, critical) - new report (empty, long text of 300+ characters, photo button on Android
only; iOS has no camera, never tap it) - edit a report - sighting - reports in the polygon - SOS (before, active,
cancel) - Android only: network off (report, SOS) - paused - moved to another polygon - finish activity dialog -
activity ended - mission ended - my missions - the "more" tab and everything in it.
Commander steps for the states: `start`, `assign 1 A`, `message critical|normal|important <text>`, `pause`, `resume`,
`assign 1 B`, `reshape`, `remove 1`, `end`.

## Both themes
Walk the main screens in light and in dark. Android: `adb shell cmd uimode night yes` or `no`. Otherwise use the theme
switch in the app if there is one; if there is none, say which theme you saw.

## On EVERY screenshot, ask
- Do elements overlap, touch, or sit under the status bar, keyboard, tab bar or a sheet?
- Is text cut, wrapped badly, tiny, or low in contrast?
- Hebrew: spelling, grammar, gender (a man addressed as a woman), mixed terms for one thing, English leftovers,
  numbers, %, ± or punctuation on the wrong side.
- Is it obvious what to do next? Is the main button reachable with one thumb? Are targets big enough (44-48)?
- Is spacing, alignment, size or style inconsistent with the other screens?
- Loading, empty and error states: present, clear, not jumping?
- Is there feedback after every action?

## Final report, in Hebrew
Budget: about 220 actions. Report every finding, small ones too; one problem on several screens is one finding.
1. `results/<persona>/report.md`: the device and themes; the screens you visited and the ones you could not reach; then
   findings grouped by screen, each with: screenshot numbers, category (חפיפה / טקסט חתוך / ניסוח / RTL / נוחות /
   עקביות / נגישות / מצב חסר), what is wrong, how it should be, severity major / minor / cosmetic.
2. `results/<persona>/findings.json`:
   `{"score": 7, "issues": [{"title": "...", "severity": "minor", "screen": "Join", "screens": ["05"]}]}`

## Save as you go
A usage limit can stop you at any moment, and a report written only at the end is then lost. After every 10 screens or so, write what you have found so far to the report files (rewrite them in full each time), and write them once more at the end.

## Also note
- Accessibility labels (what a screen reader would say) that are in English or missing.
- A screenshot of the home screen in each state you reach: ready, searching, paused. Name them in the report.
- Look specifically at two things and say what you saw for each: (1) on the messages screen, does the "הודעה חדשה" badge float over the title? (2) on the notifications list, does the list scroll underneath the gesture bar at the bottom of the screen?
