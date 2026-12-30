#!/bin/bash
# Download sequences from the public folder linked in the authors' README. No account is needed: the shared link itself
# sets the session cookie that the download needs.
# Usage: fetch_data.sh <target folder> S0 [S1 ... S5 scene1 scene2]     (S0: 326 MB, all eight: 2.6 GB)
set -euo pipefail
OUT=$1; shift
LINK='https://uniluxembourg-my.sharepoint.com/:f:/g/personal/saad_ejaz_uni_lu/EmyhDvV4eBJAgq74EzDMlt8BoUR8NowcpOXPU-A05GPakQ?e=IIc1Dd'
SITE='https://uniluxembourg-my.sharepoint.com/personal/saad_ejaz_uni_lu'
AGENT='Mozilla/5.0 (X11; Linux x86_64)'
mkdir -p "$OUT"
JAR=$(mktemp)
curl -fsSL -c "$JAR" -A "$AGENT" -o /dev/null "$LINK"
for s in "$@"; do
    curl -fsS --retry 3 -b "$JAR" -A "$AGENT" -o "${OUT:?}/${s:?}.zip" \
        "$SITE/_layouts/15/download.aspx?SourceUrl=/personal/saad_ejaz_uni_lu/Documents/datasets/PRENOM/$s.zip"
    mkdir -p "$OUT/$s"
    unzip -q -o "$OUT/$s.zip" -x '*.blend' '*.blend1' -d "$OUT/$s"
    rm "${OUT:?}/${s:?}.zip"
    echo "[data] $s: $(dirname "$(find "$OUT/$s" -name config.yaml | head -1)")"
done
