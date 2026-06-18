# Two-expert IRR + machine-vs-expert severity (200-patch cohort)

_Generated 2026-06-17. Genuine human labels only. Cohort = 200-patch human-review control set, NOT full corpus. No accuracy/macro-F1 claimed._


Expert B labels source: per-record JSON (the preferred `expert_b_all200_input.csv` is an input manifest with no labels).


Unusable rows excluded (either expert): R0002, R0022, R0121, R0122, R0132, R0135, R0136, R0143, R0174 (A: 9, B: 0).


## 1. Two-expert (A vs B) agreement

| Field | n | exact % | within ±1 | Cohen κ | weighted κ | Spearman ρ |
|---|---|---|---|---|---|---|
| CY_primary_class (harmonized) | 186 | 0.8280 | — | 0.6467 | — | — |
| CY_primary_class (strict) | 186 | 0.8226 | — | 0.6390 | — | — |
| severity (5-level ordinal) | 191 | 0.7592 | 0.9843 | — | 0.3309 | 0.3556 |
| D2 headgear applicability (binary) | 191 | 0.8325 | — | 0.5206 | — | — |
| D3 held-object applicability (binary) | 191 | 0.9162 | — | 0.5324 | — | — |

D2 present counts A=26 / B=56; D3 present A=19 / B=19 (small n by nature).


## 2. Machine-vs-expert severity (three references)

| Reference | n | exact % | within ±1 | weighted κ | Spearman ρ | mach−exp mean | M>E / M<E / = | high-sev precision |
|---|---|---|---|---|---|---|---|---|
| Expert A alone | 191 | 0.5183 | 0.9162 | 0.1848 | 0.3519 | 0.4660 | 84 / 8 / 99 | 0.3333 (7/21) |
| Expert B alone | 200 | 0.6650 | 0.9300 | 0.3076 | 0.4694 | 0.3950 | 66 / 1 / 133 | 0.3077 (8/26) |
| Concordant subset (pseudo-ref) | 145 | 0.6483 | 0.9379 | 0.0689 | 0.2329 | 0.4138 | 51 / 0 / 94 | 0.0909 (1/11) |

_Concordant subset is a STRICTER PSEUDO-REFERENCE (A and B independently agree on level), NOT an adjudicated gold standard._


## Severity mapping table used

Shared scale: intact < mild < moderate < severe < critical (0..4)

| raw value (substring) | level |
|---|---|
| `intact` | intact (0) |
| `negligible` | intact (0) |
| `none` | intact (0) |
| `保存完好` | intact (0) |
| `完好` | intact (0) |
| `完整` | intact (0) |
| `mild` | mild (1) |
| `轻微` | mild (1) |
| `轻微损伤` | mild (1) |
| `moderate` | moderate (2) |
| `中度` | moderate (2) |
| `中度损伤` | moderate (2) |
| `中等` | moderate (2) |
| `severe` | severe (3) |
| `严重` | severe (3) |
| `严重损伤` | severe (3) |
| `critical` | critical (4) |
| `完全损毁` | critical (4) |
| `濒危` | critical (4) |

## Excluded fields (not guessed)

- **D1_label_fine_identity**: natural vocab vs machine controlled vocab; needs expert-vetted crosswalk.
- **D4_label_disease_type**: type semantics differ across vocabularies; only its 5-level severity proxy (via severity_label) is compared.
- **D5_label_spatial_fine**: too sparse / divergent vocab. Expert A: 188/200 = N/A (only 12 filled). Expert B uses 队伍区/仪仗区/云气区/N/A. No shared scale -> EXCLUDED, not guessed.
- **P1-P4,R1,CY_secondary/tertiary**: free / natural vocabulary, not directly comparable; excluded.

## Integrity flags

- Unmapped severity values (two-expert): 0 (none)
- Unmapped machine severity: 0 (none)
- Primary-class harmonized records (B 人物类→神祇人物类): ['R0118', 'R0119']
