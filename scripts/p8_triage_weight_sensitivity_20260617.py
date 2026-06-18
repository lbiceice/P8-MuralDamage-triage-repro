#!/usr/bin/env python3
"""P8 — triage-weight sensitivity analysis.

The review-priority queue is built from the heuristic formula
    review_priority = area_pct * w(severity)
with nominal severity weights
    w = {intact:0, mild:0.02, moderate:0.05, severe:0.08, critical:0.10}.

Reviewers ask: is the queue RANKING robust to the (admittedly arbitrary)
absolute weight values?  We answer empirically: perturb each of the five
weights by an INDEPENDENT uniform random factor in +/-50%, recompute the
priority, re-rank, and compare the perturbed rank order to the nominal rank
order via Kendall's tau-b (which handles the many ties).  100 replicates,
FIXED seed = 20260617 (numpy default_rng, no Math.random nondeterminism).

We also report TOP-100 set stability: of the nominal top-100 patches, what
fraction remain in the perturbed top-100.

Integrity note: the result is reported AS COMPUTED, favorable or not.
"""
import json
import os
import numpy as np
import pandas as pd
from scipy.stats import kendalltau

REPO = os.path.expanduser(os.environ.get(
    "YONGLE_DATA_ROOT",
    "external_data/YongleAI_SciData_repository_upload_20260414",
))
MANIFEST = f"{REPO}/metadata/step4_manifest.csv"
OUT = os.path.expanduser(os.environ.get(
    "P8_TRIAGE_OUT",
    "results/p8_triage_weight_sensitivity_20260617.json",
))
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)

SEED = 20260617
N_REP = 100
TOPK = 100
PERTURB = 0.50  # +/-50%

# nominal severity weights (the heuristic under test), in level order
SEV_ORDER = ["intact", "mild", "moderate", "severe", "critical"]
W_NOMINAL = np.array([0.00, 0.02, 0.05, 0.08, 0.10])


def main():
    df = pd.read_csv(MANIFEST, dtype=str, keep_default_na=False)
    n = len(df)
    area = pd.to_numeric(df.area_pct, errors="coerce").to_numpy(dtype=float)
    sev = df.severity.to_numpy()
    released_rp = pd.to_numeric(df.review_priority, errors="coerce").to_numpy(dtype=float)

    # map severity string -> index into the weight vector
    sev_idx = np.array([SEV_ORDER.index(s) for s in sev], dtype=int)

    # ---- reproduce nominal review_priority from the documented formula ----
    nominal_rp = area * W_NOMINAL[sev_idx]
    max_diff = float(np.nanmax(np.abs(nominal_rp - released_rp)))
    assert max_diff < 1e-6, f"formula does not reproduce released queue (diff={max_diff})"

    # nominal top-K set (higher priority = more urgent). Ties at the K-th
    # boundary: take the K largest by stable argsort.
    nominal_order = np.argsort(-nominal_rp, kind="stable")
    nominal_topk = set(nominal_order[:TOPK].tolist())

    rng = np.random.default_rng(SEED)

    taus = np.empty(N_REP)
    topk_retention = np.empty(N_REP)

    for r in range(N_REP):
        # independent uniform perturbation factor in [1-PERTURB, 1+PERTURB]
        factors = rng.uniform(1.0 - PERTURB, 1.0 + PERTURB, size=5)
        w_pert = W_NOMINAL * factors
        # intact stays exactly 0 (0 * factor = 0); this is intended -- a
        # patch with no damage carries no triage priority under any weighting.
        pert_rp = area * w_pert[sev_idx]

        # Kendall tau-b between nominal and perturbed priority (ties handled)
        tau, _ = kendalltau(nominal_rp, pert_rp)
        taus[r] = tau

        pert_order = np.argsort(-pert_rp, kind="stable")
        pert_topk = set(pert_order[:TOPK].tolist())
        topk_retention[r] = len(nominal_topk & pert_topk) / TOPK

    result = {
        "analysis": "P8 triage-weight sensitivity (Kendall tau-b + top-K stability)",
        "data_source": MANIFEST,
        "n_patches": int(n),
        "formula": "review_priority = area_pct * w(severity)",
        "nominal_weights": {k: float(v) for k, v in zip(SEV_ORDER, W_NOMINAL)},
        "perturbation": f"independent uniform +/-{int(PERTURB*100)}% per weight",
        "seed": SEED,
        "n_replicates": N_REP,
        "formula_reproduces_released_queue": True,
        "formula_max_abs_diff_vs_released": max_diff,
        "severity_counts": {k: int((sev == k).sum()) for k in SEV_ORDER},
        "kendall_tau_b": {
            "mean": float(np.mean(taus)),
            "std": float(np.std(taus, ddof=1)),
            "min": float(np.min(taus)),
            "max": float(np.max(taus)),
            "p2_5": float(np.percentile(taus, 2.5)),
            "p97_5": float(np.percentile(taus, 97.5)),
            "median": float(np.median(taus)),
        },
        "top100_retention": {
            "mean": float(np.mean(topk_retention)),
            "min": float(np.min(topk_retention)),
            "max": float(np.max(topk_retention)),
            "p2_5": float(np.percentile(topk_retention, 2.5)),
            "p97_5": float(np.percentile(topk_retention, 97.5)),
            "k": TOPK,
        },
        "interpretation_threshold": "tau_b mean > 0.8 => queue robust to weight choice",
        "robust": bool(np.mean(taus) > 0.8),
    }

    with open(OUT, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    t = result["kendall_tau_b"]
    k = result["top100_retention"]
    print(f"n = {n} patches | {N_REP} replicates | seed {SEED}")
    print(f"Kendall tau-b: mean={t['mean']:.4f} "
          f"[95% empirical {t['p2_5']:.4f}, {t['p97_5']:.4f}] "
          f"min={t['min']:.4f}")
    print(f"Top-{TOPK} retention: mean={k['mean']:.4f} "
          f"[{k['p2_5']:.4f}, {k['p97_5']:.4f}] min={k['min']:.4f}")
    print(f"ROBUST (mean tau_b > 0.8): {result['robust']}")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
