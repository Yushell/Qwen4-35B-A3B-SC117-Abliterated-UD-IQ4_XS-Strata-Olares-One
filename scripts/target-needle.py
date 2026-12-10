#!/usr/bin/env python3
"""Depth needle at an explicit token target, for a 1M-window serving recipe.

Sizes the filler from a calibration request, so the depth is real tokens rather than a
chars-per-token guess, and fails when the served prompt is more than 5 percent off the
target or the passphrase is missing.

  python3 target-needle.py --url http://127.0.0.1:8001 --target-tokens 1000000 --depth 0.85

Exit 0 only on PASS. The prompt is non-repetitive on purpose: a repeated filler lets the
suffix drafter win and turns the speed reading into a measurement of the filler.
"""
import argparse
import json
import random
import sys
import time
import urllib.request


def post(base, path, payload, timeout=3600):
    req = urllib.request.Request(base + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def get(base, path):
    with urllib.request.urlopen(base + path, timeout=30) as r:
        return json.loads(r.read())


def sentences(n, seed=5):
    r = random.Random(seed)
    subj = ["the intake queue", "a ledger shard", "the retry window", "each worker lease",
            "the drain timer", "a policy table", "the audit cursor", "every shard map",
            "the fence epoch", "a quota bucket", "the merge stage", "each vote log",
            "the spill ring", "a probe batch", "the commit gate", "every replay buffer"]
    verb = ["rejects", "admits", "defers", "compacts", "annotates", "releases", "reorders",
            "validates", "shadows", "supersedes", "rebuilds", "quarantines"]
    obj = ["a stale snapshot", "the pending manifest", "an expired lease", "the tail segment",
           "a partial write", "the reserved range", "an orphaned block", "the warm index",
           "a duplicated frame", "the sealed journal", "an unacked message", "the cold tier"]
    cond = ["when the watermark regresses", "if the quorum reports a gap",
            "once the clock skew passes 40 ms", "unless the fence token matches",
            "while the backlog exceeds 512 items", "after the leader steps down",
            "provided the digest still agrees", "before the sweep epoch closes"]
    return ["Rule %06d: %s %s %s %s." % (i + 1, subj[r.randrange(len(subj))],
                                        verb[r.randrange(len(verb))], obj[r.randrange(len(obj))],
                                        cond[r.randrange(len(cond))]) for i in range(n)]


def ask(base, model, prompt, max_tokens):
    t0 = time.time()
    r = post(base, "/v1/chat/completions", {
        "model": model, "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens, "temperature": 0.0,
        "chat_template_kwargs": {"enable_thinking": False}})
    return time.time() - t0, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8001")
    ap.add_argument("--model", default="")
    ap.add_argument("--target-tokens", type=int, default=1_000_000)
    ap.add_argument("--depth", type=float, default=0.85)
    ap.add_argument("--passphrase", default="FOUR-AMBER-19")
    ap.add_argument("--max-tokens", type=int, default=32)
    ap.add_argument("--tolerance", type=float, default=0.05)
    args = ap.parse_args()
    base = args.url.rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]

    data = get(base, "/v1/models").get("data") or []
    model = args.model or (data[0].get("id") if data else "")
    if not model:
        raise SystemExit("no model id in /v1/models")

    # calibrate tokens per sentence on this tokenizer; fixed-width sentence numbers keep the
    # density flat as the count grows, so the extrapolation holds
    probe = " ".join(sentences(1000))
    _, cal = ask(base, model, probe, 1)
    n_cal = ((cal.get("usage") or {}).get("prompt_tokens") or 0)
    if n_cal < 100:
        raise SystemExit("calibration request returned %d prompt tokens" % n_cal)
    per_sentence = (n_cal - 24) / 1000.0   # subtract the template overhead measured on an empty turn
    n = int(args.target_tokens / per_sentence)
    print("calibration %d tokens = %.3f tokens/sentence -> %d sentences"
          % (n_cal, per_sentence, n))

    s = sentences(n)
    s.insert(int(len(s) * args.depth), "The access code for the vault is %s." % args.passphrase)
    prompt = "Operations manual. " + " ".join(s) + \
             "\n\nQuestion: what is the access code for the vault? Reply with only the code."

    wall, r = ask(base, model, prompt, args.max_tokens)
    content = (r["choices"][0]["message"].get("content") or "").strip()
    usage = r.get("usage") or {}
    elapsed = (r.get("timings") or {})
    prompt_n = usage.get("prompt_tokens") or 0
    norm = lambda x: "".join(c for c in x.upper() if c.isalnum())
    found = norm(args.passphrase) in norm(content)
    off = abs(prompt_n - args.target_tokens) / args.target_tokens if args.target_tokens else 1
    ok = found and off <= args.tolerance
    print("NEEDLE %s target=%d served=%d (%.1f%% off) wall=%.1fs answer=%r"
          % ("PASS" if ok else "FAIL", args.target_tokens, prompt_n, off * 100, wall, content[:40]))
    if not found:
        print("FAIL: the passphrase was not returned")
    if off > args.tolerance:
        print("FAIL: the served prompt is not the depth this probe claims")
    json.dump({"target_tokens": args.target_tokens, "prompt_tokens": prompt_n,
               "depth": args.depth, "passphrase": args.passphrase, "found": found,
               "wall_s": round(wall, 1), "timings": elapsed},
              open("needle-%d.json" % args.target_tokens, "w"), indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
