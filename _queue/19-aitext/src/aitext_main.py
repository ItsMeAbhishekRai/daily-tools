"""aitext - summarise, rewrite or explain text with a model that runs on your machine.

The default provider is a local Ollama server, so nothing leaves the machine and no
API key is needed. If you already have an OpenAI-compatible endpoint, point the tool
at it with environment variables. Without either, --dry-run still shows the exact
prompt that would be sent.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "llama3.2"
MAX_INPUT = 12000

TASKS = {
    "summarize": "Summarise the text below in {bullets} short bullet points. Keep every name, number and date exact. Do not invent anything.\n\nTEXT:\n{text}",
    "rewrite": "Rewrite the text below so it is clearer and shorter. Keep every fact, name and number. Return only the rewritten text.\n\nTEXT:\n{text}",
    "explain": "Explain the text below for someone new to the topic, in plain language, in under 150 words.\n\nTEXT:\n{text}",
}


def build_prompt(task: str, text: str, bullets: int = 5) -> str:
    """The exact prompt that goes to the model."""
    if task not in TASKS:
        raise ValueError("unknown task {0!r}, use one of: {1}".format(task, ", ".join(sorted(TASKS))))
    if not text.strip():
        raise ValueError("there is no text to work on")
    if len(text) > MAX_INPUT:
        text = text[:MAX_INPUT] + "\n[truncated]"
    return TASKS[task].format(bullets=bullets, text=text)


def provider_from_env(environ=None) -> dict:
    """Work out which endpoint to use. Local Ollama wins over a remote endpoint."""
    environ = os.environ if environ is None else environ
    base = environ.get("AI_BASE_URL")
    key = environ.get("AI_API_KEY")
    if base and key:
        return {"kind": "openai", "base_url": base.rstrip("/"), "api_key": key,
                "model": environ.get("AI_MODEL", "gpt-4o-mini")}
    return {"kind": "ollama", "base_url": environ.get("OLLAMA_URL", OLLAMA_URL).rstrip("/"),
            "model": environ.get("AI_MODEL", DEFAULT_MODEL), "api_key": None}


def default_transport(url: str, payload: bytes, headers: dict, timeout: float) -> bytes:
    request = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def ask(prompt: str, provider: dict, timeout: float = 120.0, transport=None) -> str:
    """Send the prompt and return the model's text. Raises ValueError with a usable message."""
    transport = transport or default_transport

    if provider["kind"] == "ollama":
        url = provider["base_url"] + "/api/generate"
        payload = json.dumps({"model": provider["model"], "prompt": prompt, "stream": False}).encode()
        headers = {"Content-Type": "application/json"}
        try:
            raw = transport(url, payload, headers, timeout)
        except (urllib.error.URLError, OSError) as exc:
            raise ValueError(
                "cannot reach the local model at {0} ({1}). Install Ollama from https://ollama.com, "
                "run `ollama pull {2}`, then try again - or use --dry-run to see the prompt."
                .format(provider["base_url"], exc, provider["model"])
            )
        try:
            return json.loads(raw.decode())["response"].strip()
        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            raise ValueError("the local model returned something unexpected: {0}".format(exc))

    url = provider["base_url"] + "/chat/completions"
    payload = json.dumps(
        {"model": provider["model"], "messages": [{"role": "user", "content": prompt}]}
    ).encode()
    headers = {"Content-Type": "application/json",
               "Authorization": "Bearer " + provider["api_key"]}
    try:
        raw = transport(url, payload, headers, timeout)
    except (urllib.error.URLError, OSError) as exc:
        raise ValueError("cannot reach {0}: {1}".format(provider["base_url"], exc))
    try:
        return json.loads(raw.decode())["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, ValueError, TypeError, AttributeError) as exc:
        raise ValueError("the endpoint returned something unexpected: {0}".format(exc))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="aitext",
        description="Summarise, rewrite or explain text with a local model. No API key required.",
    )
    parser.add_argument("file", nargs="?", help="text file (default: stdin)")
    parser.add_argument("-t", "--task", choices=sorted(TASKS), default="summarize", help="what to do")
    parser.add_argument("-b", "--bullets", type=int, default=5, help="bullets for summarize (default: 5)")
    parser.add_argument("-m", "--model", help="model name (default: llama3.2, or AI_MODEL)")
    parser.add_argument("--dry-run", action="store_true", help="print the prompt and stop - no network")
    parser.add_argument("--timeout", type=float, default=120.0, help="seconds to wait for the model")
    parser.add_argument("--version", action="version", version="aitext 0.1.0")
    args = parser.parse_args(argv)

    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except OSError as exc:
            print("aitext: {0}".format(exc), file=sys.stderr)
            return 2
    else:
        text = sys.stdin.read()

    try:
        prompt = build_prompt(args.task, text, args.bullets)
    except ValueError as exc:
        print("aitext: {0}".format(exc), file=sys.stderr)
        return 2

    # DT-20261215-040: AI_BASE_URL without AI_API_KEY silently fell back to
    # Ollama, so the tool talked to a different endpoint than configured.
    if os.environ.get("AI_BASE_URL") and not os.environ.get("AI_API_KEY"):
        print("aitext: AI_BASE_URL is set but AI_API_KEY is not; refusing to fall back "
              "to the local model. Set AI_API_KEY, or unset AI_BASE_URL.",
              file=sys.stderr)
        return 2

    provider = provider_from_env()
    if args.model:
        provider["model"] = args.model

    if args.dry_run:
        print("# provider: {0} ({1})".format(provider["kind"], provider["model"]))
        print("# {0} characters of prompt, nothing was sent".format(len(prompt)))
        print(prompt)
        return 0

    try:
        print(ask(prompt, provider, args.timeout))
    except ValueError as exc:
        print("aitext: {0}".format(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
