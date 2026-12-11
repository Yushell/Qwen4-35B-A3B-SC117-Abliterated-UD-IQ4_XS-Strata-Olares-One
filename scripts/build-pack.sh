#!/bin/sh
# Build the Strata q4_lite pack for Qwen4-35B-A3B SC117 abliterated UD-IQ4_XS.
#
# The recipe serves shard 1 of SC117/Qwen4-35B-A3B-abliterated-UD-GGUF,
# prepared as a 40-block trunk view and packed with the stock Strata tools.
# Shard 2 is the stock Unsloth UD-IQ4_XS PLE shard and is byte-identical to
# the SC117 copy, so only one shard 2 is downloaded.
set -eu

DATA="${STRATA_DATA:-/var/lib/strata-data}"
ROOT="${STRATA_ROOT:-/opt/strata/components}"
CTL="$ROOT/control/0.1.78"
PY="$CTL/python/bin/python3.12"

ABL="$DATA/models/qwen4-35b-a3b-abliterated"
BASE="$DATA/models/qwen4-35b-a3b"
PACK="$DATA/packs/qwen4-35b-a3b-abliterated-ud-iq4_xs"

SHARD1="$ABL/Qwen4-35B-A3B-abliterated-UD-IQ4_XS-00001-of-00002.gguf"
SHARD2="$BASE/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf"
MMPROJ="$BASE/mmproj-BF16.gguf"
TRUNK="$ABL/trunk40-abliterated-UD-IQ4_XS.gguf"
PROFILE="$BASE/expert-profile-40x256.bin"

mkdir -p "$ABL" "$BASE" "$DATA/packs"

if [ ! -f "$SHARD1" ]; then
    hf download SC117/Qwen4-35B-A3B-abliterated-UD-GGUF \
        --include "UD-IQ4_XS/Qwen4-35B-A3B-abliterated-UD-IQ4_XS-00001-of-00002.gguf" \
        --local-dir "$ABL"
    if [ -f "$ABL/UD-IQ4_XS/Qwen4-35B-A3B-abliterated-UD-IQ4_XS-00001-of-00002.gguf" ]; then
        mv "$ABL/UD-IQ4_XS/Qwen4-35B-A3B-abliterated-UD-IQ4_XS-00001-of-00002.gguf" "$SHARD1"
    fi
fi

if [ ! -f "$SHARD2" ] || [ ! -f "$MMPROJ" ]; then
    hf download unsloth/Qwen4-35B-A3B-GGUF \
        --include "UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf" "mmproj-BF16.gguf" \
        --local-dir "$BASE"
    if [ -f "$BASE/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf" ]; then
        mv "$BASE/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf" "$SHARD2"
    fi
fi

printf '%s  %s\n' \
    "ba74a00bd2cecd3c64af682668fc7d28175765f769c020b8026a37d998c0b50e" "$SHARD1" \
    "419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4" "$SHARD2" \
    "db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e" "$MMPROJ" \
    | sha256sum -c -

if [ ! -f "$PROFILE" ]; then
    ( cd "$CTL" && "$PY" -c "from strata_control.qwen4_family import write_uniform_profile; write_uniform_profile('$PROFILE')" )
fi

if [ ! -f "$TRUNK" ]; then
    ( cd "$CTL" && "$PY" tools/qwen4_split_gguf.py --gguf "$SHARD1" --out "$TRUNK" )
fi

if [ -e "$PACK" ]; then
    echo "pack already exists: $PACK"
    echo "move it aside before rebuilding"
    exit 1
fi

( cd "$CTL" && "$PY" tools/iq_pack.py --gguf "$TRUNK" --out "$PACK" --compat-bf16 --skip-experts )

echo "pack: $PACK"
du -sh "$PACK" "$TRUNK" "$SHARD1" "$SHARD2" "$MMPROJ"
sha256sum "$SHARD1" "$TRUNK"
