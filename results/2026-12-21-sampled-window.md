# Sampled window, 2026-12-21 (v1.3.0)

Olares One, RTX 5090 Laptop 24 GB, 91 GiB RAM. Strata 0.2.37, Control 0.1.89, Qwen4 engine 0.1.89, SC117 abliterated
UD-IQ4_XS pack, 1,048,576 context, DFlash2 `q4_0-selq4.pack`, int8 KV, `--prefill 8192`. One engine start per arm, in
the order A0 to A7, B1, B2, R83, C1. Server default sampling with fixed seeds. Raw data: `sampled-window.json`.

With exact draft verification the text depends on the seed alone. Every arm on 0.1.89 except B2 wrote the same text as
A0 on every request it ran, so those arms did the same work.

## Arms

| Arm | Configuration | Explanation | Code | Deep, 177,726 tokens | Cold read | VRAM free |
|---|---|---|---|---|---|---|
| A0 | v1.2.0 | 224.0 t/s | 279.8 | 232.5 | 23.38 s | 925 MiB |
| A1 | A0 + `STRATA_VHEAD_BITPLANE=0` | 246.7 | 304.7 | 251.0 | 23.44 s | 1,205 MiB |
| A2 | A1 + `STRATA_HC_SOA128=1`, `STRATA_GDN_PIPE_T8=1` | 247.4 | 305.3 | 250.6 | 23.45 s | 1,205 MiB |
| A3 | A1 + BF16-selector DFlash2 pack | 247.7 | 303.4 | 252.6 | 23.49 s | 1,031 MiB |
| A4 | A1 + `--draft-conf 0.2 --spec 8` | 239.9 | 283.2 | 238.4 | 23.45 s | 1,205 MiB |
| A5 | A1 + `--kv-resident 65536` | 246.9 | | 254.3 | 23.46 s | 873 MiB |
| A6 | A5 + `SELECT_LONG`, `TOPK_MULTI`, `SCORES_DX`, `SELECT_TWO_PASS` | 247.1 | | 275.0 | 22.84 s | 873 MiB |
| A7 | A5 + `SELECT_F16_EXACT=2` | | | 253.8 | 21.69 s | 873 MiB |
| B1 | A5 + `SELECT_LONG`, `TOPK_MULTI`, `SCORES_DX`, `SELECT_F16_EXACT=2` | 247.0 | 304.4 | 275.1 | 21.75 s | 873 MiB |
| B2 | B1 + the `STRATA_PF_MXFP8` prompt-reading set, other text | | | 282.0 | 17.21 s | 873 MiB |
| R83 | engine 0.1.83 with its own config, other text | 246.1 | 278.4 | 273.6 | 30.18 s | 1,303 MiB |
| **C1** | **v1.3.0**: B1 with `--kv-resident 32768` and the conversation flags | **247.1** | **304.9** | **271.0** | **21.66 s** | **1,204 MiB** |

`llmapibenchmark` with the explanation prompt, `-c 1`, 1,000 tokens, on C1: 237.31, 257.44, 231.82, 253.08 and 242.44 t/s,
mean 244.4. It runs without a fixed seed, so it moves with the text.

The deep document is public: 16 files of the Strata documentation at tag v0.2.37, joined and cut at 560,000 characters.
`scripts/sampled-probe.py --strata-docs <clone>` builds it.

## Restarts

The deep session, asked again with the same seed. The answer was identical each time.

| Case | Prompt time |
|---|---|
| no saved session | 21.66 s |
| after a clean stop and start | 1.92 s |
| after the server was killed with SIGKILL | 1.93 s |

The clean stop took 3.1 s, of which 0.9 s wrote the 2.5 GB session, and the lane was loaded again 13 s after it. With only
the engine killed, the same server started a new one on the next request, which took 11 s. With the server killed, the unit
had the lane loaded again after 18 s.

## Quality

Temperature 0, the same weights, a private harness that is not shipped here.

| Suite | engine 0.1.83 | v1.3.0 |
|---|---|---|
| Core | 31/36 | 33/36 |
| Deep (long context, vision, robustness) | 16/17, image cases not run | 21/22, image cases included |
| Agentic | 3/3 | 2/3 |

The agentic miss returned `Decimal('0.03')` where the checker compares with a float; its own 11 tests pass. On 460
continuation prompts cut from public text, the log probability of the true next word differs from engine 0.1.83 by -0.037
with a standard error of 0.053. That test would miss an effect smaller than about 0.1.
