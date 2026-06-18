# Zenodo deposit metadata (ready to paste)

## Title
Reproducibility package: Candidate damage-space mapping and pre-restoration triage queue
for murals — Yongle Palace *Chaoyuan Tu* case study

## Abstract (~150 words)
This package reproduces the figures and validation analyses of a reproducible,
annotation-driven pre-restoration screening workflow for murals. Full-grid, patch-level
vision-language-model damage-ontology annotations of five Yongle Palace *Chaoyuan Tu*
regions (7,455 patches) — aligned to GB/T 30237 (legacy 2013 interpreted via current 2025)
and cross-referencing ICOMOS-ISCS terminology — are turned into spatial damage maps, a
damage-type profile, and an automatic candidate review-priority queue with a retained
human-adjudication gate. Machine outputs are CANDIDATE annotations for expert
prioritization, not adjudicated gold. Against genuine two-expert human labels (200-patch
control cohort), machine severity reaches within-±1 agreement of 93.0 % (weighted κ=0.308,
ρ=0.469) and is systematically more severe than experts. The triage queue is robust to
±50 % weight perturbation (Kendall τ-b=0.979; top-100 retention 71.6 %). Includes figure
generator, sensitivity and validation scripts, and result tables. The heavy source manifest
is deposited separately.

## Keywords
mural conservation; damage spatial mapping; pre-restoration triage; ICOMOS-ISCS;
GB/T 30237; vision-language model; inter-rater reliability; reproducibility;
computational cultural heritage; Yongle Palace

## Recommended license
- Code: **MIT**
- Derived data tables / result files: **CC BY 4.0**
- (Set the Zenodo deposit "License" field to MIT for the code archive, and note the CC BY
  4.0 terms for the derived tables in the description.)

## Upload type / related identifiers
- Upload type: **Software** (with the manuscript as a related "is supplement to" once a DOI
  exists).
- Related: the source dataset / full-grid manifest, deposited separately (or the existing
  public Zenodo record `10.5281/zenodo.19718760`, which uses the genuine, uncontaminated
  human data). Add it as "references / is derived from".

## Note on authorship (single-blind venue)
P8 targets a **single-blind** venue, so authorship need not be hidden, but the author may
prefer a minimal author block at deposit time (and may keep the Zenodo record private /
restricted until acceptance to avoid de-anonymizing any blinded supplementary link). Use
the placeholder block below and fill it in before publishing the record.

## CITATION.cff skeleton
```yaml
cff-version: 1.2.0
message: "If you use this package, please cite it as below."
title: "Reproducibility package: Candidate damage-space mapping and pre-restoration triage queue for murals (Yongle Palace Chaoyuan Tu case study)"
type: software
authors:
  - family-names: "Liang"
    given-names: "Bingbing"
    affiliation: "School of AI Engineering, Guangzhou College of Technology and Business; Faculty of Fine and Applied Arts, Khon Kaen University"
    orcid: "https://orcid.org/0009-0007-5344-0594"
version: "1.0.0"
date-released: "2026-06-17"
license: MIT
keywords:
  - mural conservation
  - damage spatial mapping
  - pre-restoration triage
  - ICOMOS-ISCS
  - GB/T 30237
  - vision-language model
  - reproducibility
# doi: "10.5281/zenodo.XXXXXXX"   # fill in after first Zenodo publish
repository-code: "https://github.com/lbiceice/P8-MuralDamage-triage-repro"
references:
  - type: data
    title: "Yongle Palace mural full-grid damage-ontology manifest (step4_manifest.csv) and human-review-control labels"
    doi: "10.5281/zenodo.19718760"
    notes: "Heavy source data deposited separately; read read-only by every script in this package."
```
