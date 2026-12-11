#!/bin/sh
# Run the serving contract and the 60K depth needle.
# Set LANE_URL to the lane root, for example http://127.0.0.1:8001.
set -eu

URL="${LANE_URL:-http://127.0.0.1:8001}"
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

python3 "$HERE/contract.py" --url "$URL" --ctx 1048576
python3 "$HERE/needle.py" --url "$URL"
