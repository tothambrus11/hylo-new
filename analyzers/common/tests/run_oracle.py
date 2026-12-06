"""Oracle test: ideal level-F facts (tests/oracle/<lang>_facts.py) -> engine -> validate.py -> compare.py.

Run from analyzers/common:  python3 tests/run_oracle.py [--out DIR]
Writes <DIR>/<lang>.oracle.records.jsonl and the comparator's markdown/json; prints the pass rate.
Exit status 0 when every step ran (failures of idioms are results, see codebook-issues.md section B).
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COMMON = os.path.dirname(HERE)
LANGS = ["cpp", "rust"]


def run(cmd):
    r = subprocess.run(cmd, cwd=COMMON, capture_output=True, text=True)
    if r.returncode not in (0,):
        sys.stderr.write(r.stdout + r.stderr)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    total = passed = 0
    for lang in LANGS:
        run([sys.executable, os.path.join(HERE, "oracle", f"{lang}_facts.py")])
        facts = os.path.join(HERE, "oracle", f"{lang}.facts.jsonl")
        run([sys.executable, "-m", "engine.validate_ir", facts])
        recs = os.path.join(a.out, f"{lang}.oracle.records.jsonl")
        run([sys.executable, "-m", "engine", "--facts", facts, "--language", lang, "--level", "F", "--repo", "conformance",
             "--commit", "0" * 40, "--out", recs])
        v = run([sys.executable, "-I", "validate.py", recs, "--report", os.path.join(a.out, f"{lang}.oracle.validate.json")])
        out = (v.stdout + v.stderr).strip().splitlines()
        print(out[0] if out else "validate: no output")
        js = os.path.join(a.out, f"{lang}.oracle.compare.json")
        c = run([sys.executable, "-I", "compare.py", "conformance", "--lang", lang, "--records", recs, "--json", js,
                 "--md", os.path.join(a.out, f"{lang}.oracle.compare.md"), "--title", f"oracle facts (level F), {lang}"])
        out = (c.stdout + c.stderr).strip().splitlines()
        print(out[-1] if out else "compare: no output")
        res = json.load(open(js))
        p, t = res["idioms_passed"], res["idioms_total"]
        total += t
        passed += p
    if total:
        print(f"oracle: {passed}/{total} idioms pass ({100.0 * passed / total:.1f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
