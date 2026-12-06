"""Shared helpers of main-study/tools (region frame, region sample, labelling, accuracy).

Standard library only; run every tool with `python3 -I` (each adds its own directory and
analyzers/common to sys.path). Nothing here writes outside the paths a tool is given.
"""
import csv
import gzip
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MS = os.path.dirname(HERE)
ROOT = os.path.dirname(MS)
COMMON = os.path.join(ROOT, "analyzers", "common")
for p in (COMMON, MS):
    if p not in sys.path:
        sys.path.insert(0, p)
import validate as V  # noqa: E402

LANGS = ("cpp", "rust", "swift", "julia")
MAIN_SEED = "MAIN-2026-12-06"          # main-study/sample/README.md (deviation 1 from sampling-plan 9)
B_BLOCK = 50                           # region-frame.md 1.3
CAP = 200                              # region-frame.md 1.4
LEVELS = ("P0", "P1", "P2", "P3", "F")


def prn(seed, language, key, salt=""):
    """Permanent random number in [0, 1): sha256(f"{seed}|{salt}|{language}|{key}") / 2^256, the
    convention of sampling/scripts/common.py:prn (sampling-plan.md 9: region PRN with salt
    `region` and key `{canonical_url}|{region_id}`, double labelling with salt `double`)."""
    msg = "%s|%s%s|%s" % (seed, salt + "|" if salt else "", language, key)
    return int(hashlib.sha256(msg.encode("utf-8")).hexdigest(), 16) / float(2 ** 256)


def opaque_id(*parts, prefix="T", n=12):
    return prefix + hashlib.sha256("|".join(map(str, parts)).encode("utf-8")).hexdigest()[:n]


def open_text(path, mode="rt"):
    if path.endswith(".gz"):
        return gzip.open(path, mode, encoding="utf-8") if "t" in mode else gzip.open(path, mode)
    return open(path, mode.replace("t", ""), encoding="utf-8")


def read_jsonl(path):
    out = []
    if not path or not os.path.exists(path):
        return out
    with open_text(path) as f:
        for line in f:
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return out


def write_jsonl(path, recs):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open_text(path, "wt") as f:
        for r in recs:
            f.write(json.dumps({k: v for k, v in r.items() if not str(k).startswith("_")}) + "\n")


def read_json(path):
    with open_text(path) as f:
        return json.load(f)


def write_json(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open_text(path, "wt") as f:
        json.dump(obj, f, indent=1, default=str)
        f.write("\n")


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, cols=None):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    cols = cols or sorted({k for r in rows for k in r})
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in r.items()})


def slug_of(repo):
    """Pilot directory convention: https://github.com/owner/name -> owner__name."""
    s = repo.rstrip("/")
    if "://" in s:
        s = s.split("://", 1)[1]
        s = s.split("/", 1)[1] if "/" in s else s
    return s.replace("/", "__").lower()


def fnum(x, default=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def in_ranges(line, ranges):
    return line is not None and any(a <= line <= b for a, b in ranges)


def region_of_anchor(regions_by_path, path, line):
    """regions_by_path: {path: [region dicts with 'ranges']}; returns the region holding the
    anchor line (region-frame.md 1.6) or None."""
    for r in regions_by_path.get(path, ()):
        if in_ranges(line, r["ranges"]):
            return r
    return None


def index_regions(regions):
    by = {}
    for r in regions:
        by.setdefault(r["path"], []).append(r)
    return by


def predicted(rec):
    """A proxy record that predicts a candidate: a site record with status site or undetermined
    (not not_site), in a file of a population language, not vendored, not generated
    (region-frame.md 1.7; test code kept, as in main-study/scripts/region_frame.py)."""
    if not V.counted(rec):
        return False
    if rec.get("language") not in V.POPULATION_LANGS + (None,):
        return False
    ctx = rec.get("context") or {}
    return not ctx.get("vendored") and not ctx.get("generated")


# ---------------------------------------------------------------------- manifests and labels
def _parse(v, default=None):
    if isinstance(v, str) and v[:1] in "[{":
        return json.loads(v)
    return v if v not in (None, "") else default


def load_manifest(manifest_dir):
    """regions.csv and tasks.csv of sample_regions.py: ({region_key: region}, [task rows])."""
    regions = {}
    for r in read_csv(os.path.join(manifest_dir, "regions.csv")):
        r["ranges"] = _parse(r["ranges"], [])
        r["task_ids"] = _parse(r.get("task_ids"), [])
        r["batches"] = _parse(r.get("batches"), [])
        for k in ("pi_i", "w_i", "pi_r_given_i", "pi_r", "site_weight", "prn_region", "prn_double", "M_g", "m_g"):
            r[k] = fnum(r.get(k))
        r["double"] = str(r.get("double")) in ("1", "True", "true")
        regions[r["region_key"]] = r
    tasks = read_csv(os.path.join(manifest_dir, "tasks.csv"))
    for t in tasks:
        t["copy"] = int(t["copy"])
    return regions, tasks


def labels_by_task(labels_root, lang, regions, tasks):
    """{task_id: (labels anchored in the task's region, answer or None, labeller name)} from
    each batch directory's labels.jsonl and answers.jsonl."""
    cache = {}
    out = {}
    for t in tasks:
        b = t["batch"]
        if b not in cache:
            d = os.path.join(labels_root, lang, b)
            cache[b] = (read_jsonl(os.path.join(d, "labels.jsonl")),
                        {a.get("task_id"): a for a in read_jsonl(os.path.join(d, "answers.jsonl"))})
        recs, answers = cache[b]
        reg = regions[t["region_key"]]
        mine = [r for r in recs if r.get("repo") == reg["repo"] and (r.get("anchor") or {}).get("path") == reg["path"]
                and in_ranges((r.get("anchor") or {}).get("line"), reg["ranges"])]
        name = next(((r.get("analyzer") or {}).get("name") for r in recs if r.get("analyzer")), None)
        out[t["task_id"]] = (mine, answers.get(t["task_id"]), name)
    return out
