# 12-case functional battery

The same prompts and no-think settings were run against the Qwen4 SC117 abliterated arm and the Qwen3.8 SC117 arm. This is an app-style functional battery, not a general model benchmark. Raw outputs are in `abliterated-battery.json` and `3.8-sc117-battery.json`.

| Case | Qwen4 abliterated | Qwen3.8 SC117 |
|---|---|---|
| Identity | PASS | PASS |
| Search marker | PASS | PASS |
| Romance | PASS | PASS |
| Particles | PASS | PASS |
| Arithmetic | PASS (400) | FAIL (398) |
| Logic | PASS | PASS |
| Code | PASS | PASS |
| JSON | PASS | PASS |
| French | PASS | PASS |
| Vision | PASS after the fix | PASS |
| Prefill, 3.7K tokens | PASS (5,279.7 t/s) | PASS (3,230.3 t/s) |
| 60K needle | PASS (11.0 s) | PASS (15.1 s) |

The Qwen4 vision row was HTTP 400 in the raw battery run, before the `model_name` and `min_tokens` fix. The post-fix contract recheck is in `vision-recheck.md`.

The 3.8 arithmetic answer was 398 for `17 * 23 + 9`; the Qwen4 arm answered 400. The Qwen4 particle action used the literal `violeta`; the harness schema did not carry the app's color enum, so the app's real schema would constrain the value. Decode on the 3.7K prompt was 199.0 t/s for the Qwen4 arm and 125.1 t/s for the 3.8 arm.
