# Qwen4-35B-A3B · SC117 abliterated UD-IQ4_XS · Strata q4_lite on Olares One

A serving recipe for **Qwen4-35B-A3B** (35B MoE, 3B active, 1M native context, vision) on a single **Olares One** (RTX 5090 Laptop, 24 GB VRAM, 91 GB RAM). The checkpoint is the **SC117 abliterated UD-IQ4_XS** tensor transplant, served by the **Strata 0.1.74 q4_lite** shape at **524,288 context**, with int8 KV streaming, CPU vision and an OpenAI-compatible API on `:8001`.

Everything here was measured on this hardware class in December 2026. The weights are not hosted here. This repo is the config, the unit, the probes and the measured record.

## Credits and attributions

Credit where it is due, all links:

- **The model**: [Qwen](https://huggingface.co/Qwen) publishes [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) (35B MoE, 3B active, 20.5B PLE n-gram table, vision, 1M native context, Apache-2.0).
- **The abliterated checkpoint**: [SC117](https://huggingface.co/SC117) publishes [Qwen4-35B-A3B-abliterated-UD-GGUF](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-UD-GGUF) (Apache-2.0), the UD-IQ4_XS shard and the P3 tensor-transplant recipe. The UD-IQ4_XS shard 1 is the abliterated trunk; shard 2 is the stock Unsloth PLE shard, byte-identical to the stock copy.
- **The stock quant and vision projector**: [unsloth](https://huggingface.co/unsloth) publishes [Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), the stock UD-IQ4_XS shard 2 and the BF16 mmproj.
- **The engine**: [Niko1221/Strata](https://github.com/Niko1221/Strata) (MIT), the q4_lite shape and the control server. The official native pack line is [strata-engine/Qwen4-35B-A3B-Strata](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata).
- **The kernel lineage**: [ggml-org/ggml](https://github.com/ggml-org/ggml) and [llama.cpp](https://github.com/ggml-org/llama.cpp), whose kernels and file formats Strata builds on.
- **The benchmark**: [Yoosu-L/llmapibenchmark](https://github.com/Yoosu-L/llmapibenchmark).
- **The abliteration method**: the refusal-direction work cited by SC117, [Arditi et al., 2024](https://arxiv.org/abs/2406.11717), and the open abliteration community.

The full attribution list is at the end of this README.

## Results at a glance

| Metric | Result |
|---|---|
| Served id | `qwen4-35b-a3b-ud-iq4_xs` (one request at a time) |
| Engine | Strata **0.1.74**, q4_lite shape, sm_120, CUDA 13.0 |
| Decode, 512-token replies | **187.6 to 189.1 t/s** at c1 through c8 (llmapibenchmark, 48-token prompt); the lane is single-slot, so c>1 queues |
| Decode, short replies | **199.0 t/s** on the 3.7K-token battery; **203.7 t/s** on the publish-time contract |
| Prefill | **5,279.7 t/s** on 3,681 tokens (battery); **5,243.7 t/s** on 3,658 tokens and **5,563.9 t/s** on 60,068 tokens (publish-time recheck) |
| Long context | **60,068-token needle exact in 11.0 s**; the 524,288-token window is configured, the full window was not tested |
| Tool calls | OpenAI `tool_calls` exact (`get_weather` on the contract, `respond` on the app-style battery) |
| Vision | OCR exact **`BLUE-FALCON-42`** with `vision.min_tokens: 1024` and `max_tokens: 1024` |
| Quality checks | 12-case app-style battery: **11/12 recorded** (the pre-fix vision config failed), **12/12 after the vision fix**; the Qwen3.8 SC117 arm was **11/12** (arithmetic 398) |
| Weights | SC117 UD-IQ4_XS shard 1 **20.52 GB**, stock shard 2 **11.52 GB**, mmproj **0.90 GB**; pack **782 MiB** |
| Host RAM while loaded | **38.9 GiB** process-tree RSS |
| GPU VRAM while loaded | **21,187 MiB** of 24,463 MiB |
| Pack | 901 tensors, 252 served natively, dense.bin **809,652,736 bytes** |

The c1 through c8 decode numbers are flat because the lane is one request at a time. A c8 burst is eight queued 512-token replies, not eight parallel decodes.

## What the pack is

Qwen4-35B-A3B is a mixture of experts with 35B total parameters, 3B active per token, a 20.5B per-layer n-gram PLE table, a vision tower, an MTP head and a 1M-token native window.

The SC117 UD-IQ4_XS release is a tensor-transplanted abliteration of the stock Unsloth UD-IQ4_XS quant:

- **78 of 912 tensors** are edited in the trunk, all in layers L8-L33; the other **834 tensors** are byte-identical to the stock file. The publisher's card describes the P3 recipe and a 99% to 10.0% refusal-rate change with thinking off, and 97% to 5.0% with thinking high, on its 100-prompt audit. That audit is the publisher's measurement; it was not re-run here.
- **Shard 1** is the abliterated trunk. Its SHA-256 is `ba74a00bd2cecd3c64af682668fc7d28175765f769c020b8026a37d998c0b50e` and it is 20,516,282,464 bytes.
- **Shard 2** is the stock UD-IQ4_XS PLE table, 11,520,258,240 bytes with SHA-256 `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4`. The SC117 copy of shard 2 is byte-identical, so this recipe downloads it once from Unsloth and reuses it.
- **The mmproj** is the stock Unsloth BF16 vision projector, 902,822,144 bytes, SHA-256 `db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e`.
- **The pack** is built from the abliterated shard 1 only: a 40-block trunk view plus the q4_lite index. It has 901 tensors, 252 served natively, and a 809,652,736-byte `dense.bin`. The source trunk and the tensor conversions are recorded in `config/conversions.json`.

## Why Strata q4_lite

The q4_lite shape splits the model into a 40-block trunk view, native experts read from the abliterated GGUF, the PLE table on disk and host RAM, and a separate CPU vision reader. On the 24 GB card this fits the 524,288-token window with 21,187 MiB of VRAM and 38.9 GiB of process-tree RSS.

This recipe publishes the path that was measured. It does not claim an engine A/B against llama.cpp or another runtime on these weights. SC117 also publishes a native `.strata` pack line; its own card warns that native `.strata` prefill is slower than the GGUF path on some releases and recommends the UD-GGUF for full speed. This kit uses the UD-GGUF path.

## Build the pack

Prerequisites: Strata 0.1.74 installed with the q4_lite shape, CUDA 13.0, the `hf` CLI, about 33 GB of free disk, and the control component's Python at `control/0.1.74/python/bin/python3.12`.

The script is the transcription of the commands that produced the measured pack. Run it on the serving machine:

```bash
STRATA_DATA=/var/lib/strata-data \
STRATA_ROOT=/opt/strata/components \
./scripts/build-pack.sh
```

The manual sequence is:

1. Download the SC117 abliterated UD-IQ4_XS shard 1, plus the stock shard 2 and mmproj from Unsloth.
2. Verify the three SHA-256 values above.
3. Build the 40-block trunk view with the control component's `tools/qwen4_split_gguf.py --gguf <shard1> --out trunk40-abliterated-UD-IQ4_XS.gguf`.
4. Build the pack with the control component's `tools/iq_pack.py --gguf <trunk40> --out <pack> --compat-bf16 --skip-experts`.
5. Generate the uniform 40x256 expert profile with `strata_control.qwen4_family.write_uniform_profile`.

Use the control component's Python for steps 3 and 4. The terminal venv's `strata_tokenizer.py` does not know the `qwen4` pre-tokenizer and aborts the pack build with `UnknownPreTokenizer('qwen4')`.

The pack directory ends up with `dense.bin`, `index.txt`, `native_experts.txt`, `compat-bf16.json`, `conversions.json` and `tokenizer/`. The weights and the pack are not redistributed in this repo.

## Serve it

1. Put the config at `/opt/strata/qwen4-abliterated-524k.json` (`config/strata-qwen4-abliterated-524k.json`) and adjust the paths to your install root. The reference box uses `~/.local/share/strata/components` and `~/Strata-data`. Create `/opt/strata/logs` or change the config's `log` to a writable path.
2. Copy the environment example to `~/.config/qwen4-abliterated.env` and adjust `STRATA_ROOT`, `CONFIG`, `PORT`, the VRAM and RSS floors.
3. Install the unit and supervisor:

```bash
install -m 755 unit/qwen4-abliterated.sh ~/.local/bin/qwen4-abliterated.sh
install -m 644 unit/qwen4-abliterated.service ~/.config/systemd/user/qwen4-abliterated.service
systemctl --user daemon-reload
systemctl --user start qwen4-abliterated
journalctl --user -u qwen4-abliterated -f
```

4. Gate it:

```bash
curl -s http://127.0.0.1:8001/health
curl -s http://127.0.0.1:8001/v1/models
LANE_URL=http://127.0.0.1:8001 ./scripts/verify.sh
```

The supervisor waits for `/health` `loaded: true` and a live engine child, then checks the engine's VRAM and the process tree's RSS. The measured values are 21,187 MiB and 38.9 GiB; the example floors are 14,000 MiB and 32 GiB. It also enforces a 23,700 MiB whole-GPU ceiling with two strikes.

## The two vision settings

Vision needs both of these in the config's `vision` block:

```json
"max_tokens": 1024,
"min_tokens": 1024
```

The reader's CPU default is 300 tokens. At that budget the OCR reads `BLUE-INK` for a banner that says `BLUE-FALCON-42`. With both values at 1024 the same image reads exactly.

The reader runs on the CPU (`"gpu": false`, 12 threads) because the engine holds most of the 24 GB card. Its process is about 1.1 GiB of RSS.

## The model-name quirk

The config's `model_name` must be a stock Qwen4 build name that Strata recognizes, in this recipe `qwen4-35b-a3b-ud-iq4_xs`. The pack is the abliterated weights; the served id is the stock name.

If you set a custom name such as `qwen4-35b-a3b-abliterated-ud-iq4_xs`, `qwen4_family.build_of_model_name` returns `None`, `vision_ready` is false, and `qwen4_kind.extra_args` strips `--vision` before the engine starts. Image requests then return HTTP 400 with `this engine was started without --vision`. The log line about `images=1` is misleading; the actual check is the model name. Either keep the stock name or patch the family's name matcher if you need a distinct id.

## Notes and gotchas

- **One request at a time.** The lane is single-slot. The benchmark's c1 through c8 rows stay near 188 t/s because the extra requests queue; use c1 for single-stream latency and treat c8 as a queue-depth test.
- **524,288 context.** A request must fit `prompt + max_tokens` inside the window. The server rejects overshoot with a 4xx instead of truncating.
- **`--spec 2` is required for the native pack.** This recipe does not use the MTP sidecar; `drafting` is `off`. The UD-GGUF path serves from the trunk view and the PLE table.
- **The conversation cache is pinned at 23,296 MiB.** That is the value the control server computed on the 24 GB card. On a different card, adjust it against the host RAM and the unit's `MemoryMax`.
- **The expert profile is uniform 40x256.** The abliteration does not change the router, so the stock expert profile is reused.
- **`TMPDIR` must be stable.** The supervisor forces `/tmp`; an inherited agent scratch directory that gets pruned will make every request fail.
- **No API key by default.** Keep `:8001` on a trusted LAN or tailnet, or set `STRATA_API_KEY` in the env file and restart. The server reports `api_key: false` when the value is empty.
- **One lane per GPU.** The engine and the CPU vision reader fit the 24 GB card once. A second 524K lane does not fit.
- **The publisher's refusal audit is quoted, not re-run.** The companion-style prompts in the 12-case battery did not refuse, but that is not a refusal benchmark.

## What is not measured here

- The full 524,288-token window. The deepest probe is a 60,068-token needle.
- The house real-work capability gate.
- Long-run agent traffic and conversation-cache eviction under load.
- A broad image battery. Vision is checked with one OCR image.
- An engine A/B against llama.cpp or another runtime on these weights.
- The publisher's 100-prompt refusal audit.
- Cold load time. The loaded footprint is recorded; the time from start to `loaded: true` was not separately recorded.
- General model quality. The 12-case battery is app-style and small, not a general benchmark.

## Credits

Every piece this work builds on, with links:

- **Qwen4-35B-A3B** (model, design, training, vision tower, MTP head): [Qwen](https://huggingface.co/Qwen) ([model card](https://huggingface.co/Qwen/Qwen4-35B-A3B), Apache-2.0).
- **The SC117 abliterated UD-IQ4_XS checkpoint and the P3 tensor-transplant recipe**: [SC117](https://huggingface.co/SC117) ([UD-GGUF](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-UD-GGUF), [Strata pack line](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata), Apache-2.0).
- **The stock UD-IQ4_XS shard 2, the BF16 mmproj and the stock quant recipe**: [unsloth](https://huggingface.co/unsloth) ([Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)).
- **Strata** (serving engine, control server, q4_lite shape, pack tools): [Niko1221/Strata](https://github.com/Niko1221/Strata) by [Niko1221](https://github.com/Niko1221) (MIT). The official native pack line is [strata-engine/Qwen4-35B-A3B-Strata](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata).
- **ggml and llama.cpp** (kernels and file formats): [ggml-org](https://github.com/ggml-org) ([ggml](https://github.com/ggml-org/ggml), [llama.cpp](https://github.com/ggml-org/llama.cpp), MIT).
- **llmapibenchmark** (the throughput tool): [Yoosu-L/llmapibenchmark](https://github.com/Yoosu-L/llmapibenchmark) (MIT).
- **The abliteration method**: [Arditi et al., "Refusal in Language Models Is Mediated by a Single Direction"](https://arxiv.org/abs/2406.11717), and the open abliteration community whose tools and evaluations SC117 credits.

**Licenses:** this repo's scripts, config, unit and notes are Apache-2.0 (see `LICENSE`). The Qwen4-35B-A3B weights, the SC117 abliterated weights, the stock shard and the mmproj are Apache-2.0 at their sources. Strata is MIT; ggml and llama.cpp are MIT; llmapibenchmark is MIT. No weights are redistributed here.

Not affiliated with Qwen, SC117, Unsloth, Strata or any upstream author.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).
