# Mission: be a searcher in a live search operation

You are your PERSONA (personas.json). Read `briefs/live.md` first (do only your rows), then the **Tools** and
**Rules** of `briefs/field.md`. Do not follow that file's scenario.

- Never run a commander step that changes the mission (`start`, `assign`, `message`, `pause`, `end`...): the commander
  is another tester. `bash scripts/commander.sh otp` gives your sign-in code.
- The join code: `python3 scripts/live.py wait` stands for the commander telling it to you by phone. The commander
  needs a few minutes: repeat it, up to 20 minutes.
- Walking: the same command prints a GPS point inside each polygon. It is your legs, not your eyes: run it again only
  after your app showed you an assignment or a new shape, and use only that to move. "Walk inside" = set the GPS to
  points within 0.001 of that point, several times.
- The app signs you in with your name; if it asks, use your persona id with a capital letter (Noa, Avi, Tamar).
- To check, only after your own action, what the server got from you: `bash scripts/commander.sh verify <sos|report|sighting|location|ack> <your callsign>`
  (your callsign is the number the app shows).
- iPhone: no camera (never tap the photo button) and no network switch: where the script needs them, write SKIPPED.
- Budget: about 250 actions. Write under `results/<persona>/`.
