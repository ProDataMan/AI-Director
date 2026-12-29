#!/bin/bash
# Installs only what AI Director needs and is missing, then checks the result.
# Debian 13 and Ubuntu 22.04+ derivatives (Ubuntu, Pop!_OS, Mint). Review before running.
# Usage: bash install-linux.sh [--yes]   (--yes accepts the Python 3.13 PPA prompt)
set -eu
cd "$(dirname "$0")"
assume_yes=0
[ "${1:-}" = "--yes" ] && assume_yes=1

has_psk() {
    "$1" -c 'import ssl, sys; sys.exit(0 if sys.version_info >= (3, 13) and getattr(ssl, "HAS_PSK", False) else 1)' 2>/dev/null
}
find_psk_python() {
    for c in /usr/bin/python3 python3.14 python3.13; do
        p=$(command -v "$c" 2>/dev/null) || continue
        if has_psk "$p"; then echo "$p"; return 0; fi
    done
    return 1
}
missing_packages() {
    for p in "$@"; do
        dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'ok installed' || echo "$p"
    done
}

# 1. Distribution packages
need=$(missing_packages python3 ffmpeg fonts-dejavu-core avahi-daemon avahi-utils qrencode bluez python3-dbus python3-gi)
if [ -n "$need" ]; then
    echo "Installing: $need"
    sudo apt-get update
    # shellcheck disable=SC2086
    sudo apt-get install -y $need
else
    echo "Distribution packages already installed."
fi

# 2. Python 3.13+ with TLS PSK (needed for wireless phone transfers)
if py=$(find_psk_python); then
    echo "Wireless-ready Python: $py"
else
    . /etc/os-release
    if [ -n "${UBUNTU_CODENAME:-}" ]; then
        echo "System Python $(/usr/bin/python3 -V 2>&1 | cut -d' ' -f2) lacks TLS PSK. Python 3.13 is available from the deadsnakes PPA (ppa:deadsnakes/ppa, free, third party)."
        answer=n
        if [ "$assume_yes" = 1 ]; then answer=y; else read -r -p "Add the PPA and install python3.13? [y/N] " answer || true; fi
        if [ "$answer" = y ] || [ "$answer" = Y ]; then
            extra=$(missing_packages software-properties-common)
            # shellcheck disable=SC2086
            [ -n "$extra" ] && sudo apt-get install -y $extra
            sudo add-apt-repository -y ppa:deadsnakes/ppa
            sudo apt-get update
            sudo apt-get install -y python3.13
        fi
    fi
    py=$(find_psk_python) || py=""
fi

# 3. Services
if ! systemctl is-active --quiet avahi-daemon; then
    sudo systemctl enable --now avahi-daemon
fi

# 4. Checks
if [ -n "$py" ]; then
    echo "Wireless ready with $py. Launch with: $py studio.py laptop"
    "$py" -c 'import dbus, gi' 2>/dev/null || echo "Note: $py cannot import dbus/gi, so optional Bluetooth discovery is unavailable. Wi-Fi discovery works."
else
    py=/usr/bin/python3
    echo "Local editing only. Transfers need Python 3.13+ with TLS PSK"
fi
"$py" -m unittest test_linux
"$py" dashboard.py --doctor
