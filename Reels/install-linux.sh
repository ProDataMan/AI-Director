#!/bin/bash
set -eu
cd "$(dirname "$0")"
sudo apt-get update
sudo apt-get install -y python3 ffmpeg fonts-dejavu-core avahi-daemon avahi-utils qrencode bluez python3-dbus python3-gi
sudo systemctl enable --now avahi-daemon
/usr/bin/python3 -c 'import ssl; print("Wireless ready" if getattr(ssl,"HAS_PSK",False) else "Local editing only. Transfers need Python 3.13+ with TLS PSK")'
/usr/bin/python3 -m unittest test_linux
/usr/bin/python3 dashboard.py --doctor
