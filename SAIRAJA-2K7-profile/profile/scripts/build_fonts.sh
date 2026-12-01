#!/usr/bin/env bash
# Builds the subset WOFF2 fonts that render_cards.py embeds into the cards.
# Cormorant Garamond, Inter and IBM Plex Mono (all SIL OFL 1.1) come from the fontsource npm packages.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p fonts fonttmp
(cd fonttmp && npm init -y >/dev/null 2>&1 && npm i --silent @fontsource/cormorant-garamond @fontsource/inter @fontsource/ibm-plex-mono)
SRC=fonttmp/node_modules/@fontsource
U="U+0020-007E,U+00B7,U+2013,U+2014,U+2018,U+2019,U+201C,U+201D,U+2192,U+2197,U+25B8,U+2022,U+2026,U+00D7,U+2032,U+2191"
sub() { pyftsubset "$1" --unicodes="$U" --flavor=woff2 --layout-features='kern,liga,lnum,tnum' --output-file="fonts/$2.woff2"; }
sub $SRC/cormorant-garamond/files/cormorant-garamond-latin-500-normal.woff2 serif-500
sub $SRC/cormorant-garamond/files/cormorant-garamond-latin-600-normal.woff2 serif-600
sub $SRC/cormorant-garamond/files/cormorant-garamond-latin-500-italic.woff2 serif-500i
sub $SRC/inter/files/inter-latin-400-normal.woff2 sans-400
sub $SRC/inter/files/inter-latin-500-normal.woff2 sans-500
sub $SRC/inter/files/inter-latin-600-normal.woff2 sans-600
sub $SRC/ibm-plex-mono/files/ibm-plex-mono-latin-400-normal.woff2 mono-400
sub $SRC/ibm-plex-mono/files/ibm-plex-mono-latin-500-normal.woff2 mono-500
rm -rf fonttmp
echo "fonts built:"; ls -la fonts
