#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
output=$(python3 resolve_fixture.py)
open "$output"
open "$output/CHECK.txt"
