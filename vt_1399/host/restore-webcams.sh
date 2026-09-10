#!/bin/bash
set -e
HERE=$(dirname "$(readlink -f "$0")")
MOONRAKER=${MOONRAKER:-http://127.0.0.1:7125}
python3 - "$HERE/webcams.json" "$MOONRAKER" <<PY
import json, sys, urllib.request
cams = json.load(open(sys.argv[1]))
base = sys.argv[2]
for c in cams:
    req = urllib.request.Request(
        base + "/server/webcams/item",
        data=json.dumps(c).encode(),
        headers={"Content-Type": "application/json"},
        method="POST")
    with urllib.request.urlopen(req) as r:
        w = json.load(r)["result"]["webcam"]
        print("restored:", w["name"], "|", w["service"])
PY
