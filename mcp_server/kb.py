"""Envdream knowledge base: persistent JSONL store + zvec hybrid index (FTS BM25 + dense vector).

Design
------
* Source of truth: <root>/kb/documents.jsonl (one JSON document per line, append-only, flock guarded).
* Working index: a zvec collection under ENVDREAM_KB_INDEX_DIR or <tmp>/envdream_kb_index. It is rebuilt
  automatically whenever the JSONL store changes. zvec vector indexes need a local filesystem (the
  workspace may be a network mount where zvec's vector index cannot be created), so the index is
  materialised in the local temp dir and always reconstructible from the JSONL.
* Retrieval: hybrid of zvec FTS (jieba tokenizer, BM25) and zvec dense-vector query (cosine over
  deterministic 256-d hashed character-ngram embeddings), fused with Reciprocal Rank Fusion.
* Fallback: if zvec is unavailable the module degrades to a stdlib lexical + hashed-vector scorer.
"""
import fcntl
import hashlib
import json
import math
import os
import re
import shutil
import tempfile
import time

DIM = 256
CJK = re.compile(r"[\u4e00-\u9fff]")
WARD = re.compile(r"[a-z0-9_]+")


def embed(text, dim=DIM):
    """Deterministic hashed embedding (char 3-grams + CJK bigrams + ascii words), L2-normalised."""
    s = text or ""
    vec = [0.0] * dim
    feats = WARD.findall(s.lower())
    chars = CJK.findall(s)
    feats += ["".join(chars[i:i + 2]) for i in range(len(chars) - 1)]
    feats += [s[i:i + 3] for i in range(len(s) - 2)]
    for f in feats:
        h = hashlib.blake2b(f.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(h[:4], "little") % dim
        sign = 1.0 if (h[4] & 1) else -1.0
        vec[idx] += sign * (1.0 + 0.25 * min(len(f), 6))
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def _cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


def _lex_tokens(text):
    s = text or ""
    toks = set(WARD.findall(s.lower()))
    chars = CJK.findall(s)
    toks |= {"".join(chars[i:i + 2]) for i in range(len(chars) - 1)}
    return toks


class KB:
    def __init__(self, root):
        self.root = root
        self.store = os.path.join(root, "kb", "documents.jsonl")
        self.index_dir = os.environ.get("ENVDREAM_KB_INDEX_DIR") or os.path.join(
            tempfile.gettempdir(), "envdream_kb_index")
        os.makedirs(os.path.dirname(self.store), exist_ok=True)
        self._col = None
        self._zvec_mod = None
        self._zvec_checked = False
        self._zvec_err = None
        self._synced_sig = None

    # ------------------------------------------------------------ store
    def _store_files(self):
        """documents.jsonl plus any kb/shards/*.jsonl (the repo ships shards to stay under connector limits)."""
        files = []
        if os.path.exists(self.store):
            files.append(self.store)
        shard_dir = os.path.join(self.root, "kb", "shards")
        if os.path.isdir(shard_dir):
            files.extend(os.path.join(shard_dir, f) for f in sorted(os.listdir(shard_dir))
                         if f.endswith(".jsonl"))
        return files

    def docs(self):
        out, seen = [], set()
        for fp in self._store_files():
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except Exception:  # noqa: BLE001
                    continue
                if d.get("id") in seen:
                    continue
                seen.add(d.get("id"))
                out.append(d)
        return out

    def _signature(self):
        try:
            sig = []
            for fp in self._store_files():
                st = os.stat(fp)
                sig.append((fp, st.st_size, st.st_mtime_ns))
            return tuple(sig)
        except OSError:
            return (0, 0)

    def add(self, text, title=None, kind="note", source="", meta=None, doc_id=None):
        text = (text or "").strip()
        if not text:
            raise ValueError("text is required")
        did = doc_id or ("kb_" + hashlib.blake2b(
            (kind + "|" + (title or "") + "|" + text[:200] + "|" + str(time.time_ns())).encode(),
            digest_size=8).hexdigest())
        if doc_id and any(d.get("id") == did for d in self.docs()):
            return {"id": did, "n_docs": len(self.docs()), "skipped": True}
        doc = {"id": did, "kind": kind or "note", "title": title or (text[:48] + ("…" if len(text) > 48 else "")),
               "text": text, "source": source or "", "meta": meta or {}, "ts": int(time.time())}
        line = json.dumps(doc, ensure_ascii=False)
        os.makedirs(os.path.dirname(self.store), exist_ok=True)
        with open(self.store, "a", encoding="utf-8") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            f.write(line + "\n")
            f.flush()
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        return {"id": did, "n_docs": len(self.docs())}

    # ------------------------------------------------------------ zvec index
    def _zvec(self):
        if not self._zvec_checked:
            self._zvec_checked = True
            try:
                import zvec  # noqa: PLC0415
                self._zvec_mod = zvec
            except Exception as e:  # noqa: BLE001
                self._zvec_err = "%s: %s" % (type(e).__name__, e)
        return self._zvec_mod

    def _ensure_index(self):
        z = self._zvec()
        if z is None:
            return None
        sig = self._signature()
        if self._col is not None and self._synced_sig == sig:
            return self._col
        try:
            if self._col is not None:
                try:
                    self._col.close()
                except Exception:  # noqa: BLE001
                    pass
                self._col = None
            shutil.rmtree(self.index_dir, ignore_errors=True)
            os.makedirs(self.index_dir, exist_ok=True)
            schema = z.CollectionSchema(
                name="envdream_kb",
                fields=[
                    z.FieldSchema("title", z.DataType.STRING, index_param=z.FtsIndexParam(tokenizer_name="jieba")),
                    z.FieldSchema("text", z.DataType.STRING, index_param=z.FtsIndexParam(tokenizer_name="jieba")),
                    z.FieldSchema("kind", z.DataType.STRING, index_param=z.InvertIndexParam()),
                    z.FieldSchema("source", z.DataType.STRING),
                    z.FieldSchema("ts", z.DataType.INT64),
                    z.FieldSchema("meta", z.DataType.STRING),
                ],
                vectors=[z.VectorSchema("embedding", z.DataType.VECTOR_FP32, DIM,
                                        index_param=z.HnswIndexParam(metric_type=z.MetricType.COSINE))],
            )
            col = z.create_and_open(path=os.path.join(self.index_dir, "col"), schema=schema)
            docs = self.docs()
            if docs:
                batch = []
                for d in docs:
                    batch.append(z.Doc(
                        id=d["id"], vectors={"embedding": embed((d.get("title") or "") + " " + (d.get("text") or ""))},
                        fields={"title": d.get("title") or "", "text": d.get("text") or "",
                                "kind": d.get("kind") or "note", "source": d.get("source") or "",
                                "ts": int(d.get("ts") or 0),
                                "meta": json.dumps(d.get("meta") or {}, ensure_ascii=False)}))
                # insert in chunks of 200
                for i in range(0, len(batch), 200):
                    col.insert(batch[i:i + 200])
            try:
                col.flush()
            except Exception:  # noqa: BLE001
                pass
            self._col = col
            self._synced_sig = sig
            self._zvec_err = None
            return self._col
        except Exception as e:  # noqa: BLE001
            self._zvec_err = "%s: %s" % (type(e).__name__, e)
            self._col = None
            return None

    # ------------------------------------------------------------ search
    def search(self, query, topk=5, kind=None):
        query = (query or "").strip()
        if not query:
            raise ValueError("query is required")
        topk = max(1, min(50, int(topk or 5)))
        docs = self.docs()
        by_id = {d["id"]: d for d in docs}
        col = self._ensure_index() if docs else None
        ranked = []
        if col is not None:
            z = self._zvec()
            rrf = {}
            matched = {}
            q2 = query.replace(" ", " OR ") if " " in query else query
            try:
                fts_q = z.Query(field_name="text", fts=z.Fts(match_string=query),
                                param=z.FtsQueryParam(default_operator="OR"))
                for rank, r in enumerate(col.query(fts_q, topk=min(50, topk * 4)), 1):
                    if r.id in by_id:
                        rrf[r.id] = rrf.get(r.id, 0.0) + 1.0 / (60.0 + rank)
                        matched[r.id] = "fts"
            except Exception:  # noqa: BLE001
                pass
            try:
                for rank, r in enumerate(col.query(z.Query(field_name="embedding", vector=embed(query)),
                                                   topk=min(50, topk * 4)), 1):
                    if r.id in by_id:
                        rrf[r.id] = rrf.get(r.id, 0.0) + 1.0 / (60.0 + rank)
                        matched[r.id] = (matched.get(r.id, "") + "+vec").lstrip("+")
            except Exception:  # noqa: BLE001
                pass
            for did, sc in sorted(rrf.items(), key=lambda kv: -kv[1]):
                d = by_id[did]
                if kind and d.get("kind") != kind:
                    continue
                ranked.append({"id": did, "score": round(sc, 5), "matched_by": matched.get(did, ""),
                               "kind": d.get("kind"), "title": d.get("title"),
                               "snippet": (d.get("text") or "")[:180], "source": d.get("source"),
                               "meta": d.get("meta") or {}})
                if len(ranked) >= topk:
                    break
        if not ranked:
            # fallback: hashed-vector cosine + lexical overlap
            qvec = embed(query)
            qtok = _lex_tokens(query)
            scored = []
            for d in docs:
                if kind and d.get("kind") != kind:
                    continue
                txt = (d.get("title") or "") + " " + (d.get("text") or "")
                cos = _cosine(qvec, embed(txt))
                dtok = _lex_tokens(txt)
                lex = (len(qtok & dtok) / (len(qtok) or 1)) if qtok else 0.0
                scored.append((0.6 * cos + 0.4 * lex, d))
            for sc, d in sorted(scored, key=lambda x: -x[0])[:topk]:
                ranked.append({"id": d["id"], "score": round(sc, 5), "matched_by": "fallback",
                               "kind": d.get("kind"), "title": d.get("title"),
                               "snippet": (d.get("text") or "")[:180], "source": d.get("source"),
                               "meta": d.get("meta") or {}})
        return ranked

    def stats(self):
        docs = self.docs()
        by_kind = {}
        for d in docs:
            by_kind[d.get("kind") or "note"] = by_kind.get(d.get("kind") or "note", 0) + 1
        col = self._ensure_index() if docs else None
        return {"n_docs": len(docs), "by_kind": by_kind,
                "backend": "zvec(fts+vector)" if col is not None else "fallback(hashed-vector+lexical)",
                "vector_dim": DIM, "store": self.store, "index_dir": self.index_dir,
                "zvec_installed": self._zvec() is not None, "zvec_error": self._zvec_err}

    def list(self, kind=None, limit=20):
        docs = self.docs()
        if kind:
            docs = [d for d in docs if d.get("kind") == kind]
        docs = sorted(docs, key=lambda d: -(d.get("ts") or 0))[: int(limit or 20)]
        return [{"id": d["id"], "kind": d.get("kind"), "title": d.get("title"),
                 "source": d.get("source"), "ts": d.get("ts")} for d in docs]
