#!/usr/bin/env python3
"""Build the person-level reference lists for the expert flag (design 9.1).

Inputs are fetched by hand (git clones and web pages, see covariates.md section 6)
into /home/user/research-work/covariates-private/src/. Output (person level,
private only): /home/user/research-work/covariates-private/refs/<lang>_<flag>.jsonl,
one object per person: {"handle", "name", "email", "src"} (any may be empty).
"""
import glob, html, json, os, re, subprocess

PRIV = "/home/user/research-work/covariates-private"
SRC = os.path.join(PRIV, "src")
OUT = os.path.join(PRIV, "refs")


def git(d, *a):
    return subprocess.run(["git", "-C", d] + list(a), capture_output=True, text=True,
                          errors="replace").stdout


def write(name, recs):
    os.makedirs(OUT, exist_ok=True)
    seen, n = set(), 0
    with open(os.path.join(OUT, name + ".jsonl"), "w") as f:
        for r in recs:
            k = (r.get("handle", "").lower(), r.get("name", ""), r.get("email", "").lower())
            if k in seen or not any(k):
                continue
            seen.add(k); n += 1
            f.write(json.dumps(r) + "\n")
    print(name, n)


def toml(p):
    import tomllib
    with open(p, "rb") as f:
        return tomllib.load(f)


# ---------------- Rust ----------------
def rust_committee():
    people = {}
    for p in glob.glob(os.path.join(SRC, "team/people/*.toml")):
        d = toml(p)
        people[d.get("github", "").lower()] = d
    handles = set()
    for p in glob.glob(os.path.join(SRC, "team/teams/*.toml")) + glob.glob(os.path.join(SRC, "team/teams/archive/**/*.toml"), recursive=True):
        d = toml(p)
        if d.get("kind") == "marker-team":
            continue
        pe = d.get("people") or {}
        for key in ("leads", "members", "alumni"):
            for m in pe.get(key) or []:
                h = m.get("github") if isinstance(m, dict) else m
                if h:
                    handles.add(h.lower())
    recs = []
    for h in sorted(handles):
        d = people.get(h, {})
        recs.append({"handle": h, "name": d.get("name", ""),
                     "email": d.get("email", "") if isinstance(d.get("email"), str) else "",
                     "src": "rust-lang/team"})
    write("rust_committee", recs)


def rust_proposal():
    people = {}
    for p in glob.glob(os.path.join(SRC, "team/people/*.toml")):
        d = toml(p)
        people[d.get("github", "").lower()] = d
    pr_handle = {}
    for s in git(os.path.join(SRC, "rfcs.git"), "log", "--merges", "--format=%s").splitlines():
        m = re.match(r"Merge pull request #(\d+) from ([A-Za-z0-9-]+)/", s)
        if m:
            pr_handle.setdefault(int(m.group(1)), m.group(2).lower())
    recs = []
    for p in glob.glob(os.path.join(SRC, "rfcs-head/text/*.md")):
        head = open(p, errors="replace").read(3000)
        for num in re.findall(r"RFC PR:\s*\[?(?:rust-lang/rfcs)?#(\d+)", head):
            h = pr_handle.get(int(num))
            if h and h != "rust-lang":
                pd = people.get(h, {})
                recs.append({"handle": h, "name": pd.get("name", ""),
                             "email": pd.get("email", "") if isinstance(pd.get("email"), str) else "",
                             "src": "rust-lang/rfcs merged RFC"})
    write("rust_proposal", recs)


def names_from_text(t):
    """Liberal extraction: every segment of 2-4 capitalised words."""
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "|", t))
    out = set()
    for seg in re.split(r"\s*\|\s*", t):
        seg = seg.strip()
        if 2 <= len(seg.split()) <= 4 and len(seg) < 50 and \
                all(re.match(r"^[A-ZÀ-Þ][\w'’.-]*$", w) for w in seg.split()):
            out.add(seg)
    return out


def rust_speaker():
    recs = []
    for f in ["2024.rustconf.com_speakers", "rustconf.com_speakers", "rustconf.com_", "2024.rustconf.com_"]:
        p = os.path.join(SRC, "web", f)
        if os.path.exists(p):
            for n in names_from_text(open(p, errors="replace").read()):
                recs.append({"name": n, "src": "RustConf " + ("2024" if f.startswith("2024") else "2025/26")})
    for p in glob.glob(os.path.join(SRC, "web", "eurorust.eu_20*")):
        t = open(p, errors="replace").read()
        for slug in set(re.findall(r"/20\d\d/speakers/([a-z0-9-]+)", t)):
            if "-" in slug:
                recs.append({"name": slug.replace("-", " ").title(), "src": "EuroRust speaker page link"})
        # names repeated twice in a row = speaker cards
        segs = [s.strip() for s in re.split(r"\s*\|\s*", html.unescape(re.sub(r"<[^>]+>", "|", t)))]
        for a, b in zip(segs, segs[1:]):
            if a == b and 2 <= len(a.split()) <= 4 and a[:1].isupper():
                recs.append({"name": a, "src": "EuroRust"})
    write("rust_speaker", recs)


# ---------------- Swift ----------------
def swift_proposal():
    recs = []
    for p in glob.glob(os.path.join(SRC, "swift-evolution/proposals/*.md")):
        head = open(p, errors="replace").read(4000)
        st = re.search(r"^\*\s*Status:\s*(.*)$", head, re.M)
        if not st or not re.search(r"Implemented|Accepted", st.group(1)):
            continue
        au = re.search(r"^\*\s*Authors?:\s*(.*)$", head, re.M)
        if not au:
            continue
        for name, h in re.findall(r"\[([^\]]+)\]\(https?://github\.com/([A-Za-z0-9-]+)/?\)", au.group(1)):
            recs.append({"handle": h.lower(), "name": name.strip(), "email": "", "src": "swift-evolution accepted/implemented"})
    write("swift_proposal", recs)


def swift_committee():
    repo = os.path.join(SRC, "swift-org-website.git")
    files = [f for f in git(repo, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
             if re.match(r"_data/(core_team|core_team_emeriti|[^/]+-(workgroup|steering-group)/(members|emeriti))\.yml$", f)]
    recs = []
    for f in files:
        t = git(repo, "show", "HEAD:" + f)
        for block in re.split(r"\n\s*-\s+", "\n" + t):
            n = re.search(r"name:\s*(.+)", block)
            h = re.search(r"github:\s*([A-Za-z0-9-]+)", block)
            if n or h:
                recs.append({"handle": h.group(1).lower() if h else "",
                             "name": n.group(1).strip().strip("'\"") if n else "", "email": "",
                             "src": "swift.org " + f.split("/")[1].replace(".yml", "")})
    write("swift_committee", recs)


def swift_speaker():
    recs = []
    for p in glob.glob(os.path.join(SRC, "web", "www.serversideswift.info_*")):
        for n in names_from_text(open(p, errors="replace").read()):
            recs.append({"name": n, "src": "ServerSide.swift"})
    write("swift_speaker", recs)


# ---------------- Julia ----------------
def julia_committee():
    # Committers: authors of GitHub pull-request merge commits in JuliaLang/julia since 2015.
    recs = []
    out = git(os.path.join(SRC, "julia.git"), "log", "--merges", "--since=2015-01-01",
              "--format=%an%x09%ae%x09%s")
    for line in out.splitlines():
        an, ae, s = (line.split("\t") + ["", ""])[:3]
        if s.startswith("Merge pull request #") and "noreply@github.com" != ae.lower():
            recs.append({"handle": "", "name": an, "email": ae.lower(), "src": "JuliaLang/julia PR merger"})
    write("julia_committee", recs)


def julia_proposal():
    recs = []
    repo = os.path.join(SRC, "Juleps.git")
    for f in git(repo, "ls-tree", "-r", "--name-only", "HEAD").splitlines():
        if not f.endswith(".md"):
            continue
        t = git(repo, "show", "HEAD:" + f)[:3000]
        m = re.search(r"\*\*Authors?:\*\*\s*(.*)", t)
        if m:
            for part in re.split(r",|\band\b", m.group(1)):
                nm = re.sub(r"<.*?>+|\(.*?\)|[<>]", "", part).strip()
                em = re.search(r"<<?([^<>\s]+@[^<>\s]+)>", part)
                if nm:
                    recs.append({"handle": "", "name": nm, "email": em.group(1).lower() if em else "", "src": "Juleps"})
    write("julia_proposal", recs)


def julia_speaker():
    recs = []
    for p in glob.glob(os.path.join(SRC, "web", "jc_*.json")):
        d = json.load(open(p))
        yr = re.search(r"(20\d\d)", p).group(1)
        for day in d["schedule"]["conference"]["days"]:
            for room in day["rooms"].values():
                for ev in room:
                    for per in ev.get("persons") or []:
                        nm = per.get("public_name") or per.get("name")
                        if nm:
                            recs.append({"name": nm, "src": "JuliaCon %s" % yr})
    write("julia_speaker", recs)


# ---------------- C++ ----------------
def cpp_proposal():
    d = json.load(open(os.path.join(SRC, "wg21.json")))
    recs = []
    for k, v in d.items():
        if v.get("type") != "paper" or not re.match(r"^(N|P)\d", k):
            continue
        for a in re.split(r",|;|\band\b|&", v.get("author") or ""):
            a = re.sub(r"\(.*?\)|<.*?>", "", a).strip()
            if a and a.lower() not in ("unknown",):
                recs.append({"name": a, "src": "WG21 paper"})
    write("cpp_proposal", recs)


def cpp_speaker():
    recs = []
    for repo in sorted(glob.glob(os.path.join(SRC, "CppCon20*.git"))):
        yr = re.search(r"(20\d\d)", repo).group(1)
        for f in git(repo, "ls-tree", "-r", "--name-only", "HEAD").splitlines():
            base = f.rsplit("/", 1)[-1]
            for m in re.finditer(r" - ([A-Z][\w'.-]+(?: [A-Z][\w'.-]+){1,3}) - CppCon", base):
                recs.append({"name": m.group(1), "src": "CppCon %s materials" % yr})
            m = re.match(r"([A-Z][\w'.-]+(?: [A-Z][\w'.-]+){1,2}) - ", base)
            if m:
                recs.append({"name": m.group(1), "src": "CppCon %s materials" % yr})
    write("cpp_speaker", recs)


if __name__ == "__main__":
    for fn in (rust_committee, rust_proposal, rust_speaker, swift_proposal, swift_committee,
               swift_speaker, julia_committee, julia_proposal, julia_speaker, cpp_proposal, cpp_speaker):
        fn()
