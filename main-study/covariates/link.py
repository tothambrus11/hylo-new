#!/usr/bin/env python3
"""Expert-involvement flag (design 9.1, simplified per the covariate brief).

Inputs (private): main-contributors.jsonl.* from history.py, refs/*.jsonl from refs.py.
Outputs:
  /home/user/research-work/covariates-work/expert.csv   repository level (flags only)
  /home/user/research-work/covariates-private/matches.csv  person level (private)

Linkage rules, fixed before running:
  A main contributor of a unit of language X is linked to a reference list of X by
  (in order) 1 GitHub handle (noreply e-mail handle == list handle), 2 exact e-mail,
  3 author name that is a single token equal to a list handle ("name=handle"),
  4 normalised full name (lower case, accents stripped, letters only, >= 2 tokens)
    equal to a list name; also compared with one-letter tokens removed.
  Methods 1-2 give confidence "high", 3 "medium", 4 "low".
  Sub-flag = 1 if any main contributor links, 0 otherwise; "unknown" when the unit's
  history is unknown or no usable source exists for that language and sub-flag.
  linkage_confidence: strongest method among positive links; "none" when no link.
"""
import csv, glob, json, os, re, unicodedata

PRIV = "/home/user/research-work/covariates-private"
WORK = "/home/user/research-work/covariates-work"
UNITS = "/home/user/research/main-study/units-final.csv"
FLAGS = ("committee", "proposal", "speaker")
UNAVAILABLE = {("cpp", "committee")}  # no public roster reachable (see covariates.md)
NOREPLY = re.compile(r"^(?:\d+\+)?([A-Za-z0-9-]+)@users\.noreply\.github\.com$", re.I)


def norm(n):
    n = unicodedata.normalize("NFKD", n or "")
    n = "".join(c for c in n if not unicodedata.combining(c)).lower()
    n = n.replace("ß", "ss").replace("ø", "o").replace("ł", "l").replace("đ", "d")
    return " ".join(re.findall(r"[a-z]+", n))


def keys(name):
    n = norm(name)
    toks = n.split()
    out = set()
    if len(toks) >= 2:
        out.add(n)
        t2 = [t for t in toks if len(t) > 1]
        if len(t2) >= 2:
            out.add(" ".join(t2))
    return out


def load_refs(lang, flag):
    p = os.path.join(PRIV, "refs", "%s_%s.jsonl" % (lang, flag))
    if not os.path.exists(p):
        return None
    H, E, N = {}, {}, {}
    for line in open(p):
        r = json.loads(line)
        if r.get("handle"): H.setdefault(r["handle"].lower(), r)
        if r.get("email"): E.setdefault(r["email"].lower(), r)
        for k in keys(r.get("name", "")):
            N.setdefault(k, r)
    return H, E, N


def main():
    units = list(csv.DictReader(open(UNITS)))
    mc = {}
    for p in glob.glob(os.path.join(PRIV, "main-contributors.jsonl.*")):
        for line in open(p):
            d = json.loads(line); mc[d["unit_key"]] = d
    refs = {(l, f): load_refs(l, f) for l in ("rust", "swift", "julia", "cpp") for f in FLAGS}
    rows, matches = [], []
    rank = {"high": 3, "medium": 2, "low": 1}
    for u in units:
        k, lang = u["unit_key"], u["language"]
        row = {"unit_key": k}
        d = mc.get(k)
        best = 0
        for f in FLAGS:
            R = refs.get((lang, f))
            if d is None or R is None or (lang, f) in UNAVAILABLE:
                row["flag_" + f] = "unknown"; continue
            H, E, N = R
            hit = 0
            for i, c in enumerate(d["main"]):
                handles = set(c["handles"])
                found = None
                for h in handles:
                    if h in H: found = ("handle", H[h]); break
                if not found:
                    for e in c["emails"]:
                        if e in E: found = ("email", E[e]); break
                if not found:
                    for n in c["names"]:
                        if " " not in n.strip() and n.strip().lower() in H:
                            found = ("name=handle", H[n.strip().lower()]); break
                if not found:
                    for n in c["names"]:
                        for kk in keys(n):
                            if kk in N: found = ("name", N[kk]); break
                        if found: break
                if found:
                    hit = 1
                    conf = {"handle": "high", "email": "high", "name=handle": "medium", "name": "low"}[found[0]]
                    best = max(best, rank[conf])
                    matches.append({"unit_key": k, "language": lang, "flag": f, "contrib_idx": i,
                                    "contrib_names": "|".join(c["names"]), "contrib_emails": "|".join(c["emails"]),
                                    "contrib_handles": "|".join(c["handles"]), "method": found[0],
                                    "ref_name": found[1].get("name", ""), "ref_handle": found[1].get("handle", ""),
                                    "ref_src": found[1].get("src", "")})
            row["flag_" + f] = hit
        sub = [row["flag_" + f] for f in FLAGS]
        if d is None:
            row["flag_expert_any"] = "unknown"; row["linkage_confidence"] = "unknown"
        else:
            row["flag_expert_any"] = 1 if 1 in sub else ("unknown" if "unknown" in sub and 0 not in sub else 0)
            row["linkage_confidence"] = {3: "high", 2: "medium", 1: "low", 0: "none"}[best]
        rows.append(row)
    with open(os.path.join(WORK, "expert.csv"), "w", newline="") as fo:
        w = csv.DictWriter(fo, ["unit_key", "flag_committee", "flag_proposal", "flag_speaker",
                                "flag_expert_any", "linkage_confidence"])
        w.writeheader(); w.writerows(rows)
    with open(os.path.join(PRIV, "matches.csv"), "w", newline="") as fo:
        if matches:
            w = csv.DictWriter(fo, list(matches[0])); w.writeheader(); w.writerows(matches)
    print(len(matches), "matches")


if __name__ == "__main__":
    main()
