#!/bin/sh
set -eu
cd "$(dirname "$0")"
export QT_QPA_PLATFORM=offscreen
dbus-run-session -- /usr/bin/python3 -u -B test.py
exec dbus-run-session -- /usr/bin/python3 -u -B test_desktop.py
