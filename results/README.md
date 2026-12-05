# Results

| File | What it is | How it was produced |
|---|---|---|
| `bench-llmapibenchmark.md` | the c1, c2, c4 and c8 throughput summary | `LLMAPIBENCH=<binary> ./scripts/bench.sh <outdir>` |
| `abliterated-battery.json` | raw 12-case functional battery on the Qwen4 SC117 abliterated arm, before the vision fix | app-style harness, not shipped in this repo |
| `3.8-sc117-battery.json` | the same battery on the Qwen3.8 SC117 arm | app-style harness, not shipped in this repo |
| `quality-battery.md` | the comparison table built from the two JSON files | see the JSON files and the commands above |
| `vision-recheck.md` | the post-fix contract output, including OCR and prefill | `python3 scripts/contract.py --url <lane> --ctx 524288` |
| `needle.md` | the post-fix 60K depth needle | `python3 scripts/needle.py --url <lane>` |

The benchmark summary is the recorded llmapibenchmark output. The contract and needle files were re-run against the served lane at publish time, so they are the current numbers for the same hardware and config. The battery JSONs record the custom model id the lane reported before the final model-name switch; the config in this repo serves the stock id `qwen4-35b-a3b-ud-iq4_xs`.
