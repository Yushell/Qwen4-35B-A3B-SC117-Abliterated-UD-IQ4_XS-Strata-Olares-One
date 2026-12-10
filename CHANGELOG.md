# Changelog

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
