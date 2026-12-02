"""How much of the Claude plan a run used: the 5-hour and weekly windows, read before and after.

Usage: python3 scripts/usage.py read                      # prints the windows as one line of JSON
       python3 scripts/usage.py report <before> <after>   # prints a Markdown table
       python3 scripts/usage.py check                     # self-test

Reading costs one tiny Haiku call. The windows belong to the whole account: whatever else ran meanwhile counts too.
"""
import json
import subprocess
import sys

WINDOWS = (("five_hour", "5 שעות"), ("seven_day", "שבועי"))


def parse(stream):
    for line in stream.splitlines():
        if '"rate_limit_event"' in line:
            windows = json.loads(line).get("rate_limit_info", {}).get("unifiedWindows", {})
            return {k: [windows[k]["utilization"], windows[k]["resetsAt"]] for k, _ in WINDOWS if k in windows}
    return {}


def report(before, after):
    rows = ["| חלון | לפני | אחרי | הריצה צרכה |", "| --- | --- | --- | --- |"]
    for key, name in WINDOWS:
        was, now = before.get(key), after.get(key)
        percent = lambda w: f"{w[0] * 100:.0f}%" if w else "לא ידוע"
        if not (was and now):
            used = "לא ידוע"
        elif was[1] != now[1]:
            used = "החלון התאפס באמצע הריצה"
        else:
            used = f"{(now[0] - was[0]) * 100:.0f}%"
        rows.append(f"| {name} | {percent(was)} | {percent(now)} | {used} |")
    return "\n".join(rows)


def main(argv):
    if argv[:1] == ["read"]:
        out = subprocess.run(["claude", "-p", "reply ok", "--model", "haiku", "--output-format", "stream-json", "--verbose",
                              "--tools", "", "--strict-mcp-config"], capture_output=True, text=True, timeout=120).stdout
        print(json.dumps(parse(out)))
    elif argv[:1] == ["report"]:
        sys.stdout.reconfigure(encoding="utf-8")
        print(report(*(json.loads(a or "{}") for a in argv[1:3])))
    elif argv[:1] == ["check"]:
        event = '{"type":"rate_limit_event","rate_limit_info":{"unifiedWindows":{"five_hour":{"utilization":0.47,"resetsAt":1}}}}'
        assert parse("x\n" + event) == {"five_hour": [0.47, 1]}
        assert "| 10% |" in report({"five_hour": [0.37, 1]}, {"five_hour": [0.47, 1]})
        assert "התאפס" in report({"five_hour": [0.9, 1]}, {"five_hour": [0.1, 2]})
        print("ok")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
