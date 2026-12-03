"""The shared mission of a live run: how the testers on different machines find it.

Usage: python3 scripts/live.py name        the mission name the commander must give it
       python3 scripts/live.py wait        waits up to 90 s for it; prints the join code and a GPS point in each polygon
       python3 scripts/live.py phase <n>   waits up to 90 s until the commander announced phase n
       python3 scripts/live.py fallback    commander only: adds the missing polygons through the API (drawing failed)
       python3 scripts/live.py check       self-test
Env: TRACE_API, TRACE_ORIGIN, COMMANDER_EMAIL, COMMANDER_PASSWORD, GITHUB_RUN_ID.
It also saves the mission for `bash scripts/commander.sh verify ...`.
"""
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

STATE = Path(__file__).resolve().parent.parent / ".trace" / "qa-runs" / "commander.json"
SQUARES = [(35.122, 31.770), (35.150, 31.790)]


def mission_name():
    return f"Live {os.environ.get('GITHUB_RUN_ID', 'local')}"


def call(path, token=None, body=None, headers=None):
    request = urllib.request.Request(os.environ["TRACE_API"] + "/api" + path,
                                     data=None if body is None else json.dumps(body).encode(),
                                     headers={"content-type": "application/json", **(headers or {}),
                                              **({"authorization": f"Bearer {token}"} if token else {})})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.headers, json.loads(response.read() or "null")


def sign_in():
    headers, _ = call("/auth/sign-in/email", headers={"origin": os.environ["TRACE_ORIGIN"]},
                      body={"email": os.environ["COMMANDER_EMAIL"], "password": os.environ["COMMANDER_PASSWORD"]})
    return headers["set-auth-token"]


def inside(ring):
    """The mean of the corners: inside for the convex shapes the commander is told to draw."""
    corners = ring[:-1]
    return (sum(p[0] for p in corners) / len(corners), sum(p[1] for p in corners) / len(corners))


def find(token):
    _, missions = call("/missions", token)
    return next((m for m in missions if m["name"] == mission_name()), None)


def polygons(token, mission):
    return call(f"/missions/{mission['id']}/polygons", token)[1]


def announced(messages, number):
    """The earliest message announcing phase `number` or a later one."""
    found = [m for m in messages
             if (match := re.match(r"\s*PHASE\s*(\d+)", m["body"], re.I)) and int(match[1]) >= number]
    return min(found, key=lambda m: m["sentAt"], default=None)


def wait_for(look, seconds=90):
    deadline = time.time() + seconds
    found = look()
    while found is None and time.time() < deadline:
        time.sleep(5)
        found = look()
    return found


def show(token, mission):
    found = polygons(token, mission)
    print(f"MISSION {mission['name']} ({mission['status']})\nJOIN CODE: {mission['joinCode']}")
    for polygon in found:
        lng, lat = inside(polygon["geometry"]["coordinates"][0])
        print(f"polygon \"{polygon['name']}\": point inside lat={lat:.5f} lng={lng:.5f}")
    if len(found) < 2:
        print("fewer than 2 polygons so far: run wait again later for their points")
    STATE.parent.mkdir(parents=True, exist_ok=True)
    ids = [p["id"] for p in found] + ["", ""]
    STATE.write_text(json.dumps({"api": os.environ["TRACE_API"], "missionId": mission["id"],
                                 "joinCode": mission["joinCode"], "polygons": {"A": ids[0], "B": ids[1]}}))


def main(argv):
    command = argv[0] if argv else ""
    if command == "name":
        print(mission_name())
    elif command == "check":
        assert inside([[0, 0], [2, 0], [2, 2], [0, 2], [0, 0]]) == (1, 1)
        sent = [{"body": "PHASE 12 go", "sentAt": "b"}, {"body": "phase2", "sentAt": "a"}, {"body": "see PHASE 20", "sentAt": "0"}]
        assert announced(sent, 2)["sentAt"] == "a" and announced(sent, 3)["sentAt"] == "b" and announced(sent, 13) is None
        print("ok")
    elif command == "phase" and len(argv) == 2:
        number, token = int(argv[1]), sign_in()

        def look():
            mission = find(token)
            return mission and announced(call(f"/missions/{mission['id']}/messages", token)[1], number)

        message = wait_for(look)
        if message is None:
            sys.exit(f"phase {number} is not announced yet: run it again")
        sent = datetime.fromisoformat(message["sentAt"].replace("Z", "+00:00"))
        age = int((datetime.now(timezone.utc) - sent).total_seconds())
        print(f"\"{message['body']}\" was sent {age} s ago ({sent:%H:%M:%S} UTC). Go; check that your phone shows it.")
    elif command in ("wait", "fallback"):
        token = sign_in()
        mission = wait_for(lambda: find(token), 90 if command == "wait" else 0)
        if mission is None:
            sys.exit("the live mission is not there yet: run wait again")
        if command == "fallback":
            for number in range(len(polygons(token, mission)), 2):
                west, south = SQUARES[number]
                ring = [[west, south], [west + 0.012, south], [west + 0.012, south + 0.012], [west, south + 0.012], [west, south]]
                call(f"/missions/{mission['id']}/polygons", token,
                     {"name": "AB"[number], "geometry": {"type": "Polygon", "coordinates": [ring]}})
        show(token, mission)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
