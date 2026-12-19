#!/bin/sh
set -eu
cd "$(dirname "$0")"
export QT_QPA_PLATFORM=offscreen
/usr/bin/python3 -u -B test_updates.py
dbus-run-session -- /usr/bin/python3 -u -B test_installer.py
dbus-run-session -- /usr/bin/python3 -u -B test.py
dbus-run-session -- /usr/bin/python3 -u -B test_rc.py
exec dbus-run-session -- /usr/bin/python3 -u -B test_desktop.py
