"""Validate every facts.jsonl.gz of the Swift pilot layout against analyzers/common/ir.schema.json.
    python3 ci/swift/validate_facts.py   (needs jsonschema)"""
import glob, gzip, json, os, sys
import jsonschema
HERE = os.path.dirname(os.path.abspath(__file__))
schema = json.load(open(os.path.join(HERE, "..", "..", "analyzers", "common", "ir.schema.json")))
v = jsonschema.Draft202012Validator(schema)
bad = 0
files = sorted(glob.glob("/home/user/research-work/pilot-runs/swift/*/*/facts.jsonl.gz"))
for p in files:
    n = 0
    with gzip.open(p, "rt") as fh:
        for i, line in enumerate(fh, 1):
            errs = list(v.iter_errors(json.loads(line)))
            if errs:
                n += 1
                if n <= 2:
                    print(p, i, errs[0].message[:200])
    bad += n
print(f"{len(files)} facts files, {bad} invalid facts")
sys.exit(1 if bad else 0)
