# Changelog

## v1.0.0 · 2026-12-05

- Initial release: serving recipe for Qwen4-35B-A3B on an Olares One, served by Strata 0.1.74 q4_lite from the SC117 abliterated UD-IQ4_XS pack at 524,288 context.
- Serving kit: the measured config, the systemd user unit, the supervisor, the env example, the pack build script, and the contract, needle and benchmark probes.
- Measured: 187.6 to 189.1 t/s decode on 512-token replies at c1 through c8, 5,243.7 to 5,279.7 t/s prefill on 3.7K tokens, 5,563.9 t/s on 60,068 tokens, a 60,068-token needle exact in 11.0 s, OCR exact, tool calls exact, 38.9 GiB process-tree RSS and 21,187 MiB VRAM.
- Vision: `vision.min_tokens: 1024` and `max_tokens: 1024`. The config's `model_name` must be a recognized stock build name or Strata strips `--vision` before the engine starts.
- The native `.strata` pack line is documented but not used. SC117's card warns that native prefill is slower than the GGUF path on some releases.
