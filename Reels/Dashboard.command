#!/bin/bash
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v python3 >/dev/null; then
    echo "Install Python 3 before opening AI Director."
    exit 1
fi
exec python3 "$(dirname "$0")/dashboard.py" "$@"
