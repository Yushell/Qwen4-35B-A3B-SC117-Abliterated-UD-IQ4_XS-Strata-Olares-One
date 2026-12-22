#!/bin/bash
# qwen4-abliterated.sh: supervised launcher for the Qwen4-35B-A3B SC117
# abliterated UD-IQ4_XS lane on Strata 0.1.89 q4_lite (control 0.1.89).
#
# Responsibilities beyond a bare ExecStart:
#   1. Fail the unit if the model did not load the way the lane needs it:
#      engine VRAM below a floor, or the process tree's RSS below the resident
#      expert floor.
#   2. Enforce a hard whole-GPU memory ceiling. The engine sizes its own expert
#      cache, so the supervisor kills the server if total GPU use (this card
#      also drives the display) exceeds VRAM_CAP_MIB twice in a row.
#   3. Keep the system temp dir. Long-lived servers must not inherit an agent
#      scratch TMPDIR that gets pruned.
#   4. Stop the server before the engine, so that sessions reach the SSD tier.
#
# The engine and vision reader are children of serve/server.py, so every check
# walks the process tree. Measuring the Python wrapper alone would pass garbage.
set -u

export TMPDIR=/tmp TMP=/tmp TEMP=/tmp

ENV_FILE="${QWEN4_ENV:-$HOME/.config/qwen4-abliterated.env}"
# shellcheck source=/dev/null
source "$ENV_FILE"

STRATA_ROOT="${STRATA_ROOT:-$HOME/.local/share/strata/components}"
CONFIG="${CONFIG:?CONFIG must be set in $ENV_FILE}"
PORT="${PORT:-8001}"
VRAM_CAP_MIB="${VRAM_CAP_MIB:-23700}"
VRAM_FLOOR_MIB="${VRAM_FLOOR_MIB:-14000}"
RSS_FLOOR_GIB="${RSS_FLOOR_GIB:-32}"
READY_TIMEOUT_S="${READY_TIMEOUT_S:-900}"
STOP_TIMEOUT_S="${STOP_TIMEOUT_S:-45}"

if [ -n "${STRATA_API_KEY:-}" ] && [ "$STRATA_API_KEY" != "none" ]; then
    export STRATA_API_KEY
fi

STATE_DIR="$HOME/.local/state/qwen4-abliterated"
mkdir -p "$STATE_DIR"
LOG="$STATE_DIR/server.log"
GUARD_LOG="$STATE_DIR/supervisor.log"

CONTROL_DIR="$STRATA_ROOT/control/0.1.89"
PY="$CONTROL_DIR/python/bin/python3.12"

if [ ! -x "$PY" ]; then
    echo "$(date -Is) FAIL: no control Python at $PY" >> "$GUARD_LOG"
    exit 1
fi
if [ ! -f "$CONFIG" ]; then
    echo "$(date -Is) FAIL: config not found: $CONFIG" >> "$GUARD_LOG"
    exit 1
fi

engine_pids() {
    local p
    for p in $(pgrep -P "$SERVER_PID" 2>/dev/null); do
        echo "$p"
        pgrep -P "$p" 2>/dev/null
    done
}

tree_rss_gib() {
    local pid total=0 rss
    for pid in "$SERVER_PID" $(engine_pids); do
        rss=$(ps -o rss= -p "$pid" 2>/dev/null | tr -dc '0-9')
        total=$(( total + ${rss:-0} ))
    done
    echo $(( total / 1024 / 1024 ))
}

engine_vram_mib() {
    nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader,nounits 2>/dev/null \
        | awk -v pids=" $(engine_pids | tr '\n' ' ') " '
            { gsub(/,/,""); if (index(pids, " " $1 " ") > 0) s += $2 }
            END { print s + 0 }'
}

echo "$(date -Is) supervisor start: $PY serve/server.py --engine strata --config $CONFIG --port $PORT" >> "$GUARD_LOG"

cd "$CONTROL_DIR" || exit 1
"$PY" -u serve/server.py --engine strata --config "$CONFIG" --host 0.0.0.0 --port "$PORT" >> "$LOG" 2>&1 &
SERVER_PID=$!

# Stop order matters with --conversation-spill-persist. The server has to get
# the signal first: it tells the engine to finish, and the engine then writes
# the sessions the SSD tier lacks. An engine that is signalled directly exits
# at once and those sessions are lost. Leftovers are killed after the wait.
cleanup() {
    trap - TERM INT EXIT
    local children p
    children=$(engine_pids)
    kill "$SERVER_PID" 2>/dev/null
    for _ in $(seq 1 "$STOP_TIMEOUT_S"); do
        kill -0 "$SERVER_PID" 2>/dev/null || break
        sleep 1
    done
    for p in "$SERVER_PID" $children; do kill -9 "$p" 2>/dev/null; done
    wait "$SERVER_PID" 2>/dev/null
    echo "$(date -Is) server stopped" >> "$GUARD_LOG"
}
trap 'cleanup; exit 0' TERM INT
trap cleanup EXIT

# A plain sleep would hold a stop signal back until it ends; wait does not.
nap() { sleep "$1" & wait $!; }

ready=0
for _ in $(seq 1 $(( READY_TIMEOUT_S / 2 )) ); do
    if ! kill -0 "$SERVER_PID" 2>/dev/null; then
        echo "$(date -Is) FAIL: server exited during load" >> "$GUARD_LOG"
        exit 1
    fi
    if [ -n "$(engine_pids)" ] && \
       curl -sf "http://127.0.0.1:$PORT/health" 2>/dev/null | grep -q '"loaded": *true'; then
        ready=1
        break
    fi
    nap 2
done
if [ "$ready" != "1" ]; then
    echo "$(date -Is) FAIL: server never reported loaded in ${READY_TIMEOUT_S}s" >> "$GUARD_LOG"
    exit 1
fi

nap 10
evram=0
for _ in $(seq 1 12); do
    evram=$(engine_vram_mib)
    [ "$evram" -gt 0 ] && break
    nap 5
done
vram_src="engine"
if [ "$evram" -le 0 ]; then
    evram=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr -dc '0-9')
    vram_src="total(fallback)"
fi
rss=$(tree_rss_gib)
echo "$(date -Is) load check: vram_used=${evram}MiB (${vram_src}) floor=${VRAM_FLOOR_MIB}MiB tree_rss=${rss}GiB floor=${RSS_FLOOR_GIB}GiB pids=$(engine_pids | tr '\n' ' ')" >> "$GUARD_LOG"
if [ "$evram" -lt "$VRAM_FLOOR_MIB" ]; then
    echo "$(date -Is) FAIL: VRAM ${evram} MiB (${vram_src}) below the ${VRAM_FLOOR_MIB} MiB floor" >> "$GUARD_LOG"
    exit 1
fi
if [ "$rss" -lt "$RSS_FLOOR_GIB" ]; then
    echo "$(date -Is) FAIL: process tree RSS ${rss} GiB below the ${RSS_FLOOR_GIB} GiB floor" >> "$GUARD_LOG"
    exit 1
fi

strikes=0
while kill -0 "$SERVER_PID" 2>/dev/null; do
    used_mib=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr -dc '0-9')
    if [ -n "$used_mib" ] && [ "$used_mib" -gt "$VRAM_CAP_MIB" ]; then
        strikes=$((strikes + 1))
        echo "$(date -Is) WARN: GPU used ${used_mib} MiB > cap ${VRAM_CAP_MIB} MiB (strike $strikes)" >> "$GUARD_LOG"
        if [ "$strikes" -ge 2 ]; then
            echo "$(date -Is) FAIL: GPU memory cap exceeded, killing server" >> "$GUARD_LOG"
            exit 1
        fi
    else
        strikes=0
    fi
    nap 5
done

echo "$(date -Is) server exited, supervisor exiting" >> "$GUARD_LOG"
exit 1
