#!/bin/sh
set -eu
umask 022
cd "$(dirname "$0")"
version=$(cat VERSION)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p dist
rpmbuild -bb --define "_topdir $work" --define "app_source $PWD" \
    --define "app_version $version" packaging/vpn-tray.spec
mv "$work/RPMS/noarch/vpn-tray-for-nordlayer-$version-1.noarch.rpm" dist/
