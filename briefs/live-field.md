# Mission: be a searcher in a live search operation

You are your PERSONA (personas.json). Read `briefs/live.md` first (do only your column), then the **Tools** and
**Rules** of `briefs/field.md`. Do not follow that file's scenario.

- Never run a commander step that changes the mission (`start`, `assign`, `message`, `pause`, `end`...): the commander
  is another tester. `bash scripts/commander.sh otp` gives your sign-in code.
- Get the mission: `python3 scripts/live.py wait` prints the join code and a GPS point inside each polygon. The
  commander needs a few minutes: repeat it, up to 20 minutes. Run it again whenever you need a polygon's point (also
  after the shape changes). "Walk inside" = set the GPS to points within 0.001 of that point, several times.
- The app signs you in with your name; if it asks, use your persona id with a capital letter (Noa, Avi, Tamar).
- To check what the server got from you: `bash scripts/commander.sh verify <sos|report|sighting|location|ack> <your callsign>`
  (your callsign is the number the app shows).
- iPhone: no camera (never tap the photo button) and no network switch: where the plan needs them, write SKIPPED.
- Budget: about 250 actions. Write under `results/<persona>/`.
