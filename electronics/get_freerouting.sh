#!/bin/bash
# Download Freerouting, the autorouter that build.sh lays the tracks with, into
# electronics/tools/freerouting/ (not in git).  It brings its own Java.
#
# This is the 64-bit Linux build.  On another system, install Freerouting from
# https://github.com/freerouting/freerouting/releases and set FREEROUTING to
# its launcher or to its .jar file (the .jar needs Java 25 on the PATH).
set -euo pipefail
version=2.6.0
sha256=11c8ef301fbb6fc1f62da4be629bb663acd57ae55d4f8fbe54d4b9bb1b071ed5
name="freerouting-$version-linux-x64"
tools="$(cd "$(dirname "$0")" && pwd)/tools"
if [ -x "$tools/freerouting/bin/freerouting" ] && [ "$(cat "$tools/freerouting/VERSION" 2>/dev/null)" = "$version" ]; then
    echo "Freerouting $version is already in $tools/freerouting"
    exit 0
fi
mkdir -p "$tools/dl"
zip="$tools/dl/$name.zip"
if ! echo "$sha256  $zip" | sha256sum --check --status 2>/dev/null; then
    curl -fL --progress-bar -o "$zip" "https://github.com/freerouting/freerouting/releases/download/v$version/$name.zip"
    echo "$sha256  $zip" | sha256sum --check --status || { echo "$zip: wrong checksum" >&2; exit 1; }
fi
rm -rf "$tools/freerouting" "$tools/$name"
unzip -q "$zip" -d "$tools"
mv "$tools/$name" "$tools/freerouting"
echo "$version" > "$tools/freerouting/VERSION"
echo "Freerouting $version is in $tools/freerouting"
