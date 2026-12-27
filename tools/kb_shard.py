#!/usr/bin/env python3
"""Split kb/documents.jsonl into kb/shards/docs-XX.jsonl pieces (<= ~140KB each)."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "kb", "documents.jsonl")
DST = os.path.join(ROOT, "kb", "shards")
LIMIT = 140000


def main():
    lines = [l for l in open(SRC, encoding="utf-8") if l.strip()]
    os.makedirs(DST, exist_ok=True)
    for f in os.listdir(DST):
        if f.endswith(".jsonl"):
            os.remove(os.path.join(DST, f))
    part, size, n = 1, 0, 0
    out = []
    cur = []
    for l in lines:
        b = len(l.encode())
        if cur and size + b > LIMIT:
            out.append((part, "".join(cur))); part += 1; cur, size = [], 0
        cur.append(l); size += b
    if cur:
        out.append((part, "".join(cur)))
    for p, content in out:
        with open(os.path.join(DST, "docs-%02d.jsonl" % p), "w", encoding="utf-8") as f:
            f.write(content)
    print("shards:", len(out), [( "docs-%02d.jsonl" % p, os.path.getsize(os.path.join(DST, "docs-%02d.jsonl" % p))) for p, _ in out])


if __name__ == "__main__":
    main()
