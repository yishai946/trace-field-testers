# Mission: command a live search operation

You are `command`. Read `briefs/live.md` first (the phases you run), then the **Tools** and **Rules** of
`briefs/command.md`. Do not follow that file's scenario and do not start simulated searchers: your three searchers are
real testers on phones.

- Name the mission exactly as `python3 scripts/live.py name` prints it: the searchers find it by that name. Give it
  missing person details, a last known position and a rally point near Jerusalem (the map opens there).
- Draw two search polygons as simple rectangles, apart from each other, and name them `A` and `B`. If drawing fails
  twice, record it and run `python3 scripts/live.py fallback`.
- Announce each phase with a mission message to everyone: `PHASE 1`, `PHASE 2`... followed by a few words. Announce
  phases 0 and 1 even while you still wait: a searcher who joins later does not see earlier messages.
- The searchers need up to 10 minutes to boot and sign in. In phase 0 wait for noa and avi up to **20 minutes**.
- A searcher who never appears: record it and run the phases with those who did.
- Budget: about 300 actions. Write under `results/command/`.
