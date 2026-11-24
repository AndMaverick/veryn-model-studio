#!/bin/bash
# Builds "Veryn Model Studio.app", a double-clickable wrapper that opens the launcher in Terminal.
cd "$(dirname "$0")/.." || exit 1
ROOT="$(pwd)"
rm -rf "Veryn Model Studio.app"
osacompile -o "Veryn Model Studio.app" -e "tell application \"Terminal\" to do script \"bash '$ROOT/Launch Veryn Model Studio.command'\"" -e 'tell application "Terminal" to activate'
echo "Built: $ROOT/Veryn Model Studio.app"
