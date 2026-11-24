#!/bin/bash
H="${STUDIO_HOME:-$HOME/Veryn Model Studio Data}"
if [ -f "$H/studio.pid" ]; then kill "$(cat "$H/studio.pid")" 2>/dev/null && echo "Studio stopped." || echo "Studio was not running."; rm -f "$H/studio.pid"; else echo "Studio was not running."; fi
