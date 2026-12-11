# Qwen4-35B-A3B · SC117 abliterated UD-IQ4_XS · Strata q4_lite on Olares One

A serving recipe for **Qwen4-35B-A3B** (35B MoE, 3B active, 1M native context, vision) on a single **Olares One** (RTX 5090 Laptop, 24 GB VRAM, 91 GB RAM). The checkpoint is the **SC117 abliterated UD-IQ4_XS** tensor transplant, served by the **Strata 0.1.77 q4_lite** shape at the model's full **1,048,576 context**, with int8 KV streaming, DFlash2 drafting, CPU vision and an OpenAI-compatible API on `:8001`.

Everything here was measured on this hardware class in December 2026. The weights are not hosted here. This repo is the config, the unit, the probes and the measured record.

## Credits and attributions

Credit where it is due, all links:

- **The model**: [Qwen](https://huggingface.co/Qwen) publishes [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) (35B MoE, 3B active, 20.5B PLE n-gram table, vision, 1M native context, Apache-2.0).
- **The abliterated checkpoint**: [SC117](https://huggingface.co/SC117) publishes [Qwen4-35B-A3B-abliterated-UD-GGUF](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-UD-GGUF) (Apache-2.0), the UD-IQ4_XS shard and the P3 tensor-transplant recipe. The UD-IQ4_XS shard 1 is the abliterated trunk; shard 2 is the stock Unsloth PLE shard, byte-identical to the stock copy.
- **The stock quant and vision projector**: [unsloth](https://huggingface.co/unsloth) publishes [Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), the stock UD-IQ4_XS shard 2 and the BF16 mmproj.
- **The engine**: [Niko1221/Strata](https://github.com/Niko1221/Strata) (MIT), the q4_lite shape and the control server. The official native pack line is [strata-engine/Qwen4-35B-A3B-Strata](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata).
- **The DFlash2 drafter**: [RadixArk](https://huggingface.co/RadixArk) publishes [Qwen4-35B-A3B-Dflash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2) (Apache-2.0), the block drafter packed into the 222.7 MB `q4_0` pack this config names.
- **The kernel lineage**: [ggml-org/ggml](https://github.com/ggml-org/ggml) and [llama.cpp](https://github.com/ggml-org/llama.cpp), whose kernels and file formats Strata builds on.
- **The benchmark**: [Yoosu-L/llmapibenchmark](https://github.com/Yoosu-L/llmapibenchmark).
- **The abliteration method**: the refusal-direction work cited by SC117, [Arditi et al., 2024](https://arxiv.org/abs/2406.11717), and the open abliteration community.

The full attribution list is at the end of this README.

## Results at a glance

| Metric | Result |
|---|---|
| Served id | `qwen4-35b-a3b-ud-iq4_xs` (one request at a time) |
| Engine | Strata **0.1.77**, q4_lite shape, sm_120, CUDA 13.0 |
| Context | **1,048,576**, the model's native window |
| Decode, 2,250-token essay, DFlash2 | **426.5 to 430.0 t/s** |
| Decode, 300-token prompt, DFlash2 | **485.4 t/s** (84 % draft acceptance) |
| Decode, 512-token replies at c1 through c8, no drafter (0.1.74) | **187.6 to 189.1 t/s** (llmapibenchmark, 48-token prompt); the lane is single-slot, so c>1 queues |
| Decode at depth, DFlash2 | **198.2 t/s** at 635,094 tokens, **153.3 t/s** at 1,012,493 |
| Prefill at depth | **6,807 t/s** at 31,939 tokens, **4,021 t/s** at 635,094, **3,107 t/s** at 1,012,493 |
| Prefill, 3.7K to 60K (0.1.74) | **5,279.7 t/s** on 3,681 tokens, **5,563.9 t/s** on 60,068 |
| Long context | needles **exact at 31,939, 635,094, 1,001,729 and 1,012,493 tokens**; the deepest run puts the code at **97 % depth**, 30,000 tokens from the end of the prompt |
| Tool calls | OpenAI `tool_calls` exact (`get_weather` on the contract, `respond` on the app-style battery) |
| Vision | OCR exact **`BLUE-FALCON-42`** with `vision.min_tokens: 1024` and `max_tokens: 1024` |
| Quality checks | 12-case app-style battery: **11/12 recorded** (the pre-fix vision config failed), **12/12 after the vision fix**; the Qwen3.8 SC117 arm was **11/12** (arithmetic 398) |
| Weights | SC117 UD-IQ4_XS shard 1 **20.52 GB**, stock shard 2 **11.52 GB**, mmproj **0.90 GB**; pack **782 MiB** |
| DFlash2 drafter | **222.7 MB** packed (`--q4_0 --q4_0-selector`), 106,299-token draft vocabulary |
| Host RAM while loaded | **43.7 GiB** process-tree RSS at the 1M window (38.9 GiB at 524,288 on 0.1.74) |
| GPU VRAM while loaded | **22,763 MiB** of 24,463 MiB, 1,323 MiB free |
| KV in pinned host RAM | **10.31 GiB** at 1M (5.16 GiB at 524,288) |
| Expert cache | **10,240 of 10,240** slots, the complete expert set |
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

The q4_lite shape splits the model into a 40-block trunk view, native experts read from the abliterated GGUF, the PLE table on disk and host RAM, and a separate CPU vision reader. On the 24 GB card the model's full 1,048,576-token window fits with 22,763 MiB of VRAM, 10.31 GiB of KV in pinned host RAM and 43.7 GiB of process-tree RSS. All 10,240 expert slots stay resident, so no expert is ever computed on the CPU during decode.

DFlash2 drafting is what makes the window affordable to use: the drafter loads no MTP layer and takes 466 MiB instead of about 826, which is VRAM the expert cache would otherwise lose. The trade for the 1M window is 796 MiB of VRAM margin (1,323 MiB free instead of 2,119 at 524,288) because the rope tables and the QSA indexer state scale with the configured context.

This recipe publishes the path that was measured. It does not claim an engine A/B against llama.cpp or another runtime on these weights. SC117 also publishes a native `.strata` pack line; its own card warns that native `.strata` prefill is slower than the GGUF path on some releases and recommends the UD-GGUF for full speed. This kit uses the UD-GGUF path.

## Build the pack

Prerequisites: Strata 0.1.77 installed with the q4_lite shape, CUDA 13.0, the `hf` CLI, about 33 GB of free disk, and the control component's Python at `control/0.1.78/python/bin/python3.12`.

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
6. Pack the DFlash2 drafter (Apache-2.0, [RadixArk/Qwen4-35B-A3B-Dflash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2)):

```bash
python3 tools/dflash2_pack.py model.safetensors config.json \
  /var/lib/strata-data/dflash2/qwen4-35b-a3b-dflash2.q4_0-selq4.pack --q4_0 --q4_0-selector
```

Use `tools/mtp_qwen4_rt.py` (or the packer's own `--mtp-draft-vocab` output) for the 106,299-token `draft_vocab.bin` that sits beside the pack. `--draft-tap block-input` is the tap the Qwen4 drafter was trained against; the default `output` tap is measurably worse.

Use the control component's Python for steps 3 and 4. The terminal venv's `strata_tokenizer.py` does not know the `qwen4` pre-tokenizer and aborts the pack build with `UnknownPreTokenizer('qwen4')`.

The pack directory ends up with `dense.bin`, `index.txt`, `native_experts.txt`, `compat-bf16.json`, `conversions.json` and `tokenizer/`. The weights and the pack are not redistributed in this repo.

## Serve it

1. Put the config at `/opt/strata/qwen4-abliterated-1m.json` (`config/strata-qwen4-abliterated-1m.json`) and adjust the paths to your install root. The reference box uses `~/.local/share/strata/components` and `~/Strata-data`. Create `/opt/strata/logs` or change the config's `log` to a writable path.
2. Build the DFlash2 drafter pack if you want drafting (the config names it); the command is the last step of **Build the pack** below. It yields a 222.7 MB pack. Without the drafter, drop the `--draft*` flags and the `drafting` key: the lane still serves the 1M window, at roughly half the decode rate.
3. Copy the environment example to `~/.config/qwen4-abliterated.env` and adjust `STRATA_ROOT`, `CONFIG`, `PORT`, the VRAM and RSS floors.
4. Install the unit and supervisor:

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

The supervisor waits for `/health` `loaded: true` and a live engine child, then checks the engine's VRAM and the process tree's RSS. The measured values at the 1M window are 22,763 MiB and 43.7 GiB; the example floors are 16,000 MiB and 40 GiB. It also enforces a 23,900 MiB whole-GPU ceiling with two strikes. That ceiling is tighter than the 524,288 shape's 23,700 because the 1M tables take 796 MiB of margin, so a reader on a busier desktop should watch it.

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

- **One request at a time.** The lane is single-slot. A c8 burst is eight queued replies, not eight parallel decodes.
- **1,048,576 context.** A request must fit `prompt + max_tokens` inside the window; the server rejects overshoot with a 4xx instead of truncating. A cold read of a full 1M prompt takes about 326 s at 3,107 t/s prefill. Deep contexts are slower because KV past the first 32,768 cells streams from pinned host RAM.
- **DFlash2 is the only drafter configured.** `drafting: dflash2`, `--draft-fallback none`, `--draft-tap block-input`. The MTP layer is not loaded, which is where the 466 MiB figure comes from. Raising `--draft-conf` above 0.35 raises draft acceptance (54 to 67 % on prose, 69 to 81 % on reasoning) and does not raise throughput, so the default stays.
- **No yarn scaling is needed at 1M.** The engine prints `--max-context 1048576 is past the model's trained context of 262144` and suggests `--rope-scaling yarn --rope-scale 4`. That number is the engine's `orig_ctx` fallback for a GGUF with no rope keys, not this model's window: `qwen4exp.context_length` is `1048576` and the card says 1M native. Adding yarn would compress a native window and cost quality. The warning is cosmetic.
- **`--prefill 4096` is deliberate.** A larger chunk's device buffers cannot be borrowed once the 1M KV pool exists and the engine can die between load and READY. Keep 4096.
- **The conversation cache is pinned at 23,296 MiB.** That is the value the control server computed on the 24 GB card. On a different card, adjust it against the host RAM and the unit's `MemoryMax`.
- **The expert profile is uniform 40x256.** The abliteration does not change the router, so the stock expert profile is reused.
- **`TMPDIR` must be stable.** The supervisor forces `/tmp`; an inherited agent scratch directory that gets pruned will make every request fail.
- **No API key by default.** Keep `:8001` on a trusted LAN or tailnet, or set `STRATA_API_KEY` in the env file and restart. The server reports `api_key: false` when the value is empty.
- **One lane per GPU.** The engine and the CPU vision reader fit the 24 GB card once. A second 1M lane does not fit.
- **The publisher's refusal audit is quoted, not re-run.** The companion-style prompts in the 12-case battery did not refuse, but that is not a refusal benchmark.

## Tuning this lane

Three flags in the config were chosen by measurement, not by the engine's defaults. All four arms below ran on the same engine and card in one window, three runs per figure, temperature 0.7, thinking on, cold engine per arm.

| Arm | Prose, 2,273 tokens | Reasoning, 7,988 tokens | Deep, 37,408 tokens | Evictions | Returning turn |
|---|---|---|---|---|---|
| 524,288 defaults | 249.9 t/s | 313.5 t/s | 216.3 t/s | 3 | 639.4 ms |
| `--conversation-cache-min-tokens 2048`, `--kv-resident 32768` | 243.4 t/s | 304.9 t/s | 280.1 t/s | 0 | 59.9 ms |
| the same plus `--draft-conf 0.45` | 252.0 t/s | 312.6 t/s | 254.5 t/s | 0 | 57.4 ms |
| the same plus `--draft-conf 0.55` | 235.1 t/s | 304.0 t/s | 233.1 t/s | 0 | 51.6 ms |

- **`--conversation-cache-min-tokens 2048`** keeps short side requests out of the four parked slots. Without it, a few 30-token calls evict a long conversation and the next turn re-reads it: six distinct short conversations moved the returning turn from 15 ms warm to 639 ms, and the same shape produced 50 evictions in 108 requests on real traffic. At 2048 the returning turn costs 60 ms.
- **`--kv-resident 32768`** is where the vendor default sits; 4096 is what an older config carried. At 4096 the engine reads 2,796 MiB from pinned RAM inside one request and prints `OVERFLOW (too few resident cells)`; at 32768 the same traffic reads 98.6 MiB and the warning stops. It costs 290 MiB of VRAM and no expert slot, and cold prefill is unchanged at about 6,730 t/s.
- **`--draft-conf` stays at its 0.35 default.** Acceptance climbs with it and throughput does not, which is the block drafter's known behaviour: the per-round cost of the drafter, not the acceptance rate, is what decode tracks. 0.55 loses 5.9 % on prose.
- **The 1M window costs 796 MiB of VRAM and 5.15 GiB of KV RAM.** Measured at load: free VRAM 2,119 to 1,323 MiB, pinned KV 5.16 to 10.31 GiB, expert slots unchanged at 10,240. Prefill at 32K is 6,807 t/s against 6,730 before, so shallow traffic pays nothing.

## What is not measured here

- The 1M window at 100 % depth. The deepest probes read 1,001,729 tokens with the passphrase at 97 % (30,000 tokens from the end, 315 s) and 1,012,493 tokens at 85 %. A code planted in the last thousand tokens is untested.
- The house real-work capability gate.
- Long-run agent traffic. The cache eviction pattern is measured on a six-short-conversation probe, not over a day of sessions.
- A broad image battery. Vision is checked with one OCR image.
- An engine A/B against llama.cpp or another runtime on these weights.
- The publisher's 100-prompt refusal audit.
- Cold load time. The loaded footprint is recorded; the time from start to `loaded: true` was not separately recorded.
- General model quality. The 12-case battery is app-style and small, not a general benchmark.
- The GPU power limit. The card is firmware-capped at 150 W and `nvidia-smi -pl` is refused, so a raise was not possible to test.
- The PLE table memory lock. `LimitMEMLOCK=infinity` was measured at +0.6 % prose and +2.9 % reasoning, inside the run-to-run spread on a box with enough RAM that the table is never reclaimed.

## Credits

Every piece this work builds on, with links:

- **Qwen4-35B-A3B** (model, design, training, vision tower, MTP head): [Qwen](https://huggingface.co/Qwen) ([model card](https://huggingface.co/Qwen/Qwen4-35B-A3B), Apache-2.0).
- **The SC117 abliterated UD-IQ4_XS checkpoint and the P3 tensor-transplant recipe**: [SC117](https://huggingface.co/SC117) ([UD-GGUF](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-UD-GGUF), [Strata pack line](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata), Apache-2.0).
- **The stock UD-IQ4_XS shard 2, the BF16 mmproj and the stock quant recipe**: [unsloth](https://huggingface.co/unsloth) ([Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)).
- **Strata** (serving engine, control server, q4_lite shape, pack tools): [Niko1221/Strata](https://github.com/Niko1221/Strata) by [Niko1221](https://github.com/Niko1221) (MIT). The official native pack line is [strata-engine/Qwen4-35B-A3B-Strata](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata).
- **The DFlash2 block drafter**: [RadixArk](https://huggingface.co/RadixArk) ([Qwen4-35B-A3B-Dflash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2), Apache-2.0), packed with Strata's own `tools/dflash2_pack.py`.
- **ggml and llama.cpp** (kernels and file formats): [ggml-org](https://github.com/ggml-org) ([ggml](https://github.com/ggml-org/ggml), [llama.cpp](https://github.com/ggml-org/llama.cpp), MIT).
- **llmapibenchmark** (the throughput tool): [Yoosu-L/llmapibenchmark](https://github.com/Yoosu-L/llmapibenchmark) (MIT).
- **The abliteration method**: [Arditi et al., "Refusal in Language Models Is Mediated by a Single Direction"](https://arxiv.org/abs/2406.11717), and the open abliteration community whose tools and evaluations SC117 credits.

**Licenses:** this repo's scripts, config, unit and notes are Apache-2.0 (see `LICENSE`). The Qwen4-35B-A3B weights, the SC117 abliterated weights, the stock shard, the mmproj and the RadixArk DFlash2 drafter are Apache-2.0 at their sources. Strata is MIT; ggml and llama.cpp are MIT; llmapibenchmark is MIT. No weights are redistributed here.

Not affiliated with Qwen, SC117, Unsloth, Strata or any upstream author.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).
