# Results

| File | What it is | How it was produced |
|---|---|---|
| `bench-llmapibenchmark.md` | the c1, c2, c4 and c8 throughput summary | `LLMAPIBENCH=<binary> ./scripts/bench.sh <outdir>` |
| `abliterated-battery.json` | raw 12-case functional battery on the Qwen4 SC117 abliterated arm, before the vision fix | app-style harness, not shipped in this repo |
| `3.8-sc117-battery.json` | the same battery on the Qwen3.8 SC117 arm | app-style harness, not shipped in this repo |
| `quality-battery.md` | the comparison table built from the two JSON files | see the JSON files and the commands above |
| `vision-recheck.md` | (removed) the 524,288-window contract transcript; it lives in git history at v1.0.0 | n/a |
| `contract-1m.md` | the 2026-12-10 contract and 60K needle at the 1,048,576 window, all checks pass (engine 0.1.77) | `LANE_URL=<lane> ./scripts/verify.sh` |
| `contract-2026-12-21.md` | the 2026-12-21 contract at engine 0.1.89, all checks pass | `lane_http_contract.py --url <lane> --model qwen4-35b-a3b-ud-iq4_xs --ctx 1048576` |
| `2026-12-21-improvement-window.md` | the Strata 0.2.37 update probes, adopted prefill 8192 and rewind-keep 4096, and the rejected arms | `~/qwen4-window-20261221/RESULTS.md` on the reference box |
| `needle.md` | the post-fix 60K depth needle | `python3 scripts/needle.py --url <lane>` |
| `needle-1m-97pct.json` | the deepest run: 1,001,729 tokens with the passphrase 97 % in | `python3 scripts/target-needle.py --url <lane> --target-tokens 1000000 --depth 0.97` |
| `needle-1m.json` | the three-depth needle ladder at 31,939, 635,094 and 1,012,493 tokens | `python3 scripts/target-needle.py --url <lane> --target-tokens <N> --depth <frac>` |
| `tuning.md` | the four-arm tuning table, the verdicts and the 1M adoption record | same probes as `bench.sh` plus a six-short-conversation cache scenario, three runs per arm |

The benchmark summary is the recorded llmapibenchmark output. The contract and needle files were re-run against the served lane at publish time, so they are the current numbers for the same hardware and config. The battery JSONs record the custom model id the lane reported before the final model-name switch; the config in this repo serves the stock id `qwen4-35b-a3b-ud-iq4_xs`.
