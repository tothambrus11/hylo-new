#!/usr/bin/env python3
"""Covariate group 3: organisation type of the repository owner (design 4.5).

Input: repos.ecosyste.ms owner records (private dir, fetch_owners.py) and, for owners
the rules leave open, a hand-judgement file data/orgtype_judgement.csv keyed by
an owner hash (no handles are committed). Output: covariates-work/orgtype.csv
(unit_key, org_type, org_type_basis).

Rules, first match wins (fixed before classification):
 R0 no owner record (404, non-GitHub host without record, registry-only unit) -> unknown / no-owner-record
 R1 record kind == user -> individual / owner-account-user
 R2 organisation in the KNOWN lists below -> that type / known-list
 R3 website or e-mail domain .edu, .edu.xx, .ac.xx, .gov, .gov.xx, uni-*.de -> academic / org-domain
 R4 legal-form token in name/description (Inc, Ltd, LLC, GmbH, Corp, S.A., B.V., AG, Pty, Limited, SAS, SRL, AB, Oy, KK) -> company / org-description
 R5 foundation/community words (foundation, community, non-profit, open source/open-source
    organisation, volunteers, collective, contributors, maintained by, working group,
    login or name "Julia" + capitalised word, e.g. JuliaArrays, "Julia Math") -> foundation-or-community-org / org-description
 R6 academic words (university, universit, institute, institut, college, laborator, lab
    of/at, research group, school of, department, national lab) -> academic / org-description
 R7 company words (company, startup, products, customers, solutions, consultancy, agency,
    studio, technologies, enterprise, platform for, we build, SaaS) -> company / org-description
 R8 hand judgement from the record and the README (data/orgtype_judgement.csv) -> basis reviewer-judgement
 R9 otherwise -> unknown / org-no-signal
"""
import csv, glob, hashlib, json, os, re

PRIV = "/home/user/research-work/covariates-private/owners"
UNITS = "/home/user/research/main-study/units-final.csv"
JUDGE = "/home/user/research/main-study/covariates/data/orgtype_judgement.csv"
OUT = "/home/user/research-work/covariates-work/orgtype.csv"

KNOWN = {
    "company": {"apple", "google", "microsoft", "facebook", "facebookresearch", "amzn", "aws", "awslabs",
                "ibm", "intel", "oneapi-src", "shopify", "nvidia", "netflix", "uber",
                "dropbox", "twitter", "alibaba", "tencent", "baidu", "huawei", "samsung", "sony", "adobe",
                "wdas", "avast", "picovoice", "pointfreeco", "getdreams", "invenia", "juliacomputing",
                "juliahub", "pumasai", "relationalai", "parity", "paritytech", "cloudflare", "mozilla", "datadog", "elastic", "mongodb", "redis", "jetbrains", "github", "airbnb",
                "linkedin", "spotify", "square", "block", "stripe", "yandex", "vk", "ncsoft", "unity-technologies",
                "epicgames", "valvesoftware", "bytedance", "meta",},
    "foundation-or-community-org": {"rust-lang", "rust-lang-nursery", "rust-lang-deprecated", "swiftlang",
                "swift-server", "julialang", "boostorg", "kde", "lxqt", "gnome", "apache", "eclipse",
                "freedesktop", "ros", "ros2", "ros-perception", "ros-planning", "llvm", "numfocus", "sciml",
                "rustcrypto", "rust-embedded", "tokio-rs", "serde-rs", "servo", "rust-windowing", "gfx-rs",
                "bevyengine", "vapor", "swift-server-community", "rxswiftcommunity", "combinecommunity",
                "swiftpackageindex", "fmtlib", "fastfloat", "uxlfoundation", "oneapi-community", "fcitx",
                "etlegacy", "mobile-shell", "socketio", "homalg-project", "jump-dev", "gap-system",
                "oscar-system", "flux-ml", "fluxml", "mlj", "chocolate-doom", "ros-industrial", "opencv", "pytorch", "zeromq",},
    "academic": {"ncbi", "usepa", "mitmath", "alan-turing-institute", "cern", "nasa", "lanl", "llnl",
                 "sandialabs", "ornl", "anl", "nrel-sienna", "nrel", "tingchenlab", "unmannedlab",
                 "ros-interactive-manipulation", "ethz", "epfl", "mit", "stanford", "berkeley", "ucb",
                 "cmu", "jhu", "nist", "noaa", "ecmwf", "hirlam", "dlr", "inria", "cnrs", "riken"},
}
LEGAL = re.compile(r"\b(inc|ltd|llc|gmbh|corp|corporation|s\.?a\.?s?|b\.?v\.?|ag|pty|limited|srl|s\.r\.l|oy|k\.?k\.?|co\.,?\s*ltd)\b\.?", re.I)
FOUND = re.compile(r"foundation|communit|non-?profit|open[- ]source (organi[sz]ation|project|org)|volunteer|"
                   r"collective|contributors|maintained by|working group|special interest group|\bsig\b|"
                   r"ecosystem for|org(anization)? for .* packages|packages for|users group", re.I)
ACAD = re.compile(r"universit|institut|college|laborator|\blab (of|at)\b|research group|school of|"
                  r"department of|national lab|\bacademy\b|\bfaculty\b|\bgroup at\b|hochschule|"
                  r"polytechn|\bcentre for\b|\bcenter for\b|research cent", re.I)
COMP = re.compile(r"\bcompany\b|startup|\bproducts?\b|customers|solutions|consultancy|consulting|agency|"
                  r"\bstudios?\b|technologies|enterprise|platform for|we build|\bsaas\b|software house|\bteam at\b", re.I)
ACAD_DOM = re.compile(r"(\.edu(\.[a-z]{2})?|\.ac\.[a-z]{2}|\.gov(\.[a-z]{2})?|//uni-[a-z-]+\.de)(/|$|:)", re.I)


def owner_key(host, owner):
    return hashlib.sha256(("%s/%s" % (host, owner.lower())).encode()).hexdigest()[:16]


def classify(rec):
    if rec is None or rec.get("status") != 200:
        return "unknown", "no-owner-record"
    r = rec["record"]
    if r.get("kind") == "user":
        return "individual", "owner-account-user"
    login = (r.get("login") or "").lower()
    for t, s in KNOWN.items():
        if login in s:
            return t, "known-list"
    web = (r.get("website") or "") + " " + (r.get("email") or "").replace("@", "//")
    if ACAD_DOM.search(web.lower()):
        return "academic", "org-domain"
    text = " ".join(str(r.get(k) or "") for k in ("name", "description", "location"))
    if LEGAL.search(r.get("name") or "") or LEGAL.search(r.get("description") or ""):
        return "company", "org-description"
    if FOUND.search(text) or re.match(r"^Julia\s?[A-Z]", r.get("login") or "") or re.match(r"^Julia\s?[A-Z]", r.get("name") or ""):
        return "foundation-or-community-org", "org-description"
    if ACAD.search(text):
        return "academic", "org-description"
    if COMP.search(text):
        return "company", "org-description"
    return None, None


def main():
    judge = {}
    if os.path.exists(JUDGE):
        for r in csv.DictReader(open(JUDGE)):
            judge[r["owner_hash"]] = (r["org_type"], r["basis"])
    rows, open_orgs = [], []
    for u in csv.DictReader(open(UNITS)):
        k = u["unit_key"]
        if not k.startswith("http"):
            rows.append({"unit_key": k, "org_type": "unknown", "org_type_basis": "no-owner-record"}); continue
        p = k.split("/"); host, own = p[2], p[3].lower()
        fn = os.path.join(PRIV, "%s__%s.json" % (host, own))
        rec = json.load(open(fn)) if os.path.exists(fn) else None
        t, b = classify(rec)
        if t is None:
            oh = owner_key(host, own)
            if oh in judge:
                t, b = judge[oh]
            else:
                t, b = "unknown", "org-no-signal"
                open_orgs.append((oh, own, rec["record"]))
        rows.append({"unit_key": k, "org_type": t, "org_type_basis": b})
    with open(OUT, "w", newline="") as fo:
        w = csv.DictWriter(fo, ["unit_key", "org_type", "org_type_basis"]); w.writeheader(); w.writerows(rows)
    # private worksheet for hand judgement
    with open("/home/user/research-work/covariates-private/orgs_open.jsonl", "w") as fo:
        seen = set()
        for oh, own, r in open_orgs:
            if oh in seen: continue
            seen.add(oh)
            fo.write(json.dumps({"owner_hash": oh, "login": own, "name": r.get("name"), "description": r.get("description"),
                                 "website": r.get("website"), "location": r.get("location")}) + "\n")
    print(len(set(o[0] for o in open_orgs)), "organisations left for judgement")


if __name__ == "__main__":
    main()
