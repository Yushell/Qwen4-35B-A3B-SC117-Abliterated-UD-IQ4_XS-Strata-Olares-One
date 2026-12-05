# 60K depth needle

Command:

```bash
python3 scripts/needle.py --url http://127.0.0.1:8001
```

Output from the served lane:

```text
NEEDLE PASS prompt_n=60068 prefill=5563.9 t/s decode=287.6 t/s wall=11.0s answer='FALCON-NEBULA-7391'
```

The needle sits at half depth in a repeated filler. The probe fails if the server reports fewer than 50K prompt tokens, so a shortened filler cannot pass as a deep test. The earlier 12-case battery used a 60,091-token filler and returned the same passphrase in 11.03 s.
