# Vision re-check

Command:

```bash
python3 scripts/contract.py --url http://127.0.0.1:8001 --ctx 524288
```

Output from the served lane:

```text
CHECK served_id PASS model=qwen4-35b-a3b-ud-iq4_xs n_ctx=524288
CHECK served_context PASS n_ctx=524288 want=524288
CHECK chat_generation PASS content='READY'
CHECK prefill_decode PASS prompt_n=3658 prefill=5243.7 t/s decode=203.7 t/s wall=0.8s
CHECK tool_call PASS names=['get_weather']
CHECK vision_ocr PASS content='BLUE-FALCON-42'
SUMMARY ALL_PASS
```

The two settings that make this pass are `vision.min_tokens: 1024` and `vision.max_tokens: 1024`. The config's `model_name` must also be a recognized stock build name so Strata keeps `--vision`.
