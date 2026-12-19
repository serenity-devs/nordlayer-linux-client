Name: vpn-tray-for-nordlayer
Version: %{app_version}
Release: 1
Summary: Unofficial desktop tray controller for the NordLayer Linux client
License: GPL-3.0-only AND CC0-1.0
URL: https://github.com/serenity-devs/nordlayer-linux-client
BuildArch: noarch
Requires: /usr/bin/python3
Requires: (/usr/bin/gpgv or /usr/bin/gpgv2)
Requires: (python3-pyqt6-base or python3-PyQt6)
Requires: (python3-dbus or python3-dbus-python)
Requires: python3-pexpect
Requires: (qt6-qtsvg or libQt6Svg6)
Recommends: PackageKit

%description
Control the separately installed NordLayer CLI from your desktop tray.
This independent application does not include the VPN client.

%install
cd "%{app_source}"
sh packaging/install.sh "%{buildroot}"

%files
/usr/bin/%{name}
/usr/lib/%{name}
/usr/share/applications/%{name}.desktop
/usr/share/icons/hicolor/scalable/apps/%{name}.svg
/usr/share/metainfo/io.github.serenity_devs.nordlayer_linux_client.metainfo.xml
/usr/share/doc/%{name}
