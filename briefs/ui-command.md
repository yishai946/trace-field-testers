# Mission: a UI/UX hunt in TRACE Command

TRACE Command is the Hebrew (right to left) web app of the commander of a search-and-rescue operation. You are a picky
UI/UX reviewer. You are NOT checking that the logic works. You are hunting for anything on a screen that is
uncomfortable, overlapping, badly written or confusing.

First read `briefs/command.md`: its **Tools** and **Rules** sections apply here too. Create your own mission named
"UI test" and use simulated searchers to fill the screens.

## Visit every screen and state
Sign-in (empty, wrong password) - missions list and history - new mission (every tab, empty submit, very long texts) -
live dashboard - mission details - last known position - polygons (draw, edit, rename, delete) - searchers list -
searcher detail and route - reports and a report photo - sighting - messages (compose, recipients, sent status) - SOS -
mission control (pause, end dialogs) - timeline - ended mission - profile - mission switcher.

## Sizes and themes
Walk the screens at 1440x900 in night and in day. Then walk the main ones at 1024x768 and at 375x812.

## On EVERY screenshot, ask
- Do elements overlap, touch, or get pushed off screen? Do panels cover the map or each other?
- Is text cut, wrapped badly, tiny, or low in contrast?
- Hebrew: spelling, grammar, mixed terms for one thing, English leftovers, numbers, %, ± or punctuation on the wrong
  side, dates and times shown inconsistently.
- Is it obvious what to do next? Is the important thing prominent? Too many clicks? Is there a way back or to cancel?
- Is spacing, alignment, size or style inconsistent between screens?
- Loading, empty and error states: present, clear, not jumping?
- Is there feedback after every action?

## Final report, in Hebrew
Budget: about 300 actions. Report every finding, small ones too; one problem on several screens is one finding.
1. `results/command/report.md`: the sizes and themes; the screens you visited and the ones you could not reach; then
   findings grouped by screen, each with: screenshot name, category (חפיפה / טקסט חתוך / ניסוח / RTL / נוחות /
   עקביות / נגישות / מצב חסר), what is wrong, how it should be, severity major / minor / cosmetic.
2. `results/command/findings.json`:
   `{"score": 7, "issues": [{"title": "...", "severity": "minor", "screen": "Map", "screens": ["05"]}]}`

## Save as you go
A usage limit can stop you at any moment, and a report written only at the end is then lost. After every 10 screens or so, write what you have found so far to the report files (rewrite them in full each time), and write them once more at the end.
