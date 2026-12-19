# VPN Tray for NordLayer

**0.9.0 RC1** · [Español](../README.md) · [Report an issue](https://github.com/serenity-devs/nordlayer-linux-client/issues)

An independent, unofficial Linux desktop interface for the NordLayer command-line client. A NordLayer account and the [official Linux client](https://help.nordlayer.com/docs/installing-on-linux) are required to connect. The VPN software is installed separately.

![Connection panel with sample data](screenshots/connected-en.png)

## Downloads

| System | GitHub release assets |
|---|---|
| Ubuntu or Debian | [Download DEB](https://github.com/serenity-devs/nordlayer-linux-client/releases) · `_all.deb` |
| Fedora or openSUSE Tumbleweed | [Download RPM](https://github.com/serenity-devs/nordlayer-linux-client/releases) · `.noarch.rpm` |

Verify the [signed checksums](FIRMAS.md) before installation. Substitute the actual filename in the examples below.

## Install and run

Choose the package for your distribution from [Releases](https://github.com/serenity-devs/nordlayer-linux-client/releases). The development branch can be ahead of the published version. Starting with 0.6.0, the same desktop app is available as a DEB or an unsigned noarch RPM.

**Fedora**

    sudo dnf install ./vpn-tray-for-nordlayer-0.9.0-1.noarch.rpm

**openSUSE Tumbleweed**

    sudo zypper install ./vpn-tray-for-nordlayer-0.9.0-1.noarch.rpm

Check downloads against SHA256SUMS. Remove the app with `sudo dnf remove vpn-tray-for-nordlayer` or `sudo zypper remove vpn-tray-for-nordlayer`.

[CI](https://github.com/serenity-devs/nordlayer-linux-client/actions/workflows/release.yml) targets Ubuntu 24.04 and 26.04, Debian 13, Fedora 44 and Tumbleweed on AMD64 and ARM64, Fedora 43 on AMD64, and Debian 12 on AMD64, i386 and emulated ARMv7. These tests use a simulated client and an offscreen display. Real VPN use has been tested on Ubuntu AMD64 with KDE Plasma.

**Ubuntu and Debian**

From the download directory, run `sudo apt install ./vpn-tray-for-nordlayer_0.9.0_all.deb`. Launch VPN Tray for NordLayer from your desktop menu as a regular user. If the official client is missing, follow the installation guide and click **Refresh**.

Sign in, complete your organization's authentication steps and select a private or shared gateway. The app remembers your choice. Selecting a different gateway takes effect on your next connection.

The command is `vpn-tray-for-nordlayer`. When replacing the legacy `nordlayer-tray` package, disable its autostart and quit the old interface first. Changing the package name resets the interface preferences. The official client session is unchanged.

## Desktop controls

- On Plasma, left or middle click opens the panel. Right click connects or disconnects without asking for confirmation.
- Other desktops use a Qt tray menu when available. Without a tray, closing the window minimizes it. Click **Quit app** to exit. Exiting the app leaves the VPN unchanged.
- Press **F1** for help. **Preferences** controls language, autostart, notifications and privacy.

In **Preferences**, click **Check for updates** to check the latest 100 releases. Stable releases are checked by default. You can include beta releases and opt into daily checks while the app is running. Click **Save** to keep your choices. Daily checks only notify you. GitHub receives the request and your outgoing IP address, without your VPN account details.

Choose **Release notes** to read the changes. The size shown is for your installer. Starting with 0.6.2, **Update now** checks the detached OpenPGP signature of SHA256SUMS using the bundled project key, then checks the matching file and metadata before requesting installation through PackageKit. Missing or invalid signatures block installation. Release notes are displayed as plain text and are not signed.

The RPM and DEB do not carry native package signatures. For manual installation, verify the [signed checksums](FIRMAS.md) first. Versions before 0.6.1 need a manual upgrade. Version 0.6.1 checks SHA-256 only. Updating the interface preserves your preferences and does not request a VPN disconnect.

![Preferences](screenshots/preferences-en.png)

## Status and troubleshooting

An amber shield and activity bar indicate an operation in progress. After six seconds, the panel shows elapsed time. Some trays show only a static icon.

![Connecting to a sample gateway](screenshots/activity-en.png)

Checks run every 15 seconds while connected and 30 while disconnected in the background, or every 8 seconds with the panel open. During transitions the interval is 2 seconds. It is 30 seconds when signed out and 2 minutes when the client is missing. Checks never overlap. NetworkManager and systemd-logind can trigger checks after network changes and resume. Both are optional.

- **Missing icon?** Check hidden icons or launch the app again to restore the panel.
- **Still waiting?** Run `nordlayer status` to confirm the connection before relying on it.
- **Missing RC1?** Enable beta releases. If PackageKit is unavailable, install the verified package manually.

## Privacy and support

The selected gateway ID and preferences are stored in the user's Qt configuration. The organization ID is a command argument. Passwords and verification codes are sent to the interactive client without being added to command arguments or saved by this interface. Privacy mode hides account, organization, network and IP in the panel. Gateway and protocol remain visible. Never include sign-in links or credentials in issue reports.

The reference desktop is KDE Plasma 6 on Ubuntu. Other desktop integrations have been tested with simulations only. To remove the app, disable autostart, quit and run `sudo apt remove vpn-tray-for-nordlayer`.

## License

This independent project is not affiliated with or endorsed by NordLayer. Its code, original icons, screenshots and documentation use [GPL-3.0-only](../LICENSE). Only the AppStream XML is covered by [CC0-1.0](../LICENSES/CC0-1.0.txt). The proprietary NordLayer client is not bundled.
