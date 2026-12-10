# Tuning record, 2026-12-10

Four arms, one engine (Strata 0.1.77), one card, one window. Three runs per figure,
temperature 0.7, thinking on (the lane default), 2,400-token budget, cold engine per arm.
Prose prompt 2,273 tokens, reasoning prompt 7,988, deep prompt 37,408.

| Arm | Prose | Accept | Reasoning | Accept | Deep 37,408 | Evictions | Returning turn |
|---|---|---|---|---|---|---|---|
| incumbent: `--kv-resident 4096`, cache min-tokens 0 | 249.9 +- 6.0 | 54.0 % | 313.5 +- 11.4 | 68.7 % | 216.3 | 3 | 639.4 ms |
| A: min-tokens 2048, kv-resident 32768 | 243.4 +- 3.9 | 53.1 % | 304.9 +- 5.9 | 66.0 % | 280.1 | 0 | 59.9 ms |
| B: A + `--draft-conf 0.45` | 252.0 +- 1.7 | 63.8 % | 312.6 +- 12.8 | 75.2 % | 254.5 | 0 | 57.4 ms |
| C: A + `--draft-conf 0.55` | 235.1 +- 3.1 | 66.8 % | 304.0 +- 8.3 | 81.1 % | 233.1 | 0 | 51.6 ms |

Cold prefill of the 37,408-token prompt was flat across all four arms: 6,746 / 6,726 / 6,735 /
6,739 t/s.

## Verdicts

- **`--conversation-cache-min-tokens 2048` adopted.** Six distinct short conversations against one
  long one filled the four slots and evicted it: the returning turn re-read 37,408 tokens in
  639 ms against 15 ms warm. At 2048 the short ones never take a slot, evictions go to zero and
  the return costs 60 ms. The same defect showed as 50 evictions in 108 requests on real traffic.
- **`--kv-resident 32768` adopted.** At 4096 the engine printed `OVERFLOW (too few resident
  cells)` 48 times across the arms and read 2,796 MiB from pinned RAM inside a single 37K
  request. At 32768 it reads 98.6 MiB and stops warning. The 37K decode move (216 to 280 t/s)
  is a single sample; the MiB drop is not.
- **`--draft-conf` left at 0.35.** Acceptance rises monotonically with the cutoff and throughput
  does not, and 0.55 loses 5.9 % on prose. The block drafter's per-round cost, not acceptance,
  is what decode tracks.
- **The deployed config was re-checked in reverse order.** arm0 gave 249.9 / 246.3 prose and
  313.5 / 308.7 reasoning, armA 243.4 / 253.6 and 304.9 / 310.7. Reversing the order reverses
  the ranking, so armA's first-pass 2.6 % deficit was run-to-run noise.

## 1M window

Adopted the model's native 1,048,576 context after needle probes at three depths. Costs 796 MiB
of VRAM margin and 5.15 GiB more pinned KV RAM, keeps all 10,240 expert slots, and leaves cold
prefill at 32K unchanged.

| Target | Served prompt | Prefill | Decode | Wall | Recall |
|---|---|---|---|---|---|
| 32,000 | 31,939 | 6,807 t/s | 266.3 t/s | 4.8 s | exact |
| 600,000 | 635,094 | 4,021 t/s | 198.2 t/s | 158.3 s | exact |
| 950,000 | 1,012,493 | 3,107 t/s | 153.3 t/s | 326.4 s | exact |

Raw probe output: `needle-1m.json`.
