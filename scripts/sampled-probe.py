#!/usr/bin/env python3
"""Decode speed at the temperatures real clients use, with a fixed seed.

A temperature 0 probe can speed up in the same engine change that slows normal replies, so this one keeps the
server's default sampling and fixes the seed. With exact draft verification the text depends on the seed alone:
two configurations that write the same text did the same work, and the hash shows it.

  python3 sampled-probe.py --url http://127.0.0.1:8001 --out before.json
  python3 sampled-probe.py --url http://127.0.0.1:8001 --out after.json --compare before.json
  python3 sampled-probe.py --document long.txt             adds a deep session on that text
  python3 sampled-probe.py --strata-docs ~/Strata          builds the deep document of the results table

ms/win is decode time per verify window (generated tokens minus accepted drafts). On a quiet machine it repeats
within about 1 percent, while tokens per second also moves with the text.
"""
import argparse
import hashlib
import json
import os
import subprocess
import time
import urllib.request

EXPLAIN = ("Explain the trade-offs of Raft consensus in distributed systems, then write a Python script that "
           "simulates a network partition and proves why it's safe.")
CODE = ("Write a Python module with a thread-safe LRU cache that supports per-entry TTL, a max size in bytes, "
        "and hit/miss statistics. Include docstrings and a small unittest suite.")
ESSAY = "Write exactly 300 words about how photosynthesis works. Plain prose only."
DEEP = ("\n\nUsing only the document above, explain in detail how the conversation cache, its checkpoints and its "
        "SSD tier work together, when each one is used, and what a user should change for long agent sessions. "
        "Write at least 700 words.")
DOC_TAG, DOC_CHARS = "v0.2.37", 560000
DOC_FILES = ("DETAILS", "BATCHING", "QWEN4_35B", "TERMINAL", "INTEL", "AMD_HIP", "MULTI_GPU", "NVFP4", "INSTALL",
             "MODELS", "HOW_IT_WORKS", "IMAGES", "TROUBLESHOOTING", "OLDER_GPUS", "STRIX_HALO", "DOCKER")


def call(base, path, body=None, timeout=1800):
    req = urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None,
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def strata_document(repo):
    parts = []
    for name in DOC_FILES:
        text = subprocess.run(["git", "-C", os.path.expanduser(repo), "show", "%s:docs/%s.md" % (DOC_TAG, name)],
                              capture_output=True, text=True, check=True).stdout
        parts.append("# FILE %s.md\n\n%s" % (name, text))
    return "\n\n".join(parts)[:DOC_CHARS]


def run(base, model, group, seed, prompt, max_tokens, **extra):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens, "seed": seed}
    body.update(extra)
    d = call(base, "/v1/chat/completions", body)
    t = d.get("timings") or {}
    n, acc = t.get("predicted_n") or 0, t.get("draft_n_accepted") or 0
    if n <= acc:
        raise SystemExit("the server returned no usable timings: %s" % t)
    msg = d["choices"][0]["message"]
    text = (msg.get("reasoning_content") or "") + "\0" + (msg.get("content") or "")
    rec = {"group": group, "seed": seed, "prompt_tokens": d["usage"]["prompt_tokens"], "cached": t.get("cache_n"),
           "prompt_ms": t.get("prompt_ms"), "completion_tokens": d["usage"]["completion_tokens"], "decoded": n,
           "decode_ms": t["predicted_ms"], "drafts_offered": t.get("draft_n"), "drafts_accepted": acc,
           "text_sha": hashlib.sha256(text.encode()).hexdigest()[:12]}
    print("  %-8s seed %d  prompt %7d (%7d cached) %8.0f ms | %5d tok %7.1f t/s %6.2f ms/win  %s"
          % (group, seed, rec["prompt_tokens"], rec["cached"] or 0, rec["prompt_ms"] or 0, n, 1000.0 * n / t["predicted_ms"],
             t["predicted_ms"] / (n - acc), rec["text_sha"]), flush=True)
    return rec


def summarise(recs):
    out = {}
    for g in dict.fromkeys(r["group"] for r in recs):
        v = [r for r in recs if r["group"] == g]
        n, ms = sum(r["decoded"] for r in v), sum(r["decode_ms"] for r in v)
        w = n - sum(r["drafts_accepted"] for r in v)
        out[g] = {"requests": len(v), "tok_s": round(1000.0 * n / ms, 1), "ms_win": round(ms / w, 2),
                  "tok_win": round(n / w, 2), "text_sha": [r["text_sha"] for r in v]}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default=os.environ.get("LANE_URL", "http://127.0.0.1:8001"))
    ap.add_argument("--model", default="")
    ap.add_argument("--document", help="text file for the deep session")
    ap.add_argument("--strata-docs", help="a Strata git clone; builds the document used in results/")
    ap.add_argument("--out", help="write the records as JSON")
    ap.add_argument("--compare", help="an earlier --out file")
    args = ap.parse_args()
    base = args.url.rstrip("/")
    base = base[:-3] if base.endswith("/v1") else base
    model = args.model or call(base, "/v1/models")["data"][0]["id"]
    once = {"strata_checkpoint": False}     # one-shot requests: leave no session behind

    call(base, "/v1/chat/completions", {"model": model, "messages": [{"role": "user", "content": "Say hi."}],
                                        "max_tokens": 60, "seed": 99, **once})     # first-use costs
    recs = [run(base, model, "explain", s, EXPLAIN, 1000, **once) for s in (1, 2, 3, 4)]
    recs += [run(base, model, "code", s, CODE, 1000, reasoning_effort="low", **once) for s in (1, 2)]
    document = strata_document(args.strata_docs) if args.strata_docs else \
        open(args.document, encoding="utf-8").read() if args.document else ""
    if document:
        recs += [run(base, model, "deep", s, document + DEEP, 900, reasoning_effort="low") for s in (1, 2, 3)]
    recs.append(run(base, model, "greedy", 0, ESSAY, 3000, temperature=0, **once))

    summary = summarise(recs)
    before = json.load(open(args.compare))["summary"] if args.compare else {}
    for g, s in summary.items():
        line = "== %-8s %7.1f t/s  %6.2f ms/win  %5.2f tok/win" % (g, s["tok_s"], s["ms_win"], s["tok_win"])
        if g in before:
            b = before[g]
            line += "  | before %.1f t/s, %+.1f%%, same text: %s" % (
                b["tok_s"], 100.0 * (s["tok_s"] / b["tok_s"] - 1), "yes" if s["text_sha"] == b["text_sha"] else "NO")
        print(line)
    if args.out:
        with open(args.out, "w") as f:
            json.dump({"when": time.strftime("%Y-%m-%d"), "model": model, "summary": summary, "requests": recs}, f, indent=1)


if __name__ == "__main__":
    main()
