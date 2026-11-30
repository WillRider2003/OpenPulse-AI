#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -eq 0 ]; then
    set -- update-portal
fi
exec python3 "$(dirname "$0")/setup.py" "$@"
