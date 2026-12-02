#!/usr/bin/env bash
# The Command tester: Claude Code with a headless desktop Chrome and the two test scripts, nothing else.
set -uo pipefail
mkdir -p results/command
# The UI hunt is chosen once, by the brief input, for Command and Field together
BRIEF_FILE=briefs/command.md
case "${BRIEF:-}" in *ui-*) BRIEF_FILE=briefs/ui-command.md ;; esac
CAPS=vision
VIDEO=""
if [ "${RECORD_VIDEO:-false}" = true ]; then
  CAPS=vision,devtools
  VIDEO=" Start a video recording with the browser video tool before the first step, and stop and save it before the final report."
fi
cat > "$RUNNER_TEMP/mcp.json" <<JSON
{"mcpServers":{"playwright":{"command":"playwright-mcp","args":["--headless","--isolated","--browser","chrome","--viewport-size","1440x900","--caps","$CAPS","--output-dir","$PWD/results/command"]}}}
JSON
claude -p "Read $BRIEF_FILE, then do the mission until the final report.$VIDEO" \
  --model "${MODEL:-sonnet}" --max-turns 600 --output-format json --tools "Read,Write,Edit,Bash" \
  --mcp-config "$RUNNER_TEMP/mcp.json" --strict-mcp-config \
  --allowedTools "mcp__playwright,Bash(bash scripts/commander.sh:*),Bash(bash scripts/simulate.sh:*),Bash(sleep:*),Bash(ls:*),Read(briefs/**),Read(results/**),Write(./results/**),Edit(./results/**)" \
  > results/agent-output.json 2> results/agent-errors.txt
CODE=$?
python3 scripts/agent_status.py results/agent-output.json results/agent-errors.txt command || true
echo "Agent finished (exit $CODE)"
