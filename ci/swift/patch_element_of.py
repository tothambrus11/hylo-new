"""One-off repair of the stored pilot facts (see pilot/runs/swift/README.md, deviations): the front end
at CI commit b7737df wrote an internal marker as `values[].element_of: "loop-element"`; the fixed front
end omits it.  This removes exactly those string values; nothing else is touched.
    python3 ci/swift/patch_element_of.py"""
import glob, gzip, json
n = 0
for p in glob.glob("/home/user/research-work/pilot-runs/swift/*/*/facts.jsonl.gz"):
    out, changed = [], False
    for line in gzip.open(p, "rt"):
        f = json.loads(line)
        for v in f.get("values", []) or []:
            if isinstance(v.get("element_of"), str):
                del v["element_of"]; changed = True; n += 1
        out.append(json.dumps(f))
    if changed:
        with gzip.open(p, "wt") as fh:
            fh.write("\n".join(out) + "\n")
print("removed", n)
