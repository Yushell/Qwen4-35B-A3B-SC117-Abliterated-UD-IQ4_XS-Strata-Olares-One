# Changelog

## v1.6.0 · 2026-12-30

- Engine and Control moved to **Strata 0.2.47** (Control 0.1.99, Qwen4 engine 0.1.99): config `cwd` and `vision.exe`, unit supervisor `CONTROL_DIR`, and `scripts/build-pack.sh` `CTL` now point at 0.1.99. No lane setting changed (1M context, DFlash2, kv-resident 32768, prefill 8192, cache flags, env block stay).
- This UD-IQ4_XS arm was not re-measured on 0.2.47. The measured 0.2.47 window ran on the companion GSQ-RCO-IQ3_XXS arm on the same q4_lite shape: sampled explain 269.0 vs 262.0 t/s (+2.7 %), code 329.1 vs 316.8 (+3.9 %), greedy essay 456.0 vs 506.5 (-10.0 %, new text), 60K needle decode 238.1 vs 244.8 (-2.7 %), quality panel equal within noise, contract ALL_PASS. Record: https://github.com/Yushell/Qwen4-35B-A3B-SC117-Abliterated-GSQ-RCO-IQ3_XXS-Strata-Olares-One/blob/main/results/2026-12-30-strata-0.2.47-window.md . Numbers in Results below remain the 0.1.94 measurements and their dates.
- Rollback: the 0.1.94 components stay on disk; point the config/unit back to `control/0.1.94` and `engine/0.1.94-linux-x86_64-cuda-cuda13`.


## v1.5.0 · 2026-12-28

- Companion recipe in the same family: the SC117 abliterated **GSQ-RCO-IQ3_XXS** pack on the same Strata 0.1.94 q4_lite shape and config, https://github.com/Yushell/Qwen4-35B-A3B-SC117-Abliterated-GSQ-RCO-IQ3_XXS-Strata-Olares-One. Measured against this UD-IQ4_XS arm on the same engine and settings (2026-12-28): sampled bench 248.9 to 269.3 t/s, code 306.1 to 328.6, Ari-style 250.0 to 265.6, 177K deep session 269.2 to 344.6, greedy temperature 0 475.6 to 487.7; VRAM free at load 1,286 to 6,608 MiB. This repository stays as the UD-IQ4_XS recipe; no config, unit or measurement changed.

## v1.4.0 · 2026-12-24

- Engine and Control moved from Strata 0.1.89 / Control 0.1.92 to **Control 0.1.94 and Qwen4 engine 0.1.94** (feed sequence 168); config `cwd` and `vision.exe` point at 0.1.94, unit supervisor and build script point at `control/0.1.94`. No lane setting changed.
- Update benchmark on 0.1.94 against 0.1.89: text identical on all four greedy probes and 13/13 sampled requests; sampled speed level (explanation 245.1 t/s, code 304.6, Ari-style 255.7, 177K deep 272.0, greedy 453.7); greedy math 534.6, essay 449.9, JSON 489.5, tool call 332.7; 34K cold prefill 8,663 t/s (was 7,525), decode 283.8 vs 303.5 on the single cold pair; contract ALL_PASS both arms; VRAM free 1,343 MiB at load. `/metrics` `spec` reports 8 (was 17) with acceptance level.
- New record: `results/2026-12-24-update-0194.md`.

## v1.3.0 · 2026-12-21

- **Faster at the temperatures real clients use.** Strata 0.2.37 turns on an output-head shortcut (`STRATA_VHEAD_BITPLANE`) that makes every request above temperature 0 run the head twice. v1.2.0 was tuned with temperature 0 probes only and shipped with it on. The config now turns it off in a new `env` block and adds four exact selection switches. Same text on all 13 requests: explanation **224.0 to 247.1 t/s**, code **279.8 to 304.9**, a 177,726-token session **232.5 to 271.0**, its cold read **23.4 to 21.7 s**. VRAM free at load 925 to 1,204 MiB.
- **Sessions survive a restart.** `--conversation-spill-persist`, `--conversation-spill-mib 131072`, `--conversation-spill-idle-s 900` and `--conversation-cache-slots 16`. The 177,726-token session resumes in 1.9 s instead of a 21.7 s re-read. The saved files contain the conversations; see the README before enabling it on a shared machine.
- **Unit and supervisor.** `Restart=always` with a back-off, `KillMode=mixed`, and a supervisor that stops the server before the engine. The earlier supervisor signalled the engine first, which loses unsaved sessions. The new stop order was tested with a stub server and engine.
- New `scripts/sampled-probe.py`: decode speed at the server's default sampling with fixed seeds, with a before and after comparison that checks the text is the same.
- Temperature 0 figures measured again on this config: 2,688-token answer 471.5 t/s (was 482.6), math 550.2 (562.9), JSON 518.5 (421.7), tool call 342.6 (330.1), 32.5K depth 303.6 (324.2). One essay prompt that gained most from the shortcut goes from 635.8 to 478.3.
- Tested and not adopted: `STRATA_HC_SOA128` with `STRATA_GDN_PIPE_T8`, the BF16-selector pack on sampled requests, `--draft-conf 0.2 --spec 8`, `--kv-resident 65536`, `STRATA_SELECT_TWO_PASS`, and the `STRATA_PF_MXFP8` set (faster prompt reading, not exact).
- README: the OCR check needs Pillow; the unit is enabled and lingers so that it starts at boot.
- Results: persona replies removed from the two raw battery files (scores and timings unchanged), and a local address and local paths removed from three notes.
- New records: `results/2026-12-21-sampled-window.md`, `results/sampled-window.json`, `results/sampled-probe-v1.3.0.json`, `results/verify-v1.3.0.md`.

## v1.2.0 · 2026-12-21

- Engine and Control moved from Strata 0.1.77 / 0.1.78 to **Strata 0.1.89** (Strata 0.2.37, Control 0.1.89); config `cwd` and `vision.exe` updated, unit supervisor and build script point at `control/0.1.89`.
- Update probes on 0.1.89: greedy math **561.1 t/s** (was 524.7), 300-word essay **482.4 t/s** (was 440.7), tool call **327.7 t/s** (was 308.6), 34,125-token cold prefill **7,525 t/s** and decode **303.5 t/s**, draft acceptance **78.9%**, contract ALL_PASS. Effective spec window 8 to 17; VRAM free 933 MiB.
- **`--prefill 8192` adopted from the 2026-12-21 tuning window.** The same 32,469-token cold prompt went from 4,188 ms / 7,752 t/s at 4096 to 3,727 ms / 8,712 t/s at 8192 (+12.4%). `--prefill 16384` boots but is no faster. Caveat: chunk rounding can change long-prompt outputs slightly; short probes stayed byte-identical, depth facts exact, contract ALL_PASS. Control still defaults to 4096; this recipe opts in.
- **`--conversation-cache-rewind-keep 4096` adopted.** An 81K-token, 3-turn probe whose client strips reasoning went from 2 parks and a 265.6 ms / 0.31 s returning turn to 0 parks and 40.1 ms / 0.09 s, with the same 81,069 tokens reused.
- Config no longer pins `--conversation-cache-mib`; Control sizes it automatically (19,456 MiB on the 24 GB / 91 GiB reference box). Updated measured footprint: 22,928 MiB engine VRAM, 23,182 MiB whole GPU, 925 MiB free, 44.4 GiB process-tree RSS.
- Tested and not adopted: BF16-selector DFlash2 pack (no gain on UD-IQ4_XS: essay 481.8 vs 484.0, tool 326.3 vs 329.5, acceptance 78.3% vs 78.6%, +174 MiB VRAM; `strata drafting fetch` also fails its own pin on 0.1.89 because the packer adds `cfg causal 1`, upstream issue #10718), `--prefill 16384`, `--pool-workers 15` and `23`, `--aux-cpus auto`, `--conversation-cache-park-gain 512`.
- New record: `results/2026-12-21-improvement-window.md`.

## v1.1.0 · 2026-12-10

- Engine moved from Strata 0.1.74 to **0.1.77** and control to 0.1.78.
- **DFlash2 drafting** replaces the undrafted path: `--draft dflash2 --draft-model <pack> --draft-fallback none --draft-tap block-input --spec 6 --draft-conf 0.35`. It loads no MTP layer, takes 466 MiB instead of about 826, and lifts a 2,250-token essay from 307 to 426-430 t/s. The drafter is RadixArk's Apache-2.0 Qwen4-35B-A3B-Dflash2, packed with `tools/dflash2_pack.py --q4_0 --q4_0-selector` into 222.7 MB, and the config names a 106,299-token draft vocabulary beside it.
- **Context raised from 524,288 to the model's native 1,048,576.** Needles came back exact at 31,939 (6,807 t/s prefill, 266.3 decode), 635,094 (4,021 / 198.2) and 1,012,493 tokens (3,107 / 153.3, 326 s). It costs 796 MiB of VRAM margin (1,323 MiB free) and 5.15 GiB more pinned KV RAM (10.31 GiB total); expert slots stay at 10,240 of 10,240 and cold prefill at 32K is unchanged.
- **`--conversation-cache-min-tokens 2048`**: six distinct short conversations no longer evict a long one. Evictions 3 to 0 and the returning turn 639.4 ms to 59.9 ms; on real traffic the same defect had produced 50 evictions in 108 requests.
- **`--kv-resident 4096` raised to 32768**, the documented default. The log had printed `OVERFLOW (too few resident cells)` and read 2,796 MiB from pinned RAM inside one 37K request; at 32768 it reads 98.6 MiB, for 290 MiB of VRAM and no expert slot.
- **`--draft-conf` left at 0.35.** 0.45 and 0.55 raise acceptance (54 to 67 % prose, 69 to 81 % reasoning) and do not raise throughput; 0.55 loses 5.9 % on prose.
- Documented that the engine's `trained context of 262144` warning is its `orig_ctx` fallback, not this model's window, and that adding yarn scaling here would compress a native 1M window.
- Config renamed to `config/strata-qwen4-abliterated-1m.json`; the environment example's floors and GPU ceiling follow the 1M load shape (16,000 MiB VRAM, 40 GiB RSS, 23,900 MiB ceiling).
- New `scripts/target-needle.py`: depth probe that calibrates tokens per sentence, asserts the served prompt is within 5 % of the requested depth, and fails when the passphrase is missing. `results/needle-1m.json` and `results/tuning.md` are its output and the four-arm tuning record.
- Credits gain RadixArk for the DFlash2 drafter.

## v1.0.0 · 2026-12-05

- Initial release: serving recipe for Qwen4-35B-A3B on an Olares One, served by Strata 0.1.74 q4_lite from the SC117 abliterated UD-IQ4_XS pack at 524,288 context.
- Serving kit: the measured config, the systemd user unit, the supervisor, the env example, the pack build script, and the contract, needle and benchmark probes.
- Measured: 187.6 to 189.1 t/s decode on 512-token replies at c1 through c8, 5,243.7 to 5,279.7 t/s prefill on 3.7K tokens, 5,563.9 t/s on 60,068 tokens, a 60,068-token needle exact in 11.0 s, OCR exact, tool calls exact, 38.9 GiB process-tree RSS and 21,187 MiB VRAM.
- Vision: `vision.min_tokens: 1024` and `max_tokens: 1024`. The config's `model_name` must be a recognized stock build name or Strata strips `--vision` before the engine starts.
- The native `.strata` pack line is documented but not used. SC117's card warns that native prefill is slower than the GGUF path on some releases.
