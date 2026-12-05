#!/bin/sh
# Bench wrapper for the Qwen4-35B-A3B SC117 abliterated UD-IQ4_XS lane.
# Set LLMAPIBENCH to the llmapibenchmark binary, or keep it on PATH.
set -eu

URL="${LANE_URL:-http://127.0.0.1:8001/v1}"
MODEL="${MODEL:-qwen4-35b-a3b-ud-iq4_xs}"
BENCH="${LLMAPIBENCH:-$HOME/Tools/LLM Benchmark/llmapibenchmark_linux_amd64}"
OUT="${1:-bench-$(date +%Y%m%d-%H%M%S)}"

if [ ! -x "$BENCH" ]; then
    echo "llmapibenchmark not found at: $BENCH" >&2
    echo "Set LLMAPIBENCH to the binary path." >&2
    exit 1
fi

mkdir -p "$OUT"
cd "$OUT"
"$BENCH" --base-url "$URL" --model "$MODEL" --concurrency 1,2,4,8 > run.log 2>&1
echo "benchmark complete: $OUT"
echo "summary: $OUT/API_Throughput_${MODEL}.md"
