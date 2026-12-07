#!/bin/bash
cd "$(dirname "$0")"
bash scripts/build-mac.sh
status=$?
if [[ $status -ne 0 ]]; then printf '\nBuild stopped (exit %s). Keep this window open and share the last error lines.\n' "$status"; fi
read -r -p 'Press Return to close this window. '
exit "$status"
