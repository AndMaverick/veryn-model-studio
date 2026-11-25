#!/bin/bash
# Double-click this file to start Veryn Model Studio.
cd "$(dirname "$0")" || exit 1
bash launch/launch.sh
rc=$?
echo
if [ $rc -eq 0 ]; then
  echo "You can close this window. Studio keeps running. To stop it, double-click 'Stop Veryn Model Studio.command'."
else
  echo "Studio did not start. Read the message above, fix it, and double-click this file again. You can close this window."
fi
exit $rc
