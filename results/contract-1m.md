# Contract and needle at the 1M window, 2026-12-10

Run with the repo's own kit against the served lane:

```
LANE_URL=http://127.0.0.1:8001 ./scripts/verify.sh
```

```
CHECK served_id PASS model=qwen4-35b-a3b-ud-iq4_xs n_ctx=1048576
CHECK served_context PASS n_ctx=1048576 want=1048576
CHECK chat_generation PASS content='READY'
CHECK prefill_decode PASS prompt_n=3658 prefill=5993.8 t/s decode=340.8 t/s wall=0.8s
CHECK tool_call PASS names=['get_weather']
CHECK vision_ocr PASS content='BLUE-FALCON-42'
SUMMARY ALL_PASS
NEEDLE PASS prompt_n=60068 prefill=6753.2 t/s decode=221.1 t/s wall=9.0s answer='FALCON-NEBULA-7391'
```

Engine 0.1.77, DFlash2 drafting, int8 KV, `--kv-resident 32768`, `--conversation-cache-min-tokens 2048`,
1,048,576 context, vision on the CPU. The prefill and decode figures are single runs on the 3,658-token
contract prompt and the 60,068-token needle prompt; the depth ladder for the full window lives in
`needle-1m.json` and the arm table in `tuning.md`.

The v1.0.0 transcript of the same kit against the 524,288 window is in git history under
`results/vision-recheck.md`.
