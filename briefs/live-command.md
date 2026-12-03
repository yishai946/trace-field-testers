# Mission: command a live search operation

You are `command`. Read `briefs/live.md` first (the script; your rows), then the **Tools** and **Rules** of
`briefs/command.md`. Do not follow that file's scenario and do not start simulated searchers: your two searchers are
real testers on phones.

- Name the mission exactly as `python3 scripts/live.py name` prints it: the searchers find it by that name. Give it
  missing person details, a last known position and a rally point near Jerusalem (the map opens there).
- Draw two search polygons as simple rectangles, apart from each other, and name them `A` and `B`. If drawing fails
  twice, record it and run `python3 scripts/live.py fallback`.
- The searchers need up to 10 minutes to boot and sign in. In step 1 wait for noa up to **20 minutes**.
- A searcher who never appears: record it and run the script with the one who did.
- Budget: about 300 actions. Write under `results/command/`.
