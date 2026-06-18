# P8 — Mural Damage-Space Mapping & Pre-Restoration Triage Queue (Reproducibility Package)

Repository: https://github.com/lbiceice/P8-MuralDamage-triage-repro

Reproducibility package for the manuscript *"A Candidate Damage-Space Mapping and
Triage-Queue Method for Pre-Restoration Review of Murals: A Case Study of Five Mural
Regions of the Chaoyuan Tu (Homage to the Origin) at the Yongle Palace"* (target venue:
*npj Heritage Science*).

This package contains the figure generator, the triage-weight sensitivity analysis, and
the **genuine** human-expert severity validation scripts and results that support the
manuscript. It does **not** duplicate the heavy source dataset (see "External data" below);
the scripts read that dataset from the public Zenodo record when `YONGLE_DATA_ROOT` is set.

---

## 1. Purpose & scope

The workflow takes full-grid, patch-level VLM damage-ontology annotations of five Yongle
Palace mural regions (7,455 patches at 512×512) and turns them into three conservation
products:

1. **Full-grid spatial damage maps** (severity + dominant paint-layer pathology) — the
   primary, most directly usable output (`Fig_PD1.png`, `Fig_PD2.png`);
2. an observed-proportion damage-type profile with co-occurrence structure; and
3. an automatic **candidate review-priority queue** with a retained human-adjudication
   gate.

The paper does **not** compete with damage-segmentation/detection methods on accuracy and
reports no detection/segmentation performance.

## 2. Candidate-not-gold framing (read this first)

- The machine (VLM) outputs are **CANDIDATE annotations for expert browsing/prioritization
  prior to review**, *not* adjudicated gold-standard damage judgements and *not* directly
  usable decision conclusions. Final adjudication rests with conservation experts.
- The quality-gate label **`PASS` means "not prioritized/flagged by the heuristic" — it
  does NOT mean "the damage judgement passed / is correct."** `PASS`/`REVIEW`/`BLOCK` flag
  routing risks (parse failure, low confidence, process flags, terminology mismatch, no-
  damage result); they do *not* threshold `review_priority`. The two functions are
  separate, so the queue can include low/zero-priority items that nonetheless trigger
  gating.

## 3. GB/T 30237 alignment (legacy 2013 → 2025 mapping)

The dataset's four-aspect controlled vocabulary (P1 paint layer / P2 ground-plaster
*dizhang* / P3 support body / P4 surface contamination) was **originally based on
GB/T 30237-2013**. This work **interprets those terms by mapping them to the current
GB/T 30237-2025**, and cross-references the ICOMOS-ISCS 2008 *Illustrated Glossary on Stone
Deterioration Patterns* (a stone-heritage glossary that only approximately anchors mural
paint layers/grounds). The ontology itself is attributed to the released data descriptor;
this paper adopts and interprets it.

## 4. Headline results reproduced by this package

### 4a. Genuine two-expert severity validation (200-patch human-review control cohort)
Computed against **genuine** hand-filled human expert labels (published Zenodo
`human_review_control/expert_b_raw_records_20260522.csv`), NOT any model-derived labels.
Machine severity vs. Expert B (the cleaner reference, n=200):

| metric | value |
|---|---|
| within ±1 level agreement | **93.0 %** |
| linear weighted κ | **0.308** |
| Spearman ρ | **0.469** |
| exact agreement | 66.5 % |
| high-severity precision (machine severe/critical confirmed ≥severe) | **30.8 %** (8/26) |

The machine is **systematically more severe** than experts (mean machine−human ≈ +0.40
level; machine_higher 66 vs machine_lower 1). Two-expert (A vs B) agreement on the 5-level
severity ordinal: within ±1 = 98.4 %, weighted κ = 0.331, ρ = 0.356. Only severity and
D2/D3 applicability are cleanly comparable (shared scale/binary); D1 fine identity, D4
disease-type, and D5 spatial-fine labels use the experts' natural vocabulary vs the machine
controlled vocabulary and are **deliberately NOT compared** (a vetted crosswalk would be
required). Cohort = 200-patch human-review control set ONLY, not the full corpus; no
accuracy / macro-F1 is claimed.

### 4b. Triage-queue robustness (weight-perturbation sensitivity)
Each of the five severity weights independently perturbed ±50 % (uniform), 100 replicates,
fixed seed 20260617:

| metric | value |
|---|---|
| Kendall τ-b (perturbed vs nominal rank) | mean **0.979** [95 % empirical 0.938, 0.998], min 0.880 |
| top-100 set retention | mean **71.6 %** [95 % 0.28, 0.99] |

Interpretation: the overall queue ordering is **robust** to the (admittedly arbitrary)
absolute weight values (τ-b ≫ 0.8); the precise top-of-queue composition is only
**moderately stable**. The severity weights {intact 0, mild 0.02, moderate 0.05, severe
0.08, critical 0.10} are a heuristic ordinal-urgency scheme: their sole role is to preserve
"more severe ⇒ higher priority"; the absolute values are not calibrated.

## 5. External data

The heavy source data are **NOT** duplicated in this package. They are referenced through
the public dataset DOI `10.5281/zenodo.19718760`. Download or mount the corresponding
repository package, then set:

```bash
export YONGLE_DATA_ROOT=/path/to/YongleAI_SciData_repository_upload_20260414
```

The scripts expect these files under that root:

- **File:** `metadata/step4_manifest.csv` (7,455 rows; ≈4.2 MB)
- **Role:** the released full-grid patch manifest. Every script here reads it **read-only**
  as the single source of truth for: patch grid coordinates (`row`, `col`), per-patch
  `severity` / `severity_cn`, `P1` dominant paint-layer pathology, `area_pct`, and the
  released `review_priority` field (which the triage formula reproduces row-by-row, max abs
  diff < 1e-15 across all 7,455 rows).
- The genuine-expert revalidation additionally references, from the **same released Zenodo
  package**: `human_review_control/expert_b_raw_records_20260522.csv` (genuine expert-B
  labels), `annotations/consensus_labels_s3.csv` (machine D2/D3), and
  `human_review_control/review_id_to_patch_id_20260524.csv` (crosswalk). Expert-A labels
  are supplied separately by the author and can be passed through `EXPERT_A_CSV`.

For the two-expert recomputation script, also set `EXPERT_A_CSV` and, if using Expert-B
JSON snapshots rather than the public CSV, `EXPERT_B_JSON_DIR`.

## 6. SUPERSEDED / contaminated file — deliberately EXCLUDED

`_science/p8_expert_severity_validation.{py,json}` (and the related
`p001_expert_partial_validation.{py,json}`) are **SUPERSEDED and excluded from this
package**. Those scripts read an "expert B" master table that was later found to be
**Qwen3-VL-235B-A22B-Thinking model output** mistaken for the human expert's hand-filled
answers (a pipeline contamination, not fabrication). Their outputs are therefore
machine-vs-Qwen, **not** machine-vs-human, and must not be cited as expert validation. They
are replaced by the genuine-source scripts in this package
(`p8_p001_GENUINE_human_revalidation.*` and `p001_p8_two_expert_recompute_20260617.*`).
See the workspace note `_science/_SUPERSEDED_NOTE_20260616.md`. **Do not use the superseded
files.** The public Zenodo record `zenodo.19718760` used the genuine data and was never
exposed to the contamination.

## 7. File inventory

```
P8_damage_triage_repro/
├── README.md                         this file
├── ZENODO_DESCRIPTION.md             ready-to-paste deposit metadata + CITATION.cff skeleton
├── LICENSE                           MIT (code); CC BY 4.0 for derived data tables
├── requirements.txt                  Python dependencies
├── figures/
│   ├── Fig_PD1.png                   severity full-grid spatial map (English legend)
│   └── Fig_PD2.png                   dominant paint-layer (P1) pathology spatial map (English legend)
├── scripts/
│   ├── p8_make_pd_figures.py         regenerates Fig_PD1/PD2 from step4_manifest.csv
│   ├── p8_triage_weight_sensitivity_20260617.py   weight-perturbation robustness (§5.5)
│   ├── p8_p001_GENUINE_human_revalidation.py       genuine machine-vs-human severity + D2/D3
│   └── p001_p8_two_expert_recompute_20260617.py    genuine two-expert IRR + machine-vs-expert
└── results/
    ├── p8_triage_weight_sensitivity_20260617.json
    ├── p8_p001_GENUINE_human_revalidation.json
    ├── two_expert_recompute_20260617.json
    └── two_expert_recompute_20260617.md            human-readable results table
```

## 8. How to reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1) Point the scripts at the deposited data.
export YONGLE_DATA_ROOT=/path/to/YongleAI_SciData_repository_upload_20260414

# 2) Optional: provide the author-held Expert-A CSV and Expert-B JSON snapshots
#    for the two-expert recomputation script.
export EXPERT_A_CSV=/path/to/expert_a_review.csv
export EXPERT_B_JSON_DIR=/path/to/expert_b_filled_records

# 3) Spatial damage maps (Fig_PD1 / Fig_PD2)
python scripts/p8_make_pd_figures.py

# 4) Triage-weight robustness (writes the *_sensitivity_*.json)
python scripts/p8_triage_weight_sensitivity_20260617.py

# 5) Genuine machine-vs-human severity + D2/D3 (writes *_GENUINE_*.json)
python scripts/p8_p001_GENUINE_human_revalidation.py

# 6) Genuine two-expert IRR + machine-vs-expert severity (writes two_expert_recompute_*.json/.md)
python scripts/p001_p8_two_expert_recompute_20260617.py
```

### Triage formula (the heuristic under test)

```
review_priority = area_pct × w(severity)

w = { intact: 0.00, mild: 0.02, moderate: 0.05, severe: 0.08, critical: 0.10 }
```

This reproduces the released `review_priority` column row-by-row for all 7,455 patches
(max abs diff < 1e-15). The weights are heuristic ordinal-urgency values only — the
absolute magnitudes are arbitrary; §5.5 confirms the queue ranking is robust to them.

## 9. Integrity notes

- All reported numbers are AS-COMPUTED, favorable or not; no value was hand-edited.
- Severity scale: intact < mild < moderate < severe < critical (0..4). The substring→level
  mapping table (Chinese + English raw values) is embedded in the result JSON/MD.
- Two-expert agreement excludes 9 rows flagged unusable by either expert
  (R0002, R0022, R0121, R0122, R0132, R0135, R0136, R0143, R0174).
- The figures now carry **English legends/titles** (regenerated for submission); no CJK
  font is required to reproduce them.
