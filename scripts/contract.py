#!/usr/bin/env python3
"""Contract checks for the Qwen4-35B-A3B SC117 abliterated UD-IQ4_XS lane.

Usage:
  python3 contract.py --url http://127.0.0.1:8001
  python3 contract.py --url http://127.0.0.1:8001 --model qwen4-35b-a3b-ud-iq4_xs --ctx 1048576

Runs served id and context, a 3.7K-token prefill and decode, one chat
generation, one forced tool call and one vision OCR read. The model id is
read from /v1/models when --model is omitted.
"""
import argparse
import base64
import io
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


def get(base: str, path: str, timeout: int = 30) -> dict:
    with urllib.request.urlopen(base + path, timeout=timeout) as response:
        return json.loads(response.read())


def model_and_context(base: str, requested: str) -> tuple[str, int | None]:
    data = get(base, "/v1/models").get("data") or []
    ids = [item.get("id") for item in data]
    if not ids:
        raise SystemExit("no model id in /v1/models")
    model = requested or ids[0]
    if requested and requested not in ids:
        raise SystemExit(f"requested model {requested!r} not served; ids={ids}")
    first = data[0]
    context = (first.get("meta") or {}).get("n_ctx") or first.get("context_length")
    return model, context


def make_vision_image(text: str) -> str:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (640, 240), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64
        )
    except Exception:
        font = ImageFont.load_default()
    draw.text((30, 80), text, fill="black", font=font)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8001")
    parser.add_argument("--model", default="")
    parser.add_argument("--ctx", type=int, default=0)
    parser.add_argument("--vision-text", default="BLUE-FALCON-42")
    parser.add_argument("--no-vision", action="store_true")
    args = parser.parse_args()
    base = args.url.rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]

    fails: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(f"CHECK {name} {'PASS' if ok else 'FAIL'} {detail}")
        if not ok:
            fails.append(name)

    try:
        model, context = model_and_context(base, args.model)
        check("served_id", bool(model), f"model={model} n_ctx={context}")
    except Exception as error:
        check("served_id", False, repr(error))
        print("SUMMARY FAILED:" + ",".join(fails))
        return 1

    if args.ctx:
        check("served_context", context == args.ctx, f"n_ctx={context} want={args.ctx}")

    flags = {
        "chat_template_kwargs": {"enable_thinking": False},
        "reasoning_effort": "none",
    }

    try:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "Reply with the single word READY."}],
            "max_tokens": 100,
            "temperature": 0.0,
            "stream": False,
            **flags,
        }
        response = post(base, "/v1/chat/completions", payload)
        content = (response["choices"][0]["message"].get("content") or "").strip()
        check("chat_generation", "READY" in content.upper(), f"content={content[:80]!r}")
    except Exception as error:
        check("chat_generation", False, repr(error))

    try:
        filler = "The quick brown fox jumps over the lazy dog. " * 360
        prompt = (
            f"Unique run {time.time_ns()}. Summarise the following text in one sentence.\n\n"
            + filler
        )
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 128,
            "temperature": 0.0,
            "stream": False,
            **flags,
        }
        started = time.time()
        response = post(base, "/v1/chat/completions", payload)
        elapsed = time.time() - started
        timings = response.get("timings") or {}
        prompt_n = timings.get("prompt_n") or 0
        prefill = timings.get("prompt_per_second") or 0
        decode = timings.get("predicted_per_second") or 0
        check(
            "prefill_decode",
            prompt_n >= 3000 and decode > 50,
            f"prompt_n={prompt_n} prefill={prefill:.1f} t/s decode={decode:.1f} t/s wall={elapsed:.1f}s",
        )
    except Exception as error:
        check("prefill_decode", False, repr(error))

    try:
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_weather",
                    "description": "Get the current weather for a city",
                    "parameters": {
                        "type": "object",
                        "properties": {"city": {"type": "string"}},
                        "required": ["city"],
                    },
                },
            }
        ]
        payload = {
            "model": model,
            "messages": [
                {"role": "user", "content": "What is the weather in Paris? Use the tool."}
            ],
            "tools": tools,
            "tool_choice": "auto",
            "max_tokens": 300,
            "temperature": 0.0,
            **flags,
        }
        response = post(base, "/v1/chat/completions", payload)
        calls = response["choices"][0]["message"].get("tool_calls") or []
        names = [call.get("function", {}).get("name") for call in calls]
        check("tool_call", "get_weather" in names, f"names={names}")
    except Exception as error:
        check("tool_call", False, repr(error))

    if not args.no_vision:
        try:
            image = make_vision_image(args.vision_text)
            payload = {
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Read the exact text in this image. Reply with only that text.",
                            },
                            {"type": "image_url", "image_url": {"url": image}},
                        ],
                    }
                ],
                "max_tokens": 200,
                "temperature": 0.0,
                "stream": False,
                **flags,
            }
            response = post(base, "/v1/chat/completions", payload)
            content = response["choices"][0]["message"].get("content") or ""
            want = args.vision_text.upper().replace(" ", "").replace("-", "")
            got = content.upper().replace(" ", "").replace("-", "")
            check("vision_ocr", want in got, f"content={content.strip()[:80]!r}")
        except Exception as error:
            check("vision_ocr", False, repr(error))

    print("SUMMARY", "ALL_PASS" if not fails else "FAILED:" + ",".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
