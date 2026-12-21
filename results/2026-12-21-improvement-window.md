# Qwen4 lane improvement window, 2026-12-21

Reference box: Olares One, RTX 5090 Laptop 24 GB, 91 GiB RAM. Lane: `qwen4-35b-a3b-ud-iq4_xs`,
Strata 0.2.37, Control 0.1.89, Qwen4 engine 0.1.89, SC117 abliterated UD-IQ4_XS pack, 1,048,576
context, DFlash2 `q4_0-selq4.pack`, int8 KV, `--kv-resident 32768`, `--conversation-cache-min-tokens 2048`.
Window: 2026-12-21 17:28 to 17:45 CST, lane idle.

## Adopted

| Change | Evidence | Decision |
|---|---|---|
| `--conversation-cache-rewind-keep 4096` | 81K-token, 3-turn probe with client-stripped reasoning: baseline parked twice (216.1 + 205.2 ms), returning turn prompt 265.6 ms, wall 0.31 s, first token 279 ms; with the flag 0 parks, prompt 40.1 ms, wall 0.09 s, first token 56 ms, same 81,069 tokens reused, log `park not needed (the rewind keeps 81069 of 81080 tokens live; 11 past the resume point are not kept)` | adopted |
| `--prefill 8192` | Same 32,469-token cold prompt: 4,188 ms / 7,752 t/s at 4096 against 3,727 ms / 8,712 t/s at 8192 (+12.4% t/s), repeated 3,718 ms / 8,732 t/s. Short probe hashes identical, depth marker and key exact, contract ALL_PASS. Caveat: chunk rounding changes long-prompt generation slightly (421 generated tokens / 84 reasoning at 4096 vs 409 tokens / 62 reasoning at 8192); vendor keeps 4096 default | adopted with caveat |

## Update baseline on 0.1.89

Greedy math 561.1 t/s, 300-word essay 482.4 t/s, tool call 327.7 t/s, 34,125-token cold prefill
7,525 t/s and decode 303.5 t/s, draft acceptance 78.9%, contract ALL_PASS, VRAM free 933 MiB,
effective spec window 17.

## Tested and not adopted

| Arm | Measurements | Decision |
|---|---|---|
| BF16-selector DFlash2 pack (405,419,008 bytes, SHA `0396fbc9...`, built from verified RadixArk files with the 0.1.83 packer) | Auto-selected when present: essay 481.8 vs 484.0, math 566.7 vs 566.7, JSON 426.2 vs 421.7, tool 326.3 vs 329.5; essay acceptance 78.3% vs 78.6%; 32K prefill 4,226 ms / 7,683 t/s; VRAM free 759 vs 933 MiB | rejected; no gain on IQ4_XS and +174 MiB VRAM |
| `--prefill 16384` | Boots; 3,790 ms / 8,568 t/s, no faster than 8192, generated 384 tokens (more rounding change) | rejected |
| `--pool-workers 15` | math 561.1, essay 483.2, JSON 421.7, tool 330.1 vs 566.7 / 484.0 / 421.7 / 329.5 | rejected |
| `--pool-workers 23` | math 562.9, essay 482.6, JSON 426.8, tool 328.3 | rejected |
| `--aux-cpus auto` | math 564.8, essay 481.8, JSON 421.7, tool 330.7 | rejected |
| `--conversation-cache-park-gain 512` | 3-turn 81K probe showed fewer parks but no isolated gain beyond rewind-keep | not adopted |

## Final validation

- Probe medians (3 runs, temp 0): math 562.9 t/s, essay 482.6 t/s, JSON 421.7 t/s, tool 330.1 t/s; text hashes identical to baseline.
- 32,469-token cold depth: prefill 3,727 ms / 8,712 t/s, decode 324.2 t/s, marker 7731 and blue cabinet exact.
- Contract: served id, context 1,048,576, prefill/decode, chat READY, tool get_weather Paris, vision OCR `BLUE-FALCON-42` all pass.
- Final `/metrics`: engine 0.1.89, prefill_cap 8192, vram_free 925 MiB, conversation_cache_mib 19,456 auto, min_tokens 2048, spec 17, 10,240 expert slots; live idle.

## Rollback

Pre-window config backup on the reference box:
`strata-qwen4-abliterated-1m.json.bak-20261221-pre-window`. Copy it back and run
`llm start qwen4-35b-a3b`. The BF16 candidate pack sits outside the live data directory in
`~/qwen4-bf16-drafter-20261221/`.
