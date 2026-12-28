#!/usr/bin/env bash
# AutoHire launcher — starts the companion server, which opens your browser
# automatically to http://localhost:8000/AutoHire.html.
#
# Usage:   bash start.sh            (default port 8000)
#          bash start.sh 8080       (different port)
#          bash start.sh -n         (don't auto-open a browser)
#
# IMPORTANT: do NOT open download/AutoHire.html by double-clicking it (file://) —
# Deep Match and live jobs only work through the URL the server prints above.
set -e
cd "$(dirname "$0")"
python3 scripts/server.py "$@"
