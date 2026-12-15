"""docask - ask questions about your own text files, offline.

The default mode is plain retrieval: it scores every paragraph in a folder against
your question and shows the best passages. No model, no network, no API key.

Add `--model` and the best passages are sent to a local Ollama model to be written
up as an answer. Retrieval still happens locally either way.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "llama3.2"
SUFFIXES = (".md", ".txt", ".rst", ".py", ".json", ".yml", ".yaml")
STOPWORDS = {
    "the", "and", "for", "are", "but", "not", "you", "all", "any", "can", "how",
    "what", "why", "when", "where", "with", "this", "that", "from", "have", "has",
    "does", "did", "was", "were", "will", "would", "should", "could", "into",
    "about", "there", "their", "them", "then", "than", "out", "its", "our", "your",
}


def tokenize(text: str):
    """Lowercase words, stopwords and one-letter words removed."""
    words = re.findall(r"[a-z0-9_]+", text.lower())
    return [word for word in words if len(word) > 2 and word not in STOPWORDS]


def chunk_text(text: str, max_chars: int = 900):
    """Split into paragraphs, then break any paragraph that is too long."""
    chunks = []
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block:
            continue
        while len(block) > max_chars:
            cut = block.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            chunks.append(block[:cut].strip())
            block = block[cut:].strip()
        if block:
            chunks.append(block)
    return chunks


def load_docs(folder: str, errors=None):
    """Every readable chunk in a folder, with its source file.

    DT-20261215-044: walk errors are collected instead of swallowed.
    """

    def onerror(err):
        if errors is not None:
            errors.append(err)

    docs = []
    for root, _dirs, files in os.walk(folder, onerror=onerror):
        for name in sorted(files):
            if not name.lower().endswith(SUFFIXES):
                continue
            path = os.path.join(root, name)
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as handle:
                    text = handle.read()
            except OSError:
                continue
            for index, chunk in enumerate(chunk_text(text)):
                docs.append({"path": os.path.relpath(path, folder), "index": index, "text": chunk})
    return docs


def search(question: str, docs, top: int = 3):
    """Rank chunks by rare-word overlap with the question. Higher is better."""
    query = Counter(tokenize(question))
    if not query or not docs:
        return []
    total = len(docs)
    document_frequency = Counter()
    for doc in docs:
        for token in set(tokenize(doc["text"])):
            document_frequency[token] += 1

    scored = []
    for doc in docs:
        tokens = Counter(tokenize(doc["text"]))
        score = 0.0
        for token, weight in query.items():
            if token not in tokens:
                continue
            rarity = math.log((total + 1) / (document_frequency[token] + 0.5))
            score += weight * (1 + math.log(tokens[token])) * rarity
        if score > 0:
            scored.append((round(score, 3), doc))
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[:top]


def build_answer_prompt(question: str, hits) -> str:
    context = "\n\n".join(
        "[{0}] {1}".format(hit[1]["path"], hit[1]["text"]) for hit in hits
    )
    return (
        "Answer the question using only the passages below. If the answer is not there, "
        "say you could not find it. Quote file names when you use them.\n\n"
        "PASSAGES:\n{0}\n\nQUESTION: {1}".format(context, question)
    )


def ask_model(prompt: str, model: str, url: str = OLLAMA_URL, timeout: float = 120.0, transport=None):
    """Send the prompt to a local Ollama model."""
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode()
    headers = {"Content-Type": "application/json"}
    try:
        if transport is None:
            request = urllib.request.Request(url, data=payload, headers=headers, method="POST")
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read()
        else:
            raw = transport(url, payload, headers, timeout)
    except (urllib.error.URLError, OSError) as exc:
        raise ValueError(
            "cannot reach the local model at {0} ({1}). Install Ollama from https://ollama.com "
            "and run `ollama pull {2}`, or drop --model to just see the passages."
            .format(url, exc, model)
        )
    try:
        return json.loads(raw.decode())["response"].strip()
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        # DT-20261215-039: {"response": null} raised AttributeError, which the
        # old handler did not catch, so the tool printed a traceback.
        raise ValueError("the local model returned something unexpected: {0}".format(exc))


def render(question: str, hits) -> str:
    if not hits:
        return "no passage in this folder mentions that"
    lines = ["best passages for: {0}".format(question), ""]
    for score, doc in hits:
        first_line = doc["text"].splitlines()[0][:100]
        lines.append("{0:>6.3f}  {1}  #{2}".format(score, doc["path"], doc["index"] + 1))
        lines.append("        " + first_line)
        lines.append("")
    return "\n".join(lines).rstrip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="docask",
        description="Ask questions about your own text files. Retrieval is local; a model is optional.",
    )
    parser.add_argument("folder", help="folder of .md/.txt files to search")
    parser.add_argument("-q", "--ask", required=True, help="your question")
    parser.add_argument("-k", "--top", type=int, default=3, help="how many passages (default: 3)")
    parser.add_argument("--model", help="write an answer with this local model instead of listing passages")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--version", action="version", version="docask 0.1.0")
    args = parser.parse_args(argv)

    # DT-20261215-038: a negative --top returned all but the last N passages.
    if args.top < 1:
        print("docask: --top must be at least 1", file=sys.stderr)
        return 2
    if not os.path.isdir(args.folder):
        print("docask: {0} is not a folder".format(args.folder), file=sys.stderr)
        return 2

    docs = load_docs(args.folder)
    if not docs:
        print("docask: no readable documents in {0}".format(args.folder), file=sys.stderr)
        return 2

    hits = search(args.ask, docs, args.top)
    if args.json:
        print(json.dumps({"question": args.ask,
                          "hits": [{"score": score, **doc} for score, doc in hits]}, indent=2))
        return 0 if hits else 1

    if args.model:
        if not hits:
            print(render(args.ask, hits))
            return 1
        try:
            print(ask_model(build_answer_prompt(args.ask, hits), args.model))
        except ValueError as exc:
            print("docask: {0}".format(exc), file=sys.stderr)
            return 1
        return 0

    print(render(args.ask, hits))
    return 0 if hits else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
