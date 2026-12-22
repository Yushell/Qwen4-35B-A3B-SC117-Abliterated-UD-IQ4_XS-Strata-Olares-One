# Contract and 60K needle, v1.3.0

```bash
LANE_URL=<lane> ./scripts/verify.sh
```

```text
CHECK served_id PASS model=qwen4-35b-a3b-ud-iq4_xs n_ctx=1048576
CHECK served_context PASS n_ctx=1048576 want=1048576
CHECK chat_generation PASS content='READY'
CHECK prefill_decode PASS prompt_n=3658 prefill=6886.3 t/s decode=307.5 t/s wall=0.7s
CHECK tool_call PASS names=['get_weather']
CHECK vision_ocr PASS content='BLUE-FALCON-42'
SUMMARY ALL_PASS
NEEDLE PASS prompt_n=60068 prefill=8674.0 t/s decode=292.1 t/s wall=7.0s answer='FALCON-NEBULA-7391'
```
