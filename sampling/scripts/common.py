"""Shared helpers for D3 frame building and sampling (see ../design.md).

Pure standard library. Run every script with `python3 -I` (isolated mode), because
the inputs are untrusted downloads.
"""
import hashlib
import re
from urllib.parse import urlsplit

CODE_HOSTS = ("github.com", "gitlab.com", "codeberg.org", "bitbucket.org",
              "sr.ht", "git.sr.ht", "gitee.com", "framagit.org", "salsa.debian.org",
              "gitlab.freedesktop.org", "gitlab.gnome.org", "git.sr.ht")

# Hosts where the repository is exactly two path components (owner/name).
TWO_LEVEL_HOSTS = ("github.com", "codeberg.org", "bitbucket.org", "gitee.com",
                   "git.sr.ht")


def canonical_url(raw):
    """Canonicalise a repository URL to the frame key (design.md section 2.1).

    Returns (canonical_url or None, note). None means the string is not a usable
    repository URL.
    """
    if raw is None:
        return None, "missing"
    s = raw.strip()
    if not s:
        return None, "missing"
    s = s.split()[0]
    m = re.match(r"^git@([^:]+):(.+)$", s)
    if m:
        s = "https://%s/%s" % (m.group(1), m.group(2))
    s = re.sub(r"^git\+", "", s)
    s = re.sub(r"^(git|ssh|http)://", "https://", s)
    if "://" not in s:
        if re.match(r"^(www\.)?[a-z0-9.-]+\.[a-z]{2,}/", s, re.I):
            s = "https://" + s
        else:
            return None, "not-a-url"
    try:
        parts = urlsplit(s)
    except ValueError:
        return None, "unparseable"
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if not host:
        return None, "no-host"
    path = parts.path
    path = re.sub(r"\.git/?$", "", path)
    segs = [p for p in path.split("/") if p]
    note = "ok"
    if host in TWO_LEVEL_HOSTS:
        if len(segs) < 2:
            return None, "no-repo-path"
        if len(segs) > 2:
            note = "subpath-stripped"
        segs = segs[:2]
        segs[1] = re.sub(r"\.git$", "", segs[1])
    elif host in ("gitlab.com",) or host.startswith("gitlab."):
        # GitLab allows nested groups; repository path ends before "/-/".
        if "-" in segs:
            note = "subpath-stripped"
            segs = segs[:segs.index("-")]
        if len(segs) >= 3 and segs[-2] in ("tree", "blob"):
            segs = segs[:-2]
        if len(segs) < 2:
            return None, "no-repo-path"
    elif "-" in segs and segs.index("-") >= 2:
        # GitLab-style instance on any host (framagit.org, salsa, invent.kde.org, ...)
        note = "subpath-stripped"
        segs = segs[:segs.index("-")]
    else:
        if host.endswith(".github.io"):
            return None, "pages-site"
        if not segs:
            return None, "no-repo-path"
        note = "unknown-host"
    canon = "https://%s/%s" % (host, "/".join(s_.lower() for s_ in segs))
    return canon, note


def is_code_host(canon):
    if not canon:
        return False
    host = urlsplit(canon).hostname or ""
    return host in CODE_HOSTS or host.startswith("gitlab.")


def prn(seed, language, key, salt=""):
    """Permanent random number in [0,1) (design.md section 6.2)."""
    msg = "%s|%s%s|%s" % (seed, salt + "|" if salt else "", language, key)
    h = hashlib.sha256(msg.encode("utf-8")).hexdigest()
    return int(h, 16) / float(2 ** 256)


# E6: tutorials, coursework, exercise solutions (design.md section 5).
# Version E6-v2 (2026-12-06): union of the v1 list and the C++ additions, with word
# boundaries so that e.g. "discourse" or "enterprise solutions" do not match.
E6_VERSION = "E6-v2-names"
E6_PATTERN = re.compile(
    r"(advent[-_ ]?of[-_ ]?code|\baoc[-_ ]?20\d\d|\baoc\b|exercism|leetcode|"
    r"codewars|codeforces|competitive[-_ ]programming|project[-_ ]euler|"
    r"\bhomework\b|\bassignments?\b|coursework|\bcourses?\b|\btutorials?\b|"
    r"\blearning[-_ ]|[-_ ]examples?$|\bkatas?\b|\bkoans\b|\bpractice\b|"
    r"hello[-_ ]?world|\bexercises?\b|\bcs\d{2,3}[a-z]?\b|\blab\d+\b|\bdotfiles\b|"
    r"(leetcode|exercise|homework|aoc|advent|kata|problem|euler|codewars|"
    r"hackerrank|interview)[-_ ]?solutions?|\bsolutions?[-_ ]to\b)", re.I)


def e6_names(unit_key, names=()):
    """E6 on names only (decision D-008, design v4): the repository name (last path
    segment of the canonical URL, not the owner) and the registry package names."""
    repo = unit_key.rstrip("/").split("/")[-1] if unit_key else ""
    if repo.startswith("crate:") or repo.startswith("pkg:"):
        repo = repo.split(":", 1)[1]
    return e6_match(repo, *names)


def e6_match(*texts):
    for t in texts:
        if t and E6_PATTERN.search(t):
            return True
    return False


def tier_of(rank_fraction, value):
    """Popularity tier from the fraction of units ranked strictly above (0 = top)."""
    if value is None or value <= 0:
        return "T4"
    if rank_fraction < 0.01:
        return "T1"
    if rank_fraction < 0.10:
        return "T2"
    if rank_fraction < 0.50:
        return "T3"
    return "T4"


def assign_tiers(units, key, key2=None):
    """Add 'tier' and 'pop_rank' to each unit (design.md section 4.6).

    Units are ranked by (key, key2) descending, lexicographically: key is the
    primary usage measure, key2 a tie-breaker (stars or total downloads), so that
    the percentile tiers are well defined even when most units have key == 0.
    Remaining exact ties share the best rank of their group.
    """
    def k(u):
        return (float(u[key] or 0), float(u[key2] or 0) if key2 else 0.0)
    order = sorted(units, key=k, reverse=True)
    n = len(order)
    first_index = {}
    for i, u in enumerate(order):
        first_index.setdefault(k(u), i)
    for u in units:
        r = first_index[k(u)]
        u["pop_rank"] = r + 1
        u["tier"] = tier_of(r / n, 1 if any(k(u)) else 0)
    return units


def size_class(loc):
    if loc is None:
        return ""
    if loc < 2000:
        return "S"
    if loc < 20000:
        return "M"
    if loc < 200000:
        return "L"
    return "XL"
