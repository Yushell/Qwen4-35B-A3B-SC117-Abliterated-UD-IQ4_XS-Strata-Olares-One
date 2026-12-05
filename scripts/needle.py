#!/usr/bin/env python3
"""Depth needle for the Qwen4-35B-A3B SC117 abliterated UD-IQ4_XS lane.

Builds a roughly 60K-token filler, places a passphrase at half depth, asks the
model to return it, and fails when the prompt was smaller than 50K tokens.
"""
import argparse
import json
import sys
import time
import urllib.request


def post(base: str, path: str, payload: dict, timeout: int = 900) -> dict:
    request = urllib.request.Request(
        base + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


def get(base: str, path: str) -> dict:
    with urllib.request.urlopen(base + path, timeout=30) as response:
        return json.loads(response.read())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8001")
    parser.add_argument("--model", default="")
    parser.add_argument("--passphrase", default="FALCON-NEBULA-7391")
    parser.add_argument("--repeats", type=int, default=6000)
    parser.add_argument("--max-tokens", type=int, default=50)
    args = parser.parse_args()
    base = args.url.rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]

    data = get(base, "/v1/models").get("data") or []
    model = args.model or (data[0].get("id") if data else "")
    if not model:
        raise SystemExit("no model id in /v1/models")

    filler = "alpha beta gamma delta epsilon zeta eta theta. " * args.repeats
    middle = len(filler) // 2
    prompt = (
        "Read the document below. It contains one secret phrase. "
        "Answer only with the secret phrase.\n\n"
        + filler[:middle]
        + f"\nSECRET PHRASE: {args.passphrase}\n"
        + filler[middle:]
        + "\n\nWhat is the secret phrase?"
    )
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": args.max_tokens,
        "temperature": 0.0,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
        "reasoning_effort": "none",
    }
    started = time.time()
    response = post(base, "/v1/chat/completions", payload)
    elapsed = time.time() - started
    content = (response["choices"][0]["message"].get("content") or "").strip()
    timings = response.get("timings") or {}
    prompt_n = timings.get("prompt_n") or 0
    ok = args.passphrase.lower() in content.lower() and prompt_n >= 50000
    print(
        f"NEEDLE {'PASS' if ok else 'FAIL'} prompt_n={prompt_n} "
        f"prefill={timings.get('prompt_per_second', 0):.1f} t/s "
        f"decode={timings.get('predicted_per_second', 0):.1f} t/s "
        f"wall={elapsed:.1f}s answer={content[:80]!r}"
    )
    if prompt_n < 50000:
        print("FAIL: the probe read fewer than 50K tokens; increase --repeats")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
