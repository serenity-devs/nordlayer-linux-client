#!/bin/sh
# Build only committed files, using the same source archive we distribute.
set -eu
cd "$(dirname "$0")"
commit=$(git rev-parse --verify HEAD)
version=$(git show "$commit:VERSION")
dpkg --validate-version "$version"
name=vpn-tray-for-nordlayer
prefix="$name-$version"
archive="${name}_$version.tar.gz"
deb="${name}_${version}_all.deb"
rpm="$prefix-1.noarch.rpm"
mkdir -p dist
work=$(mktemp -d dist/.build.XXXXXXXX)
trap 'rm -rf "$work"' EXIT
mkdir "$work/out"
git archive --prefix="$prefix/" --format=tar.gz -o "$work/out/$archive" "$commit"
tar -xzf "$work/out/$archive" -C "$work"
(
    cd "$work/$prefix"
    ./test.sh
    ./build.sh
    ./build-rpm.sh
    ./check-release.sh --rpm
    mv "dist/$deb" "dist/$rpm" ../out/
)
(
    cd "$work/out"
    sha256sum "$deb" "$rpm" "$archive" > SHA256SUMS
    sha256sum --strict -c SHA256SUMS
)
mkdir -p dist/release
mv "$work/out/$deb" "$work/out/$rpm" "$work/out/$archive" "$work/out/SHA256SUMS" dist/release/
