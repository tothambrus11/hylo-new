"""Run the engine on a regression facts file and print the records on one line (diagnosis helper).
python3 tests/show_case.py FILE LANG LINE [LEVEL]"""
import json, os, sys, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
f, lang, line = sys.argv[1], sys.argv[2], int(sys.argv[3])
level = sys.argv[4] if len(sys.argv) > 4 else "P2"
out = tempfile.mktemp(suffix=".jsonl")
subprocess.run([sys.executable, "-m", "engine", "--facts", f, "--language", lang, "--level", level, "--repo", "r", "--commit", "0",
                "--out", out], cwd=os.path.dirname(HERE), capture_output=True)
for l in open(out):
    r = json.loads(l)
    if r["record_type"] == "site" and r["anchor"]["line"] == line:
        print(r["anchor"].get("token"), r["anchor"]["col"], r["kind"], r.get("access_class"), [(s["op"], s["form"], s.get("args")) for s in r["stages"]],
              r.get("site_status"), r.get("status_basis"), r["early_exit"],
              [(s.get("expr"), s["role"], s["structure"]["class"], {k: v for k, v in s["required"].items() if v not in ("single", "forward", "sequential", "none", [], "value")}) for s in r["sources"]],
              r["consumption"], r.get("retraversal_group"))
