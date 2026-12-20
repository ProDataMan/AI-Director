#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p "$HOME/Movies/AI Director/Inbox"
open "$HOME/Movies/AI Director/Inbox"
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
swiftc Nearby.swift PackageWriter.swift Receiver.swift -o "$dir/Receiver"
"$dir/Receiver"
