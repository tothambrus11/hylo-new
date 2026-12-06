"""Post-walk inclusion probabilities and weights for the main study.

Usage (from the repository root):
  python3 -I sampling/scripts/finalise_units.py [--languages rust,swift,julia[,cpp]]
        [--units main-study/units.csv] [--runs main-study/runs]
        [--sample main-study/sample] [--out main-study/units-final.csv]
        [--report main-study/units-final.md]

Inputs: main-study/units.csv (walk order, N_h, planned n_h, flags), the walk outcomes
main-study/runs/<language>/units-status.csv (column names differ by language; see
COLUMN VARIANTS), main-study/sample/full-arm-slots.csv and the component files for D_i.
Re-run with --languages including cpp once the C++ walk is final.

Rules (main-study/sampling-plan.md section 9, sampling/design.md sections 5, 6.4, 7.1):
  outcome classes per processed unit
    OK                      eligible, checked out (respondent); if a status table has a
                            'selected' column, OK units with selected == 0 are surplus
                            and are not respondents
    INEL-Ek                 ineligible by rule
    NR-clone (unreachable)  deleted/private/not a repository after two attempts: coded
                            ineligible under E10 (dead links are outside the population,
                            design E10), although the second attempt came minutes rather
                            than 24 h later (walk deviation); a sensitivity variant treats
                            them as eligible non-respondents
    size-capped             NP-size / NR-size, or NR-clone with a "300 MB" note: the
                            repository exists and passes every eligibility rule, so it is
                            an eligible non-respondent (weighting-class adjustment within
                            the stratum)
  per stratum h (not take-all)
    P_h processed, I_h ineligible (INEL + unreachable), S_h size-capped, r_h respondents
    phat_h = (P_h - I_h) / P_h                 estimated eligible share
    Nhat_h = N_h * phat_h                      (= P_h - I_h exactly if P_h = N_h)
    SE(Nhat_h) = N_h * sqrt(phat_h (1 - phat_h) / (P_h - 1) * (1 - P_h / N_h))
    pi_i = r_h / Nhat_h,  w_i = 1 / pi_i       (S_h is absorbed by the respondents)
  take-all: pi_i = w_i = 1 for every eligible unit; ineligible ones are dropped, not replaced
  full-level arm: the OK units of a stratum are numbered 1, 2, ... in rank order; the unit
    with number s is in the arm if slot s is selected in full-arm-slots.csv; if r_h < n_h
    the arm is the selected slots among 1..r_h, topped up or trimmed to ceil(r_h/2) in slot
    PRN order; take-all: the pre-drawn full_arm_provisional flag.
    pi_full_i = pi_i * (arm units in stratum) / r_h
"""
import argparse
import csv
import math
import os
from collections import defaultdict, Counter

VARIANTS = {
    "rank": ["stratum_rank", "rank"],
    "lines": ["lines_after_e7", "kept_lines"],
    "pin": ["pin"],
    "slug": ["slug"],
    "note": ["note", "outcome_note", "pin_note", "error"],
    "mb": ["source_mb", "source_mib"],
}


def get(r, key, default=""):
    for c in VARIANTS[key]:
        if c in r and r[c] not in (None,):
            return r[c]
    return default


def classify(r):
    o = r["outcome"]
    note = get(r, "note").lower()
    if o == "OK":
        if "selected" in r and str(r["selected"]).strip() == "0":
            return "surplus"
        return "ok"
    if o.startswith("INEL"):
        return "inel"
    if o in ("NP-size", "NR-size") or (o == "NR-clone" and ("300 mb" in note or "size" in note)):
        return "size"
    if o.startswith("NR"):
        return "unreach"
    if o == "PILOT":
        return "pilot"
    return "other"


def kish(ws):
    n = len(ws)
    return n * sum(w * w for w in ws) / (sum(ws) ** 2) if n else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--languages", default="rust,swift,julia")
    ap.add_argument("--units", default="main-study/units.csv")
    ap.add_argument("--runs", default="main-study/runs")
    ap.add_argument("--sample", default="main-study/sample")
    ap.add_argument("--out", default="main-study/units-final.csv")
    ap.add_argument("--report", default="main-study/units-final.md")
    a = ap.parse_args()
    langs = a.languages.split(",")

    units = defaultdict(dict)   # (lang, stratum) -> unit_key -> row
    meta = {}
    for r in csv.DictReader(open(a.units, newline="")):
        units[(r["language"], r["stratum"])][r["unit_key"]] = r
        meta.setdefault((r["language"], r["stratum"]), r)
    slots = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(a.sample, "full-arm-slots.csv"), newline="")):
        slots[(r["language"], r["stratum"])][int(r["slot"])] = (int(r["full_arm"]), float(r["prn"]))
    dmap = {}
    for f in os.listdir(a.sample):
        if not f.endswith(".csv") or f.startswith("full-arm"):
            continue
        for r in csv.DictReader(open(os.path.join(a.sample, f), newline="")):
            d = r.get("D_i") or r.get("x_D_i") or ""
            if r["frame_domain"] in ("R",) or r["stratum"].startswith("TA"):
                dmap[(r["language"], r["unit_key"])] = int(float(d)) if d not in ("", None) else 0

    out, report = [], []
    problems = []
    for lang in langs:
        status = list(csv.DictReader(open(os.path.join(a.runs, lang, "units-status.csv"), newline="")))
        by = defaultdict(list)
        for r in status:
            by[r["stratum"]].append(r)
        for (l, stratum), m in sorted(meta.items()):
            if l != lang:
                continue
            rs = sorted(by.get(stratum, []), key=lambda r: int(get(r, "rank")))
            ta = m["takeall"] == "1"
            N = int(m["N_h"])
            n_plan = int(m["n_h_planned"])
            cls = Counter(classify(r) for r in rs)
            codes = Counter(r["outcome"] for r in rs)
            P = len(rs) - cls["surplus"] - cls["pilot"]
            I = cls["inel"] + cls["unreach"]
            S = cls["size"]
            oks = [r for r in rs if classify(r) == "ok"]
            rh = len(oks)
            missing = [r["unit_key"] for r in rs if r["unit_key"] not in units[(lang, stratum)]]
            if missing:
                problems.append("%s %s: %d status keys not in units.csv" % (lang, stratum, len(missing)))
            if ta:
                Nhat, se, pi = float(P - I), 0.0, 1.0
                phat = (P - I) / P if P else float("nan")
                Nhat_alt = Nhat + cls["unreach"]
            else:
                phat = (P - I) / P if P else float("nan")
                if P >= N:
                    Nhat, se = float(P - I), 0.0
                else:
                    Nhat = N * phat
                    se = N * math.sqrt(phat * (1 - phat) / (P - 1) * (1 - P / N)) if P > 1 else float("nan")
                pi = rh / Nhat if Nhat > 0 else float("nan")
                Nhat_alt = N * (P - cls["inel"]) / P if P < N else float(P - cls["inel"])
            # full arm
            arm_numbers = set()
            if ta:
                arm_keys = {k for k, u in units[(lang, stratum)].items() if u["full_arm_provisional"] == "1"}
            else:
                sl = slots.get((lang, stratum), {})
                chosen = [s for s in range(1, rh + 1) if sl.get(s, (0, 1))[0] == 1]
                need = math.ceil(rh / 2)
                if rh < n_plan:
                    order = sorted(range(1, rh + 1), key=lambda s: sl.get(s, (0, 1.0))[1])
                    chosen = order[:need]
                arm_numbers = set(chosen)
                arm_keys = set()
            arm_count = 0
            for i, r in enumerate(oks, 1):
                u = units[(lang, stratum)].get(r["unit_key"], {})
                arm = int(r["unit_key"] in arm_keys) if ta else int(i in arm_numbers)
                arm_count += arm
                r["_arm"], r["_num"], r["_u"] = arm, i, u
            for r in oks:
                u = r["_u"]
                w = 1 / pi
                lines = get(r, "lines")
                out.append({
                    "language": lang, "unit_key": r["unit_key"], "slug": get(r, "slug"),
                    "commit": get(r, "pin"), "stratum": stratum,
                    "frame_domain": u.get("frame_domain", m["frame_domain"]),
                    "tier": u.get("tier", m["tier"]), "takeall": int(ta),
                    "supplementary": int(m["supplementary"]), "check_stratum": int(m["check_stratum"]),
                    "pilot_overlap": u.get("pilot_overlap", "0"), "ok_number": r["_num"],
                    "full_arm": r["_arm"], "N_h": N, "Nhat_h_elig": "%.3f" % Nhat,
                    "se_Nhat_h": "%.3f" % se if not math.isnan(se) else "", "n_h_planned": n_plan,
                    "n_h_realised": rh, "pi_i": "%.8g" % pi, "w_i": "%.8g" % w,
                    "pi_full_i": "%.8g" % (pi * arm_count / rh) if r["_arm"] else "",
                    "L_i": lines, "D_i": dmap.get((lang, r["unit_key"]), 0),
                    "stratum_rank": get(r, "rank"),
                    "facts_partial": int(r.get("P1_outcome", "") == "timeout" or r.get("P2_outcome", "") == "timeout"),
                    "files_analysed_P1": r.get("P1_files_analysed", ""),
                    "files_seen_P1": r.get("P1_files_seen", ""),
                })
            ws = [1 / pi] * rh if rh else []
            report.append(dict(lang=lang, stratum=stratum, ta=ta, sup=m["supplementary"] == "1",
                               chk=m["check_stratum"] == "1", N=N, n_plan=n_plan, listed=int(m["listed_length"]),
                               P=P, codes=dict(codes), I=I, S=S, unreach=cls["unreach"], r=rh, phat=phat,
                               Nhat=Nhat, se=se, Nhat_alt=Nhat_alt, w=(1 / pi if rh else float("nan")),
                               arm=arm_count, ws=ws,
                               size_mb=[float(get(x, "mb") or 0) for x in rs if classify(x) == "size"],
                               ok_mb=sum(float(get(x, "mb") or 0) for x in oks)))
    fields = ["language", "unit_key", "slug", "commit", "stratum", "frame_domain", "tier",
              "takeall", "supplementary", "check_stratum", "pilot_overlap", "ok_number", "full_arm",
              "N_h", "Nhat_h_elig", "se_Nhat_h", "n_h_planned", "n_h_realised", "pi_i", "w_i",
              "pi_full_i", "L_i", "D_i", "stratum_rank", "facts_partial",
              "files_analysed_P1", "files_seen_P1"]
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out)
    write_report(a, report, out, problems, langs)
    print("rows", len(out), "problems", problems)


RULES = """## Rules

- **Outcome classes.** `OK` = eligible respondent. `INEL-E3/E4/E12` = ineligible. `NR-clone`
  for a repository that failed twice with an authentication prompt or as a non-repository
  (deleted, private, not git) = **ineligible under E10** (a dead link is outside the
  population, design section 5 E10). The walks retried once at the end of the walk rather
  than after 24 hours (walk deviation): a repository that was only briefly unavailable would
  be misclassified as ineligible; with deleted/private repositories this is unlikely, and the
  sensitivity column "Nhat if unreachable were eligible" shows the alternative (unreachable
  units as eligible non-respondents). **Size-capped** units (source above 300 MB: Rust
  `NR-clone` with a size note, Swift `NP-size`, Julia `NR-size`) exist and pass every
  eligibility rule, so they are **eligible non-respondents**, absorbed by the weighting-class
  adjustment within their stratum (design 6.4). This assumes they resemble the stratum's
  respondents, which is doubtful for size-related outcomes (see flags).
- **Estimated eligible size** (plan section 9, design 6.4): `Nhat_h = N_h (P_h - I_h)/P_h`,
  `P_h` = units walked, `I_h` = ineligible (INEL and unreachable); exact `P_h - I_h` when the
  whole stratum was walked. `SE(Nhat_h) = N_h sqrt(phat(1-phat)/(P_h-1) (1-P_h/N_h))`.
- **Inclusion probability** `pi_i = r_h / Nhat_h` (`r_h` = realised eligible respondents),
  `w_i = 1/pi_i`; take-all `pi_i = 1`; within a stratum all respondents share one weight, and
  the weights sum to `Nhat_h`.
- **Full-level arm**: OK units numbered in rank order; number `s` in the arm if slot `s` is
  selected (`sample/full-arm-slots.csv`); if `r_h < n_h`, the `ceil(r_h/2)` slots with the
  smallest slot PRN among `1..r_h` (equivalently: the selected slots among `1..r_h`, trimmed
  or topped up in PRN order); take-all: the pre-drawn flag. `pi_full_i = pi_i x arm_h / r_h`.
- **L_i** = lines of the unit's language after E7 (vendored/generated removed), physical
  lines, from the status tables (`lines_after_e7`; C++ `kept_lines`). **D_i** = owner-filtered
  dependents from the main registry frames via the component files (Swift: not
  owner-filtered, bias B38); 0 outside registries and take-all.
- **Kish design effect** `n sum w^2 / (sum w)^2` over the primary population (take-all plus
  primary strata; supplementary H2 and check strata excluded), with and without the take-all
  units; the plan's allocation design effect (1.18 to 1.36) was computed without take-all.
"""


REASONS = {
    ("rust", "A|T1"): "stratum has N_h = 3 < 5 planned; taken whole at the draw (all 3 eligible)",
    ("swift", "TA"): "take-all census: apple/swift-nio-zlib-support INEL-E4 (23 Swift lines), not replaced",
    ("julia", "A|T1"): "stratum has N_h = 1 < 5 planned; taken whole at the draw",
    ("julia", "A|T2"): "N_h = 5, listed whole without reserve; rank 3 size-capped (316 MB), so r_h = 4",
    ("cpp", "H2|all"): "supplementary stratum processed whole (no reserve): 10 eligible of 18",
    ("cpp", "U|unknown"): "check stratum, all 60 listed rows processed, not replaced: 7 eligible",
    ("cpp", "CHK|c-labelled"): "check stratum, all 60 listed rows processed, not replaced: 14 eligible",
}
PLAN_STRATUM = {}  # planned per plan section 4.1 where it differs from units.csv's n_h
PLAN_STRATUM.update({("rust", "A|T1"): 5, ("julia", "A|T1"): 5})


PLAN_DEFF = {"cpp": 1.36, "rust": 1.25, "swift": 1.18, "julia": 1.27}
PLAN_TOTAL = {"cpp": 227, "rust": 196, "swift": 214, "julia": 163}


def write_report(a, report, out, problems, langs):
    L = []
    L.append("# Main-study units after the walk: inclusion probabilities and weights\n")
    L.append("Produced by `sampling/scripts/finalise_units.py` for languages: %s. Output "
             "`main-study/units-final.csv` (%d eligible, checked-out units). Re-run with "
             "`--languages rust,swift,julia,cpp` when the C++ walk is final.\n" % (", ".join(langs), len(out)))
    L.append(RULES)
    for lang in langs:
        rows = [x for x in report if x["lang"] == lang]
        L.append("## %s\n" % lang)
        L.append("| stratum | role | N_h | planned n_h | listed | walked | outcomes | realised n_h | Nhat_h (elig.) | SE | Nhat if unreachable were eligible | w_i | arm |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for x in rows:
            role = "take-all" if x["ta"] else ("supplementary" if x["sup"] else ("check" if x["chk"] else "primary"))
            oc = ", ".join("%s %d" % kv for kv in sorted(x["codes"].items()))
            L.append("| %s | %s | %s | %d | %d | %d | %s | %d | %.1f | %s | %.1f | %s | %d |" % (
                x["stratum"].replace("|", "\\|"), role, format(x["N"], ","), x["n_plan"], x["listed"], x["P"], oc, x["r"],
                x["Nhat"], (("%.1f" % x["se"]) + ("*" if (x["phat"] == 1 and x["P"] < x["N"] and not x["ta"]) else "")) if not math.isnan(x["se"]) else "n/a", x["Nhat_alt"],
                ("%.2f" % x["w"]) if not math.isnan(x["w"]) else "", x["arm"]))
        prim = [x for x in rows if not x["sup"] and not x["chk"]]
        ws = [w for x in prim for w in x["ws"]]
        realised = sum(x["r"] for x in prim)
        wsn = [w for x in prim if not x["ta"] for w in x["ws"]]
        L.append("")
        L.append("Primary population (take-all + primary strata): realised %d units (plan %d); weights %.2f to %.2f; "
                 "Kish design effect of the weights %.2f including take-all, %.2f excluding take-all "
                 "(plan's allocation deff %.2f, computed without take-all); sum of weights %.0f." % (
                     realised, PLAN_TOTAL[lang], min(ws), max(ws), kish(ws), kish(wsn), PLAN_DEFF[lang], sum(ws)))
        # alt weights
        alt = []
        for x in prim:
            if x["r"]:
                walt = 1.0 if x["ta"] else x["Nhat_alt"] / x["r"]
                alt += [walt] * x["r"]
        L.append("Sensitivity (unreachable units as eligible non-respondents): Kish deff %.2f, sum of weights %.0f." % (
            kish([w for x, w in zip([0] * len(alt), alt)]), sum(alt)))
        L.append("")
        flags = []
        for x in rows:
            if x["r"] < 2:
                if x["P"] >= x["N"]:
                    flags.append("%s: only %d eligible unit(s), but the stratum is a census (N_h = %d): no sampling variance; for variance software that needs two units per stratum, treat it as a certainty stratum" % (x["stratum"], x["r"], x["N"]))
                else:
                    flags.append("%s: only %d eligible unit(s): within-stratum variance not estimable; collapse with a neighbouring stratum for variance estimation" % (x["stratum"], x["r"]))
            if not x["ta"] and x["r"] < x["n_plan"]:
                if x["chk"] or x["sup"]:
                    flags.append("%s: %s stratum processed whole by design and not replaced (realised %d eligible of %d walked; planned n_h %d is not a target)" % (
                        x["stratum"], "check" if x["chk"] else "supplementary", x["r"], x["P"], x["n_plan"]))
                else:
                    flags.append("%s: exhausted before n_h (realised %d of %d; listed %d, walked %d)" % (x["stratum"], x["r"], x["n_plan"], x["listed"], x["P"]))
            if x["ta"] and x["r"] < x["n_plan"]:
                flags.append("%s: take-all census has %d of %d units (ineligible units not replaced)" % (x["stratum"], x["r"], x["n_plan"]))
            if x["S"]:
                flags.append("%s: %d size-capped unit(s) (source %s MB) treated as eligible non-respondents; their weight is carried by the stratum's respondents, whose source totals %.0f MB: per-repository estimates assume the capped units resemble the respondents; per-line estimates miss their lines entirely (their checkout size is %.0f%% of the stratum's walked eligible checkout size; checkout size includes non-code assets, so this bounds the effect rather than measuring a line share)" % (
                    x["stratum"], x["S"], ", ".join("%.0f" % v for v in x["size_mb"]), x["ok_mb"],
                    100 * sum(x["size_mb"]) / (sum(x["size_mb"]) + x["ok_mb"]) if (sum(x["size_mb"]) + x["ok_mb"]) else 0))
        L.append("`*` SE shown as 0 because no ineligible unit was observed among the units walked; the true uncertainty "
                 "of the eligible share is not zero (rule of three: eligible share at least %s in such strata at 95%%)." % "1 - 3/P_h")
        L.append("")
        L.append("Flags:\n")
        for f_ in flags or ["none"]:
            L.append("- " + f_)
        L.append("")
    L.append("## Realised sizes against the plan (section 4.1)\n")
    L.append("| language | primary realised (incl. take-all) | plan | Kish deff of weights excl. take-all | plan deff | incl. take-all |")
    L.append("|---|---|---|---|---|---|")
    for lang in langs:
        prim = [x for x in report if x["lang"] == lang and not x["sup"] and not x["chk"]]
        ws = [w for x in prim for w in x["ws"]]
        wsn = [w for x in prim if not x["ta"] for w in x["ws"]]
        L.append("| %s | %d | %d | %.2f | %.2f | %.2f |" % (lang, sum(x["r"] for x in prim), PLAN_TOTAL[lang],
                 kish(wsn), PLAN_DEFF[lang], kish(ws)))
    L.append("")
    L.append("Strata whose realised size differs from the plan, with the reason:\n")
    for x in report:
        plan_n = PLAN_STRATUM.get((x["lang"], x["stratum"]), x["n_plan"])
        if x["r"] != plan_n:
            L.append("- %s %s: realised %d, plan %d: %s" % (x["lang"], x["stratum"], x["r"], plan_n,
                     REASONS.get((x["lang"], x["stratum"]), "see walk README")))
    L.append("")
    L.append("Full-level arm: applied by OK number as defined in `sample/README.md`. The Swift walk's "
             "`full_arm` column agrees on every unit; the Julia walk's agrees except in A|T2, where it "
             "flagged 3 of the 4 units (the selected slots among 1..4 without trimming); the README "
             "rule trims to ceil(4/2) = 2 in slot-PRN order, and this file follows the README.\n")
    part = [r for r in out if r.get("facts_partial") == 1]
    L.append("## Units with partial syntax-level facts (time limit)\n")
    if part:
        L.append("Kept in the sample (eligibility does not depend on facts); their region frames cover only "
                 "the analysed files, so regions are drawn from that part and estimates for these units "
                 "describe the analysed files only (a coverage gap within the unit, reported per unit):\n")
        L.append("| language | stratum | unit | files analysed / seen (P1) | L_i | w_i |")
        L.append("|---|---|---|---|---|---|")
        for r in part:
            L.append("| %s | %s | %s | %s / %s | %s | %s |" % (r["language"], r["stratum"].replace("|", "\\|"), r["unit_key"],
                     r["files_analysed_P1"], r["files_seen_P1"], r["L_i"], r["w_i"]))
    else:
        L.append("none")
    L.append("")
    if problems:
        L.append("## Join problems\n")
        for p in problems:
            L.append("- " + p)
    open(a.report, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
