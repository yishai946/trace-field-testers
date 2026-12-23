"""The Command testers of a run. Env: BRIEF (the run's brief input). Prints command=<json> for $GITHUB_OUTPUT."""
import json
import os

FLOW = {"name": "command", "brief": "briefs/command.md"}
HUNT = {"name": "command-ui", "brief": "briefs/ui-command.md"}


SIZES = {"phone": "390x844", "tablet": "820x1180", "laptop": "1280x720", "desktop": "1920x1080"}


def sized(brief):
    """The UI hunt once per window size: BRIEF is sizes:<names, comma-separated> or sizes:all."""
    wanted = [s.strip() for s in os.environ.get("BRIEF", "")[len("sizes:"):].split(",") if s.strip()]
    names = list(SIZES) if wanted == ["all"] else wanted
    return [dict(HUNT, name=f"command-ui-{n}", brief=brief, viewport=SIZES[n]) for n in names]


def rows(brief):
    if (os.environ.get("BRIEF") or "").startswith("sizes:"):
        return sized("briefs/ui-command.md")
    if brief == "live":
        return [{"name": "command", "brief": "briefs/live-command.md"}]
    if brief == "all":
        return [FLOW, HUNT]
    return [dict(HUNT, name="command") if "ui-" in brief else FLOW]


if __name__ == "__main__":
    print("command=" + json.dumps(rows(os.environ.get("BRIEF") or "live")))
