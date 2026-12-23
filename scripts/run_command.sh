#!/usr/bin/env bash
# The Command tester: Claude Code with a headless desktop Chrome and the two test scripts, nothing else.
VP="${VIEWPORT:-1440x900}"   # window of the Command tester, e.g. 390x844 for a phone
set -uo pipefail
mkdir -p results/command
BRIEF_FILE=${BRIEF:-briefs/command.md}
VIDEO=""
RECORDING=""
# Recording needs Playwright's own ffmpeg: without it every browser call fails, so no ffmpeg means no video, not no test
if [ "${RECORD_VIDEO:-false}" = true ] && ! npx -y playwright-core@1.66.0-alpha-2026-11-18 install ffmpeg; then
  echo "::warning::ffmpeg could not be installed: the Command test runs without video"
  RECORD_VIDEO=false
fi
if [ "${RECORD_VIDEO:-false}" = true ]; then
  mkdir -p results/command/video
  printf '{"browser":{"contextOptions":{"recordVideo":{"dir":"%s","size":{"width":${VP%x*},"height":${VP#*x}}}}}}' \
    "$PWD/results/command/video" > "$RUNNER_TEMP/browser.json"
  RECORDING=",\"--config\",\"$RUNNER_TEMP/browser.json\""
  VIDEO=" The browser is being recorded: after the last screenshot call browser_close (the video is saved only then), then write the report."
  date +%s > results/command/video/start.txt
  # The recording starts with the browser, not with the agent: note when Chrome appears
  ( for _ in $(seq 1 600); do pgrep -f -- --remote-debugging-pipe >/dev/null && { date +%s > results/command/video/start.txt; break; }; sleep 1; done ) &
  WATCH=$!
fi
cat > "$RUNNER_TEMP/mcp.json" <<JSON
{"mcpServers":{"playwright":{"command":"playwright-mcp","args":["--headless","--isolated","--browser","chrome","--viewport-size","$VP","--caps","vision","--output-dir","$PWD/results/command"$RECORDING]}}}
JSON
claude -p "Read $BRIEF_FILE, then do the mission until the final report.$VIDEO" \
  --model "${MODEL:-sonnet}" --max-turns 600 --output-format json --tools "Read,Write,Edit,Bash" \
  --mcp-config "$RUNNER_TEMP/mcp.json" --strict-mcp-config \
  --allowedTools "mcp__playwright,Bash(bash scripts/commander.sh:*),Bash(python3 scripts/live.py:*),Bash(bash scripts/simulate.sh:*),Bash(sleep:*),Bash(ls:*),Read(briefs/**),Read(results/**),Write(./results/**),Edit(./results/**)" \
  > results/agent-output.json 2> results/agent-errors.txt
CODE=$?
[ -n "${WATCH:-}" ] && kill "$WATCH" 2>/dev/null
python3 scripts/agent_status.py results/agent-output.json results/agent-errors.txt command || true
if [ "${NAME:-command}" != command ]; then mv results/command "results/$NAME"; fi
echo "Agent finished (exit $CODE)"
