"""Cross-check SITE/NOSITE markers in the four implementations against expected.jsonl.

For every language: each expected record (idiom, record) whose `languages` include the
language must have exactly one `SITE <idiom>.<record>` marker in that language's files,
every marker must correspond to an expected record, and traps (record_type none) must
carry a NOSITE marker or be absent because the language has no natural form.
Run: python3 -I spec/conformance/tools/check_markers.py
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXT = {"cpp": (".cpp", ".h"), "rust": (".rs",), "swift": (".swift",), "julia": (".jl",)}
exp = [json.loads(l) for l in open(os.path.join(ROOT, "expected.jsonl"))]
errors = 0
for lang, exts in EXT.items():
    markers, nosite = {}, set()
    for dp, _, fs in os.walk(os.path.join(ROOT, lang)):
        for f in fs:
            if not f.endswith(exts) or f == "check.jl":
                continue
            path = os.path.join(dp, f)
            for ln, line in enumerate(open(path), 1):
                m = re.search(r"\bSITE ((?:I\d+\.[a-z](?:\s+|$))+)", line)
                if m and "NOSITE" not in line and "HELPER-SITE" not in line:
                    for tok in m.group(1).split():
                        markers.setdefault(tok, []).append(f"{os.path.relpath(path, ROOT)}:{ln}")
                m2 = re.search(r"NOSITE (I\d+)", line)
                if m2:
                    nosite.add(m2.group(1))
    want = set()
    for e in exp:
        if lang not in e["languages"]:
            continue
        if e["record_type"] == "none":
            if e["idiom"] not in nosite:
                print(f"[{lang}] trap {e['idiom']} has no NOSITE marker"); errors += 1
            continue
        want.add(f"{e['idiom']}.{e['record']}")
    for k in sorted(want - set(markers)):
        print(f"[{lang}] missing marker {k}"); errors += 1
    for k in sorted(set(markers) - want):
        print(f"[{lang}] marker without expected record {k} at {markers[k]}"); errors += 1
    for k, v in markers.items():
        if len(v) > 1:
            print(f"[{lang}] duplicate marker {k}: {v}"); errors += 1
    print(f"[{lang}] {len(markers)} site markers, {len(nosite)} NOSITE markers")
print("errors:", errors)
sys.exit(1 if errors else 0)
