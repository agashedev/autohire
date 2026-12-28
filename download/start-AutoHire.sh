#!/usr/bin/env bash
# ============================================================================
#  AutoHire — one-click launcher (macOS / Linux)
#  Double-click this file, or run in a terminal:  bash start-AutoHire.sh
#
#  It finds Python, starts the companion server, waits until it is ready,
#  and opens AutoHire in your browser. Leave this window open while you use
#  the tool; close it (or press Ctrl+C) to stop the server.
# ============================================================================

PORT="${1:-8000}"

# --- locate the project root (walk up from this file until we find scripts/server.py) ---
SELF="$(cd "$(dirname "$0")" && pwd)"
ROOT=""
D="$SELF"
i=0
while [ "$i" -lt 6 ]; do
  if [ -f "$D/scripts/server.py" ]; then ROOT="$D"; break; fi
  D="$(dirname "$D")"; i=$((i + 1))
done
if [ -z "$ROOT" ]; then
  echo "✗ Could not find scripts/server.py."
  echo "  Keep this launcher inside the project folder (or a subfolder of it) and try again."
  echo ""
  read -r -p "Press Enter to close…"
  exit 1
fi
cd "$ROOT" || { echo "✗ Cannot enter $ROOT"; read -r -p "Press Enter to close…"; exit 1; }

# --- find Python 3 ---
PY=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "✗ Python 3 was not found on this machine."
  echo "  Install it from https://www.python.org/downloads/ and run this launcher again."
  echo ""
  read -r -p "Press Enter to close…"
  exit 1
fi

URL="http://localhost:$PORT/AutoHire.html"

# --- probe helper: is the server answering /ping? (curl if present, else python) ---
probe() {
  if command -v curl >/dev/null 2>&1; then
    curl -s -o /dev/null --max-time 1 "http://localhost:$PORT/ping" 2>/dev/null
  else
    "$PY" -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:$PORT/ping',timeout=1).status==200 else 1)" 2>/dev/null
  fi
}

# --- already running? just open the browser and exit ---
if probe; then
  echo "✓ AutoHire is already running on port $PORT — opening your browser."
  (command -v open     >/dev/null 2>&1 && open     "$URL") || \
  (command -v xdg-open >/dev/null 2>&1 && xdg-open "$URL") || \
  echo "  Open this URL manually: $URL"
  sleep 2
  exit 0
fi

# --- start the server (we open the browser ourselves once it is ready) ---
echo "🧞  Starting AutoHire…"
echo "   Python:   $PY"
echo "   Project:  $ROOT"
echo "   Port:     $PORT"
echo ""
echo "   Starting the server (a moment, please)…"
"$PY" scripts/server.py "$PORT" --no-browser &
SERVER_PID=$!

# --- wait for the server to be ready (up to ~20s) ---
READY=0
i=0
while [ "$i" -lt 40 ]; do
  if probe; then READY=1; break; fi
  sleep 0.5
  printf "."
  i=$((i + 1))
done
echo ""

if [ "$READY" = "1" ]; then
  echo "✓ Server ready — opening AutoHire in your browser."
  echo "   URL: $URL"
  (command -v open     >/dev/null 2>&1 && open     "$URL") || \
  (command -v xdg-open >/dev/null 2>&1 && xdg-open "$URL") || \
  echo "  Open this URL manually: $URL"
else
  echo "✗ The server didn't become ready in time. See the messages above for details."
  kill "$SERVER_PID" 2>/dev/null
  read -r -p "Press Enter to close…"
  exit 1
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  AutoHire is running.  Keep this window open while you use it."
echo "  To stop the server: close this window, or press Ctrl+C."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# block until the server exits (Ctrl+C / closing the window stops it)
wait "$SERVER_PID"
