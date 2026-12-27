"""DataJuicer-style operator layer for synthesized environment records (stdlib only).

Borrowed design from data-juicer (github.com/datajuicer/data-juicer, Apache-2.0):
  * an OPMetaClass / OP base with typed subclasses Mapper / Filter / Deduplicator / Selector / Pipeline;
  * a name -> class registry (register_op);
  * config-driven pipelines: [{"name": "...", **params}, ...];
  * per-op process stats: total / kept / removed / time_ms (plus removed item ids).
An item is an env-record summary produced from review.review_run:
  {task, method_id, score, verdict, flags, dimensions, entities, has_data_source,
   literal_ids, sensitivity, n_checks, n_tools, n_steps, task_text, ...}
"""
import hashlib
import re
import time

OP_REGISTRY = {}


class OPMetaClass(type):
    def __call__(cls, *args, **kwargs):
        inst = super().__call__(*args, **kwargs)
        inst._init_args, inst._init_kwargs = args, kwargs
        return inst


class OP(metaclass=OPMetaClass):
    _name = ""
    _kind = "base"

    def __init__(self, **kwargs):
        self.kw = kwargs
        self.name = self._name or self.__class__.__name__

    def process(self, dataset):
        raise NotImplementedError

    def run(self, dataset):
        t0 = time.time()
        kept, removed_ids = self.process(list(dataset))
        return kept, removed_ids, {"op": self.name, "kind": self._kind, "total": len(dataset),
                                   "kept": len(kept), "removed": len(removed_ids),
                                   "time_ms": round((time.time() - t0) * 1000, 2)}


class Filter(OP):
    _kind = "filter"

    def keep(self, item):
        raise NotImplementedError

    def process(self, dataset):
        kept, removed = [], []
        for it in dataset:
            (kept if self.keep(it) else removed).append(it)
        return kept, [r.get("task") for r in removed]


class Mapper(OP):
    _kind = "mapper"

    def transform(self, item):
        raise NotImplementedError

    def process(self, dataset):
        out = []
        for it in dataset:
            new = self.transform(dict(it))
            out.append(it if new is None else new)
        return out, []


class Deduplicator(OP):
    _kind = "deduplicator"

    def key(self, item):
        raise NotImplementedError

    def process(self, dataset):
        seen, kept, removed = set(), [], []
        for it in dataset:
            k = self.key(it)
            if k in seen:
                removed.append(it)
            else:
                seen.add(k)
                kept.append(it)
        return kept, [r.get("task") for r in removed]


class Selector(OP):
    _kind = "selector"

    def process(self, dataset):
        raise NotImplementedError


def register_op(name, kind):
    def deco(cls):
        cls._name = name
        cls._kind = kind
        OP_REGISTRY[name] = cls
        return cls
    return deco


def get_op(name, **params):
    cls = OP_REGISTRY.get(name)
    if cls is None:
        raise KeyError("unknown operator: %s (known: %s)" % (name, sorted(OP_REGISTRY)))
    return cls(**params)


def list_ops(kind=None):
    out = []
    for name, cls in sorted(OP_REGISTRY.items()):
        if kind and cls._kind != kind:
            continue
        doc = (cls.__doc__ or "").strip().splitlines()[0] if cls.__doc__ else ""
        out.append({"name": name, "kind": cls._kind, "doc": doc})
    return out


def run_pipeline(dataset, specs):
    """Apply a config pipeline. specs = [{"name": ..., **params}, ...]; returns (kept, stats, dropped)."""
    kept, stats, dropped = list(dataset), [], []
    for spec in specs:
        spec = dict(spec)
        name = spec.pop("name")
        op = get_op(name, **spec)
        kept, removed, st = op.run(kept)
        dropped.extend(removed)
        stats.append(st)
    return kept, stats, dropped


# ------------------------------------------------------------------ Filters
@register_op("filter_verdict", "filter")
class FilterVerdict(Filter):
    """Keep items whose review verdict is in the allowed list."""
    def keep(self, item):
        return item.get("verdict") in self.kw.get("verdicts", ["pass"])


@register_op("filter_min_score", "filter")
class FilterMinScore(Filter):
    """Keep items with review score >= min_score."""
    def keep(self, item):
        return float(item.get("score") or 0) >= float(self.kw.get("min_score", 70))


@register_op("filter_flags_absent", "filter")
class FilterFlagsAbsent(Filter):
    """Drop items that carry any banned review flag."""
    def keep(self, item):
        banned = set(self.kw.get("banned", []))
        return not (banned & set(item.get("flags") or []))


@register_op("filter_has_data_source", "filter")
class FilterHasDataSource(Filter):
    """Keep only items whose env declares a real data_source."""
    def keep(self, item):
        return bool(item.get("has_data_source"))


@register_op("filter_min_entities", "filter")
class FilterMinEntities(Filter):
    """Keep items whose initial_state holds at least min_entities entities."""
    def keep(self, item):
        return int(item.get("entities") or 0) >= int(self.kw.get("min_entities", 15))


@register_op("filter_min_checks", "filter")
class FilterMinChecks(Filter):
    """Keep items with at least min_checks check functions."""
    def keep(self, item):
        return int(item.get("n_checks") or 0) >= int(self.kw.get("min_checks", 4))


@register_op("filter_min_sensitivity", "filter")
class FilterMinSensitivity(Filter):
    """Keep items whose checks flip when final state keys are reverted (sensitivity >= min_ratio)."""
    def keep(self, item):
        return float(item.get("sensitivity") or 0) >= float(self.kw.get("min_ratio", 0.5))


@register_op("filter_max_literal_ids", "filter")
class FilterMaxLiteralIds(Filter):
    """Drop items whose checks hardcode more than max_literal_ids entity-id literals."""
    def keep(self, item):
        return int(item.get("literal_ids") or 0) <= int(self.kw.get("max_literal_ids", 0))


@register_op("filter_task_text_len", "filter")
class FilterTaskTextLen(Filter):
    """Keep items whose task text length is within [min_chars, max_chars]."""
    def keep(self, item):
        n = len(item.get("task_text") or "")
        return self.kw.get("min_chars", 20) <= n <= self.kw.get("max_chars", 600)


CJK = re.compile(r"[\u4e00-\u9fff]")


@register_op("filter_cjk_ratio", "filter")
class FilterCjkRatio(Filter):
    """Keep items with a minimum CJK character ratio in task_text (language guard)."""
    def keep(self, item):
        t = item.get("task_text") or ""
        if not t:
            return False
        return (len(CJK.findall(t)) / max(1, len(t))) >= float(self.kw.get("min_ratio", 0.2))


# ------------------------------------------------------------------ Mappers
@register_op("mapper_add_domain_tag", "mapper")
class MapperAddDomainTag(Mapper):
    """Attach a domain tag to every item."""
    def transform(self, item):
        item["domain"] = self.kw.get("domain", "life_science")
        return item


@register_op("mapper_default_fields", "mapper")
class MapperDefaultFields(Mapper):
    """Ensure default fields exist."""
    def transform(self, item):
        for k, v in self.kw.get("fields", {}).items():
            item.setdefault(k, v)
        return item


@register_op("mapper_truncate_task_text", "mapper")
class MapperTruncateText(Mapper):
    """Truncate task_text to max_chars."""
    def transform(self, item):
        t = item.get("task_text") or ""
        item["task_text"] = t[: int(self.kw.get("max_chars", 360))]
        return item


@register_op("mapper_add_curation_stamp", "mapper")
class MapperCurationStamp(Mapper):
    """Add a curation stamp (stage + operator pipeline version)."""
    def transform(self, item):
        item["curated"] = {"stage": self.kw.get("stage", "curated"),
                           "by": "envdream-ops", "stamp": "op-stamp-v1"}
        return item


# ------------------------------------------------------------------ Deduplicators
def _norm(text):
    return re.sub(r"\s+", " ", (text or "").strip().lower())


@register_op("dedup_by_task_signature", "deduplicator")
class DedupByTaskSignature(Deduplicator):
    """Deduplicate items by normalized task signature."""
    def key(self, item):
        return hashlib.sha1(_norm(item.get("task_text")).encode("utf-8")).hexdigest()


@register_op("dedup_jaccard", "deduplicator")
class DedupJaccard(Deduplicator):
    """Near-duplicate deduplication with character 3-gram Jaccard threshold."""
    def key(self, item):
        return item.get("_jkey") or hashlib.sha1(_norm(item.get("task_text")).encode("utf-8")).hexdigest()

    def process(self, dataset):
        th = float(self.kw.get("threshold", 0.85))

        def sh(t):
            t = _norm(t)
            return {t[i:i + 3] for i in range(max(0, len(t) - 2))}
        kept, kept_sets, removed = [], [], []
        for it in dataset:
            s = sh(it.get("task_text"))
            dup = False
            for ks in kept_sets:
                if ks and s and len(s & ks) / max(1, len(s | ks)) >= th:
                    dup = True
                    break
            if dup:
                removed.append(it)
            else:
                kept.append(it)
                kept_sets.append(s)
        return kept, [r.get("task") for r in removed]


# ------------------------------------------------------------------ Selectors
@register_op("select_topk", "selector")
class SelectTopK(Selector):
    """Select the top-k items by a numeric field (default review score)."""
    def process(self, dataset):
        k = int(self.kw.get("k", 10))
        f = self.kw.get("by", "score")
        kept = sorted(dataset, key=lambda it: -float(it.get(f) or 0))[:k]
        kept_ids = {id(x) for x in kept}
        return kept, [r.get("task") for r in dataset if id(r) not in kept_ids]


@register_op("select_topk_per_method", "selector")
class SelectTopKPerMethod(Selector):
    """Stratified selection: top-k items per method_id by score."""
    def process(self, dataset):
        k = int(self.kw.get("k", 2))
        f = self.kw.get("by", "score")
        groups = {}
        for it in dataset:
            groups.setdefault(it.get("method_id") or "unknown", []).append(it)
        kept = []
        for _, items in sorted(groups.items()):
            kept.extend(sorted(items, key=lambda it: -float(it.get(f) or 0))[:k])
        kept_ids = {id(x) for x in kept}
        return kept, [r.get("task") for r in dataset if id(r) not in kept_ids]
