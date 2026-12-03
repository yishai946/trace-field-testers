"""The Command testers of a run. Env: BRIEF (the run's brief input). Prints command=<json> for $GITHUB_OUTPUT."""
import json
import os

FLOW = {"name": "command", "brief": "briefs/command.md"}
HUNT = {"name": "command-ui", "brief": "briefs/ui-command.md"}


def rows(brief):
    if brief == "live":
        return [{"name": "command", "brief": "briefs/live-command.md"}]
    if brief == "all":
        return [FLOW, HUNT]
    return [dict(HUNT, name="command") if "ui-" in brief else FLOW]


if __name__ == "__main__":
    print("command=" + json.dumps(rows(os.environ.get("BRIEF") or "live")))
