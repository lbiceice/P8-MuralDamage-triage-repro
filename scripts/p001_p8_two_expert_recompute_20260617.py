#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Two-expert (A=焦花花 / B=王兆龙) inter-rater agreement + machine-vs-expert
severity diagnostics on the 200-patch human-review cohort.

INTEGRITY RULES (enforced in code):
  * ONLY genuine human labels are used. No `agreement_with_expert_*`, no model/
    tool/Qwen field is ever read as a human judgment.
  * Every severity vocabulary value is mapped through ONE explicit table (SEV_MAP).
    Any value that cannot be mapped is counted in `unmapped` and EXCLUDED, never
    guessed.
  * D5 (spatial fine) and D1/D4-type fine semantics are deliberately NOT computed
    across the two natural vocabularies (would need an expert-vetted crosswalk).
  * The two-expert "concordant subset" is a STRICTER PSEUDO-REFERENCE, explicitly
    NOT an adjudicated gold standard.
  * No full-corpus accuracy / balanced-accuracy / macro-F1 is reported. This is
    inter-expert + machine-vs-expert diagnostics on the 200-patch cohort only.

INPUTS (all genuine, verified):
  Expert A : expert1_human_review_200_v3_full_taxonomy_LATEST_BROWSER_AUTOSAVE.csv (200 rows)
  Expert B : per-record JSON expert_b_filled_records/R0001..R0200 (200 files)
             (the preferred gold_data_tables/expert_b_all200_input.csv holds ONLY
              an input manifest -- Patch ID/patch_id/review_id/batch_position/
              image_filename -- with NO labels, so we fall back to the JSON, which
              carries the same field names as Expert A.)
  Machine  : step4_manifest.csv severity_cn (5-level) + consensus_labels_s3.csv
             D2/D3 controlled vocab, joined via review_id_to_patch_id_20260524.csv.
"""
import os, re, json, glob
import numpy as np
import pandas as pd
from collections import Counter

# ----------------------------------------------------------------------------- paths
A_CSV = os.path.expanduser(os.environ.get(
    "EXPERT_A_CSV",
    "external_data/expert_a/expert1_human_review_200_v3_full_taxonomy_LATEST_BROWSER_AUTOSAVE.csv",
))
B_JSON_DIR = os.path.expanduser(os.environ.get(
    "EXPERT_B_JSON_DIR",
    "external_data/expert_b_filled_records",
))
REPO = os.path.expanduser(os.environ.get(
    "YONGLE_DATA_ROOT",
    "external_data/YongleAI_SciData_repository_upload_20260414",
))
HRC = REPO + "/human_review_control"
MAP_CSV = HRC + "/review_id_to_patch_id_20260524.csv"
S4_CSV  = REPO + "/metadata/step4_manifest.csv"
CON_CSV = REPO + "/annotations/consensus_labels_s3.csv"

OUT_JSON = os.path.expanduser(os.environ.get(
    "P8_TWO_EXPERT_OUT_JSON",
    "results/two_expert_recompute_20260617.json",
))
OUT_MD = os.path.expanduser(os.environ.get(
    "P8_TWO_EXPERT_OUT_MD",
    "results/two_expert_recompute_20260617.md",
))
os.makedirs(os.path.dirname(OUT_JSON) or ".", exist_ok=True)
os.makedirs(os.path.dirname(OUT_MD) or ".", exist_ok=True)

# ----------------------------------------------------------------------------- mappings
# Severity -> shared 5-level ordinal scale  intact<mild<moderate<severe<critical = 0..4
# Substring match on a normalized (lower, stripped) value. Order: try exact-ish keys.
SEV_LEVELS = ["intact", "mild", "moderate", "severe", "critical"]
SEV_MAP = {
    # intact / no visible disease / fully preserved
    "intact": 0, "negligible": 0, "none": 0, "完好": 0, "完整": 0, "保存完好": 0,
    # mild
    "mild": 1, "轻微": 1, "轻微损伤": 1,
    # moderate
    "moderate": 2, "中度": 2, "中等": 2, "中度损伤": 2,
    # severe
    "severe": 3, "严重": 3, "严重损伤": 3,
    # critical / total loss / endangered
    "critical": 4, "濒危": 4, "完全损毁": 4,
}
# Coarse primary-class controlled-vocab harmonization (documented, flagged).
# Expert B emitted "人物类" (person) on 2 records; treated as the coarse
# "神祇人物类" (deity-person) bucket for the EXACT-agreement variant; also a
# STRICT variant is reported where this harmonization is NOT applied.
PRIMARY_HARMONIZE = {"人物类": "神祇人物类"}


def norm(s):
    return ("" if s is None else str(s)).strip()


def sev_level(raw):
    """Map a severity string to 0..4 or return None (unmapped)."""
    s = norm(raw).lower()
    if s in ("", "n/a", "na", "无", "none・无可见病害 / 保存完好".lower()):
        # explicit junk / N/A -> unmapped (caller decides). But the polluted
        # 'none・...' clearly starts with none -> intact; handle below by substring.
        pass
    # substring search, longest keys first so '轻微损伤' wins over nothing, etc.
    for k in sorted(SEV_MAP, key=len, reverse=True):
        if k in s:
            return SEV_MAP[k]
    return None


def applic(v, *, d3=False):
    """Binary applicability: 1 present, 0 none/N-A. For D3 machine, '空手'
    (empty-handed) means NO held object -> 0."""
    s = norm(v)
    sl = s.lower()
    if s in ("", "N/A", "无", "NA", "none", "有"):
        # NOTE '有' (=present, used by Expert B for D2/D3) IS present -> handle below
        if s == "有":
            return 1
        return 0
    if d3 and s == "空手":
        return 0
    if sl in ("n/a", "na", "none"):
        return 0
    return 1


# ----------------------------------------------------------------------------- kappa / stats
def cohen_kappa(a, b):
    a = np.asarray(a); b = np.asarray(b); n = len(a)
    if n == 0:
        return float("nan")
    cats = sorted(set(a.tolist()) | set(b.tolist()))
    po = float((a == b).mean())
    pe = sum((np.mean(a == c)) * (np.mean(b == c)) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def weighted_kappa(a, b, k=5, weight="linear"):
    a = np.asarray(a, int); b = np.asarray(b, int)
    O = np.zeros((k, k))
    for x, y in zip(a, b):
        O[x, y] += 1
    n = O.sum()
    if n == 0:
        return float("nan")
    r = O.sum(1); c = O.sum(0); E = np.outer(r, c) / n
    W = np.array([[abs(i - j) if weight == "linear" else (i - j) ** 2
                   for j in range(k)] for i in range(k)])
    den = (W * E).sum()
    return 1 - (W * O).sum() / den if den > 0 else float("nan")


def spearman(a, b):
    if len(a) < 2:
        return float("nan")
    return float(pd.Series(a).corr(pd.Series(b), method="spearman"))


def rnd(x, d=4):
    try:
        return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), d)
    except Exception:
        return None


# ----------------------------------------------------------------------------- load humans
A = list(pd.read_csv(A_CSV, dtype=str, keep_default_na=False,
                     encoding="utf-8-sig").to_dict("records"))
A = {norm(r["review_id"]): r for r in A}

B = {}
for f in sorted(glob.glob(B_JSON_DIR + "/*.json")):
    r = json.load(open(f, encoding="utf-8"))
    B[norm(r["review_id"])] = r

ALL_RIDS = sorted(set(A) | set(B))
assert len(ALL_RIDS) == 200, f"expected 200 review_ids, got {len(ALL_RIDS)}"


def is_unusable(r):
    return norm(r.get("unusable_flag")).upper() == "TRUE"


unusable_A = [rid for rid in ALL_RIDS if rid in A and is_unusable(A[rid])]
unusable_B = [rid for rid in ALL_RIDS if rid in B and is_unusable(B[rid])]
unusable_any = sorted(set(unusable_A) | set(unusable_B))

flags = {"unmapped": {}, "harmonized_primary_records": [], "notes": []}

# ============================================================================ 1. A-vs-B
two_expert = {}

# ---- 1a. CY_primary_class (coarse) ----
def primary_usable(v):
    s = norm(v)
    return s not in ("", "N/A", "NA")

pairs_strict = []     # no 人物类->神祇人物类 harmonization
pairs_harm = []       # with harmonization
prim_n_rids = []
for rid in ALL_RIDS:
    if rid in unusable_any:
        continue
    if rid not in A or rid not in B:
        continue
    va, vb = norm(A[rid]["CY_primary_class"]), norm(B[rid]["CY_primary_class"])
    if not (primary_usable(va) and primary_usable(vb)):
        continue
    prim_n_rids.append(rid)
    pairs_strict.append((va, vb))
    vbh = PRIMARY_HARMONIZE.get(vb, vb)
    vah = PRIMARY_HARMONIZE.get(va, va)
    if vb in PRIMARY_HARMONIZE:
        flags["harmonized_primary_records"].append(
            {"review_id": rid, "expert": "B", "raw": vb, "mapped_to": vbh,
             "expert_A_value": va})
    pairs_harm.append((vah, vbh))

def cat_block(pairs):
    a = np.array([p[0] for p in pairs]); b = np.array([p[1] for p in pairs])
    # encode to ints for kappa
    cats = sorted(set(a.tolist()) | set(b.tolist()))
    idx = {c: i for i, c in enumerate(cats)}
    ai = np.array([idx[x] for x in a]); bi = np.array([idx[x] for x in b])
    return dict(n=len(pairs),
                exact_agreement=rnd((a == b).mean()),
                cohen_kappa=rnd(cohen_kappa(ai, bi)),
                categories=cats,
                A_dist=dict(Counter(a.tolist())),
                B_dist=dict(Counter(b.tolist())))

two_expert["CY_primary_class"] = {
    "harmonized": cat_block(pairs_harm),
    "strict_no_harmonization": cat_block(pairs_strict),
    "note": ("Expert B controlled-vocab value '人物类' (2 records) harmonized to "
             "'神祇人物类' for the primary 'harmonized' result; 'strict' variant "
             "keeps them distinct. Records: " +
             ", ".join(x["review_id"] for x in flags["harmonized_primary_records"])),
}

# ---- 1b. severity (ordinal 5-level) ----
sev_pairs = []
sev_rids = []
sev_unmapped = []
for rid in ALL_RIDS:
    if rid in unusable_any:
        continue
    if rid not in A or rid not in B:
        continue
    la = sev_level(A[rid].get("severity_label"))
    lb = sev_level(B[rid].get("severity_label"))
    if la is None:
        sev_unmapped.append({"review_id": rid, "expert": "A",
                             "raw": norm(A[rid].get("severity_label"))})
    if lb is None:
        sev_unmapped.append({"review_id": rid, "expert": "B",
                             "raw": norm(B[rid].get("severity_label"))})
    if la is None or lb is None:
        continue
    sev_pairs.append((la, lb)); sev_rids.append(rid)

flags["unmapped"]["severity_two_expert"] = sev_unmapped
sa = np.array([p[0] for p in sev_pairs]); sb = np.array([p[1] for p in sev_pairs])
two_expert["severity"] = dict(
    n=len(sev_pairs),
    exact_agreement=rnd((sa == sb).mean()),
    within_1_level=rnd((np.abs(sa - sb) <= 1).mean()),
    linear_weighted_kappa=rnd(weighted_kappa(sa, sb, weight="linear")),
    spearman_rho=rnd(spearman(sa, sb)),
    A_dist={SEV_LEVELS[i]: int((sa == i).sum()) for i in range(5)},
    B_dist={SEV_LEVELS[i]: int((sb == i).sum()) for i in range(5)},
    mapping=SEV_MAP,
    scale=SEV_LEVELS,
)

# ---- 1c. D2 (headgear) & D3 (held-object) applicability ----
for dim, d3 in [("D2_label", False), ("D3_label", True)]:
    pp = []
    rids = []
    for rid in ALL_RIDS:
        if rid in unusable_any:
            continue
        if rid not in A or rid not in B:
            continue
        # human applicability never uses 空手 (machine-only token); d3 flag harmless
        aa = applic(A[rid].get(dim))
        bb = applic(B[rid].get(dim))
        pp.append((aa, bb)); rids.append(rid)
    a = np.array([p[0] for p in pp]); b = np.array([p[1] for p in pp])
    two_expert[dim + "_applicability"] = dict(
        n=len(pp),
        exact_agreement=rnd((a == b).mean()),
        cohen_kappa=rnd(cohen_kappa(a, b)),
        A_present=int(a.sum()), B_present=int(b.sum()),
        note=("binary present-vs-none/N-A; Expert vocab '无'/'N/A' -> 0, '有' and any "
              "specific item -> 1. Small n for D3 reported honestly."),
    )

# ============================================================================ 2. machine vs expert
MAP = pd.read_csv(MAP_CSV, dtype=str, keep_default_na=False).to_dict("records")
rid2p4 = {norm(r["review_id"]): norm(r["patch_id_step4"]) for r in MAP}
rid2p3 = {norm(r["review_id"]): norm(r["patch_id_step3"]) for r in MAP}

S4 = pd.read_csv(S4_CSV, dtype=str, keep_default_na=False).to_dict("records")
sevcol = "severity_cn" if "severity_cn" in S4[0] else "severity"
p4_sev = {norm(r["patch_id"]): norm(r[sevcol]) for r in S4}

CON = pd.read_csv(CON_CSV, dtype=str, keep_default_na=False).to_dict("records")
con = {norm(r["patch_id"]): r for r in CON}

# machine severity per review_id (level 0..4)
mach_sev = {}
mach_unmapped = []
for rid in ALL_RIDS:
    p4 = rid2p4.get(rid)
    lv = sev_level(p4_sev.get(p4, "")) if p4 else None
    if lv is None and p4:
        mach_unmapped.append({"review_id": rid, "patch_id": p4,
                              "raw": p4_sev.get(p4, "")})
    mach_sev[rid] = lv
flags["unmapped"]["machine_severity"] = mach_unmapped


def mach_vs(expert_levels, label):
    """expert_levels: dict rid->level (already mapped, usable, non-unusable)."""
    rids = [rid for rid in expert_levels
            if expert_levels[rid] is not None and mach_sev.get(rid) is not None]
    m = np.array([mach_sev[r] for r in rids])
    h = np.array([expert_levels[r] for r in rids])
    n = len(rids)
    if n == 0:
        return {"n": 0}
    hi = int((m - h > 0).sum()); lo = int((m - h < 0).sum()); eq = int((m == h).sum())
    sev_mask = m >= 3
    conf = int(((m >= 3) & (h >= 3)).sum())
    prec = rnd(conf / sev_mask.sum()) if sev_mask.sum() else None
    return dict(
        reference=label, n=n,
        exact_agreement=rnd((m == h).mean()),
        within_1_level=rnd((np.abs(m - h) <= 1).mean()),
        linear_weighted_kappa=rnd(weighted_kappa(m, h, weight="linear")),
        spearman_rho=rnd(spearman(m, h)),
        machine_higher=hi, machine_lower=lo, equal=eq,
        mean_machine_minus_expert=rnd((m - h).mean()),
        machine_severe_or_critical_n=int(sev_mask.sum()),
        of_which_expert_confirmed_severe_plus=conf,
        high_severity_precision=prec,
        machine_dist={SEV_LEVELS[i]: int((m == i).sum()) for i in range(5)},
        expert_dist={SEV_LEVELS[i]: int((h == i).sum()) for i in range(5)},
    )


# Expert A / B usable severity levels (exclude that expert's own unusable rows)
levA = {}
for rid in ALL_RIDS:
    if rid in A and not is_unusable(A[rid]):
        lv = sev_level(A[rid].get("severity_label"))
        if lv is not None:
            levA[rid] = lv
levB = {}
for rid in ALL_RIDS:
    if rid in B and not is_unusable(B[rid]):
        lv = sev_level(B[rid].get("severity_label"))
        if lv is not None:
            levB[rid] = lv

# concordant subset: A and B agree on EXACT severity level (both usable)
concordant = {rid: levA[rid] for rid in levA
              if rid in levB and levA[rid] == levB[rid]}

machine_block = {
    "vs_expert_A": mach_vs(levA, "Expert A alone"),
    "vs_expert_B": mach_vs(levB, "Expert B alone"),
    "vs_two_expert_concordant": {
        **mach_vs(concordant, "two-expert concordant subset (NOT adjudicated gold)"),
        "WARNING": ("concordant subset = patches where A and B independently assigned "
                    "the SAME severity level; a stricter pseudo-reference, NOT an "
                    "adjudicated gold standard."),
        "n_concordant_pairs": len(concordant),
    },
}

# ============================================================================ excluded
excluded = {
    "D1_label_fine_identity": "natural vocab vs machine controlled vocab; needs expert-vetted crosswalk.",
    "D4_label_disease_type": "type semantics differ across vocabularies; only its 5-level severity proxy (via severity_label) is compared.",
    "D5_label_spatial_fine": ("too sparse / divergent vocab. Expert A: 188/200 = N/A "
                              "(only 12 filled). Expert B uses 队伍区/仪仗区/云气区/N/A. "
                              "No shared scale -> EXCLUDED, not guessed."),
    "P1-P4,R1,CY_secondary/tertiary": "free / natural vocabulary, not directly comparable; excluded.",
}

# ============================================================================ assemble
out = dict(
    title="Two-expert (A=焦花花 / B=王兆龙) IRR + machine-vs-expert severity diagnostics",
    cohort="200-patch human-review control cohort ONLY (NOT full corpus).",
    generated="2026-06-17",
    sources=dict(expert_A=A_CSV, expert_B_json_dir=B_JSON_DIR,
                 expert_B_preferred_csv_status=("gold_data_tables/expert_b_all200_input.csv "
                 "is an INPUT MANIFEST with no labels -> fell back to per-record JSON"),
                 machine_severity=S4_CSV + " :: " + sevcol,
                 machine_D2_D3=CON_CSV, crosswalk=MAP_CSV),
    usable_filter=dict(
        unusable_expert_A=unusable_A, unusable_expert_B=unusable_B,
        unusable_either_excluded=unusable_any,
        note=("rows flagged unusable by EITHER expert are excluded from two-expert "
              "agreement; for machine-vs-A and machine-vs-B only that expert's own "
              "unusable rows are excluded."),
    ),
    severity_mapping_table=SEV_MAP,
    severity_scale=SEV_LEVELS,
    primary_class_harmonization=PRIMARY_HARMONIZE,
    two_expert_agreement=two_expert,
    machine_vs_expert_severity=machine_block,
    excluded_fields=excluded,
    integrity_flags=flags,
)

os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
json.dump(out, open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# ----------------------------------------------------------------------------- markdown
def f(x):
    return "n/a" if x is None else (f"{x:.4f}" if isinstance(x, float) else str(x))

te = two_expert
mb = machine_block
md = []
md.append("# Two-expert IRR + machine-vs-expert severity (200-patch cohort)\n")
md.append("_Generated 2026-06-17. Genuine human labels only. Cohort = 200-patch "
          "human-review control set, NOT full corpus. No accuracy/macro-F1 claimed._\n")
md.append(f"\nExpert B labels source: per-record JSON (the preferred "
          f"`expert_b_all200_input.csv` is an input manifest with no labels).\n")
md.append(f"\nUnusable rows excluded (either expert): "
          f"{', '.join(unusable_any) or 'none'} (A: {len(unusable_A)}, B: {len(unusable_B)}).\n")

md.append("\n## 1. Two-expert (A vs B) agreement\n")
md.append("| Field | n | exact % | within ±1 | Cohen κ | weighted κ | Spearman ρ |")
md.append("|---|---|---|---|---|---|---|")
p = te["CY_primary_class"]["harmonized"]
md.append(f"| CY_primary_class (harmonized) | {p['n']} | {f(p['exact_agreement'])} | — | {f(p['cohen_kappa'])} | — | — |")
ps = te["CY_primary_class"]["strict_no_harmonization"]
md.append(f"| CY_primary_class (strict) | {ps['n']} | {f(ps['exact_agreement'])} | — | {f(ps['cohen_kappa'])} | — | — |")
s = te["severity"]
md.append(f"| severity (5-level ordinal) | {s['n']} | {f(s['exact_agreement'])} | {f(s['within_1_level'])} | — | {f(s['linear_weighted_kappa'])} | {f(s['spearman_rho'])} |")
d2 = te["D2_label_applicability"]; d3 = te["D3_label_applicability"]
md.append(f"| D2 headgear applicability (binary) | {d2['n']} | {f(d2['exact_agreement'])} | — | {f(d2['cohen_kappa'])} | — | — |")
md.append(f"| D3 held-object applicability (binary) | {d3['n']} | {f(d3['exact_agreement'])} | — | {f(d3['cohen_kappa'])} | — | — |")
md.append(f"\nD2 present counts A={d2['A_present']} / B={d2['B_present']}; "
          f"D3 present A={d3['A_present']} / B={d3['B_present']} (small n by nature).\n")

md.append("\n## 2. Machine-vs-expert severity (three references)\n")
md.append("| Reference | n | exact % | within ±1 | weighted κ | Spearman ρ | mach−exp mean | M>E / M<E / = | high-sev precision |")
md.append("|---|---|---|---|---|---|---|---|---|")
for key in ["vs_expert_A", "vs_expert_B", "vs_two_expert_concordant"]:
    r = mb[key]
    lbl = {"vs_expert_A": "Expert A alone", "vs_expert_B": "Expert B alone",
           "vs_two_expert_concordant": "Concordant subset (pseudo-ref)"}[key]
    md.append(f"| {lbl} | {r['n']} | {f(r['exact_agreement'])} | {f(r['within_1_level'])} | "
              f"{f(r['linear_weighted_kappa'])} | {f(r['spearman_rho'])} | "
              f"{f(r['mean_machine_minus_expert'])} | "
              f"{r['machine_higher']} / {r['machine_lower']} / {r['equal']} | "
              f"{f(r['high_severity_precision'])} "
              f"({r['of_which_expert_confirmed_severe_plus']}/{r['machine_severe_or_critical_n']}) |")
md.append("\n_Concordant subset is a STRICTER PSEUDO-REFERENCE (A and B independently "
          "agree on level), NOT an adjudicated gold standard._\n")

md.append("\n## Severity mapping table used\n")
md.append("Shared scale: " + " < ".join(SEV_LEVELS) + " (0..4)\n")
md.append("| raw value (substring) | level |")
md.append("|---|---|")
for k in sorted(SEV_MAP, key=lambda x: (SEV_MAP[x], x)):
    md.append(f"| `{k}` | {SEV_LEVELS[SEV_MAP[k]]} ({SEV_MAP[k]}) |")

md.append("\n## Excluded fields (not guessed)\n")
for k, v in excluded.items():
    md.append(f"- **{k}**: {v}")

md.append("\n## Integrity flags\n")
um = flags["unmapped"]
md.append(f"- Unmapped severity values (two-expert): {len(um['severity_two_expert'])} "
          + (str(um['severity_two_expert']) if um['severity_two_expert'] else "(none)"))
md.append(f"- Unmapped machine severity: {len(um['machine_severity'])} "
          + (str(um['machine_severity']) if um['machine_severity'] else "(none)"))
md.append(f"- Primary-class harmonized records (B 人物类→神祇人物类): "
          f"{[x['review_id'] for x in flags['harmonized_primary_records']] or '(none)'}")

open(OUT_MD, "w", encoding="utf-8").write("\n".join(md) + "\n")

print("WROTE", OUT_JSON)
print("WROTE", OUT_MD)
print("\n--- KEY NUMBERS ---")
print("two-expert primary κ (harmonized) n=%d κ=%s exact=%s" % (
    p["n"], f(p["cohen_kappa"]), f(p["exact_agreement"])))
print("two-expert severity n=%d wκ=%s ρ=%s exact=%s within1=%s" % (
    s["n"], f(s["linear_weighted_kappa"]), f(s["spearman_rho"]),
    f(s["exact_agreement"]), f(s["within_1_level"])))
print("two-expert D2 κ=%s (n=%d) ; D3 κ=%s (n=%d)" % (
    f(d2["cohen_kappa"]), d2["n"], f(d3["cohen_kappa"]), d3["n"]))
for key in ["vs_expert_A", "vs_expert_B", "vs_two_expert_concordant"]:
    r = mb[key]
    print("machine %s: n=%d exact=%s w1=%s wκ=%s ρ=%s highsevP=%s" % (
        key, r["n"], f(r["exact_agreement"]), f(r["within_1_level"]),
        f(r["linear_weighted_kappa"]), f(r["spearman_rho"]),
        f(r["high_severity_precision"])))
