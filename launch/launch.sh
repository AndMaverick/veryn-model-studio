#!/bin/bash
# Veryn Model Studio launcher. Safe to run repeatedly: each step is skipped when already done.
cd "$(dirname "$0")/.." || exit 1
ROOT="$(pwd)"
export STUDIO_HOME="${STUDIO_HOME:-$HOME/Veryn Model Studio Data}"
PORT="${STUDIO_PORT:-8765}"
LOG="$STUDIO_HOME/studio.log"
mkdir -p "$STUDIO_HOME"
say() { printf '\n== %s  [%s]\n' "$1" "$(date +%H:%M:%S)"; }
fail() {
  printf '\nStudio could not start.\n%s\n' "$1"
  printf 'More detail is in: %s\n' "$LOG"
  [ -z "$STUDIO_NO_DIALOG" ] && command -v osascript >/dev/null && osascript -e "display dialog \"Studio could not start. $1\" buttons {\"OK\"} with icon caution" >/dev/null 2>&1
  exit 1
}
say "Preparing the Python tool (first launch only)"
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null; then
  curl -LsSf https://astral.sh/uv/install.sh | sh >> "$LOG" 2>&1 || fail "The Python tool uv could not be installed. Check the internet connection and try again."
  export PATH="$HOME/.local/bin:$PATH"
fi
[ -d "$ROOT/.venv" ] || uv venv --python 3.11 "$ROOT/.venv" >> "$LOG" 2>&1 || fail "A Python environment could not be created. Check the internet connection and try again."
VPY="$ROOT/.venv/bin/python"
say "Checking this computer"
"$VPY" "$ROOT/scripts/preflight.py" > "$STUDIO_HOME/preflight.txt" 2>&1; rc=$?
cat "$STUDIO_HOME/preflight.txt"
[ $rc -ne 0 ] && fail "$(tr '\n' ' ' < "$STUDIO_HOME/preflight.txt")"
if grep -q ALREADY_RUNNING "$STUDIO_HOME/preflight.txt"; then open "http://127.0.0.1:$PORT" 2>/dev/null; exit 0; fi
say "Installing the required packages (first launch only)"
if [ ! -f "$ROOT/.venv/.deps-installed" ] || ! cmp -s "$ROOT/requirements.txt" "$ROOT/.venv/.deps-installed"; then
  uv pip install --python "$VPY" -r "$ROOT/requirements.txt" >> "$LOG" 2>&1 || fail "The required packages could not be installed. Check the internet connection and try again."
  cp "$ROOT/requirements.txt" "$ROOT/.venv/.deps-installed"
fi
say "Getting the base model (first launch only, resumes if interrupted)"
"$ROOT/.venv/bin/python" "$ROOT/scripts/fetch_model.py" 2>&1 | tee -a "$LOG"; rc=${PIPESTATUS[0]}
[ $rc -ne 0 ] && fail "The base model could not be downloaded or verified. Check the internet connection and try again; the download resumes."
say "Starting Studio"
nohup "$ROOT/.venv/bin/python" -m studio.server --warm >> "$LOG" 2>&1 &
echo $! > "$STUDIO_HOME/studio.pid"
for i in $(seq 1 60); do
  curl -sf "http://127.0.0.1:$PORT/api/health" >/dev/null 2>&1 && break
  sleep 1
done
curl -sf "http://127.0.0.1:$PORT/api/health" >/dev/null 2>&1 || fail "Studio did not start. See the log for the reason."
echo "Studio is running at http://127.0.0.1:$PORT"
[ -z "$STUDIO_NO_BROWSER" ] && open "http://127.0.0.1:$PORT" 2>/dev/null
exit 0
