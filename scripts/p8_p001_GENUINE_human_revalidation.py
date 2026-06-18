#!/usr/bin/env python3
"""P8 §5.6 + P001 partial validation — RECOMPUTED against the GENUINE human
expert-B labels (NOT the Qwen-contaminated master_review_200ok.csv).

Why: master_review_200ok.csv was found to be Qwen3-VL-235B output (expert_b_model
field = qwen3-vl-235b-a22b-thinking; hsgf_D1-D5 == raw_model_responses parsed
labels 200/200). The genuine 王兆龙 hand-filled labels are in the PUBLISHED Zenodo
package human_review_control/expert_b_raw_records_20260522.csv (uses the expert's
own natural vocabulary: CY_primary_class, D1_label, D5_label '队伍区/仪仗区/...',
severity_label, etc.).

Cleanly comparable machine-vs-human dimensions (no crosswalk needed):
  - severity (ordinal: negligible/mild/moderate/severe == machine intact/mild/
    moderate/severe/critical)            -> P8 §5.6
  - D2 / D3 applicability (present vs none/N/A)  -> P001 partial
NOT comparable (expert natural vocab != machine controlled vocab; crosswalk):
  - D1 fine identity, D4 disease-type, D5 spatial fine  -> deliberately not computed.

No value hand-edited. Reports OLD (contaminated) vs NEW (genuine) side by side.
"""
import os, json
import numpy as np, pandas as pd
from collections import Counter

REPO = os.path.expanduser(os.environ.get(
    "YONGLE_DATA_ROOT",
    "external_data/YongleAI_SciData_repository_upload_20260414",
))
HRC = f"{REPO}/human_review_control"
OUT = os.path.expanduser(os.environ.get(
    "P8_GENUINE_REVALIDATION_OUT",
    "results/p8_p001_GENUINE_human_revalidation.json",
))
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)

# ---- genuine human expert B ----
H = pd.read_csv(f"{HRC}/expert_b_raw_records_20260522.csv", dtype=str, keep_default_na=False)
MAP = pd.read_csv(f"{HRC}/review_id_to_patch_id_20260524.csv", dtype=str, keep_default_na=False)
S4 = pd.read_csv(f"{REPO}/metadata/step4_manifest.csv", dtype=str, keep_default_na=False)
rid2p4 = dict(zip(MAP.review_id, MAP.patch_id_step4))
p4_sev = dict(zip(S4.patch_id, (S4.severity_cn if "severity_cn" in S4.columns else S4.severity)))

SEV = {"完好":0,"intact":0,"negligible":0,"轻微":1,"mild":1,"中度":2,"中等":2,"moderate":2,
       "严重":3,"severe":3,"濒危":4,"critical":4}
def sev_level(s):
    s = str(s).strip()
    for k,v in SEV.items():
        if k in s: return v
    return np.nan

def weighted_kappa(a,b,k=5,weight="linear"):
    a=np.asarray(a); b=np.asarray(b); O=np.zeros((k,k))
    for x,y in zip(a,b): O[int(x),int(y)]+=1
    n=O.sum()
    if n==0: return float("nan")
    r=O.sum(1); c=O.sum(0); E=np.outer(r,c)/n
    W=np.array([[abs(i-j) if weight=="linear" else (i-j)**2 for j in range(k)] for i in range(k)])
    den=(W*E).sum()
    return 1-(W*O).sum()/den if den>0 else float("nan")

def cohen_kappa_bin(a,b):
    a=np.asarray(a); b=np.asarray(b); n=len(a)
    if n==0: return float("nan")
    po=(a==b).mean()
    cats=set(a)|set(b)
    pe=sum(((a==c).mean())*((b==c).mean()) for c in cats)
    return (po-pe)/(1-pe) if pe<1 else float("nan")

# ---- build aligned arrays (machine candidate severity vs genuine human severity) ----
rows=[]
for _,r in H.iterrows():
    rid=r.review_id
    if str(r.get("unusable_flag","")).upper()=="TRUE": continue
    p4=rid2p4.get(rid); msev=p4_sev.get(p4,"")
    rows.append(dict(review_id=rid,
        mach=sev_level(msev), hum=sev_level(r.get("severity_label","")),
        hD2=str(r.get("D2_label","")).strip(), hD3=str(r.get("D3_label","")).strip()))
df=pd.DataFrame(rows)

# ===== P8 §5.6 severity: machine candidate vs GENUINE human =====
sv=df.dropna(subset=["mach","hum"])
a=sv.mach.astype(int).values; b=sv.hum.astype(int).values; n=len(sv)
sev_res=dict(
    n_usable_paired=int(n),
    machine_severity_dist=dict(Counter(a.tolist())),
    human_severity_dist=dict(Counter(b.tolist())),
    exact_agreement=round(float((a==b).mean()),4),
    within_1_level_agreement=round(float((np.abs(a-b)<=1).mean()),4),
    linear_weighted_kappa=round(float(weighted_kappa(a,b,weight="linear")),4),
    spearman_rho=round(float(pd.Series(a).corr(pd.Series(b),method="spearman")),4),
    directional_bias=dict(machine_higher=int((a-b>0).sum()),machine_lower=int((a-b<0).sum()),
        equal=int((a-b==0).sum()),mean_machine_minus_human=round(float((a-b).mean()),4)),
    machine_high_severity=dict(
        machine_severe_or_critical_n=int((a>=3).sum()),
        of_which_human_also_severe_plus=int(((a>=3)&(b>=3)).sum()),
        precision=round(float(((a>=3)&(b>=3)).sum()/max((a>=3).sum(),1)),4) if (a>=3).sum() else None),
)

# ===== P001 D2/D3 applicability: machine present vs GENUINE human present =====
CON=pd.read_csv(f"{REPO}/annotations/consensus_labels_s3.csv",dtype=str,keep_default_na=False).set_index("patch_id")
def applic(v):
    v=str(v).strip()
    return 0 if v in ("","N/A","无","none","NA") else 1
appl_res={}
for dim,hcol in [("D2","hD2"),("D3","hD3")]:
    pairs=[]
    for _,r in df.iterrows():
        p3=MAP.set_index("review_id").loc[r.review_id,"patch_id_step3"] if r.review_id in MAP.review_id.values else None
        if p3 is None or p3 not in CON.index: continue
        mv=CON.loc[p3,dim] if dim in CON.columns else ""
        pairs.append((applic(mv), applic(r[hcol])))
    if pairs:
        ma=np.array([p[0] for p in pairs]); ha=np.array([p[1] for p in pairs])
        appl_res[dim]=dict(n=len(pairs),exact_agreement=round(float((ma==ha).mean()),4),
            cohen_kappa_applicability=round(float(cohen_kappa_bin(ma,ha)),4),
            machine_present=int(ma.sum()),human_present=int(ha.sum()))

out=dict(
  note=("RECOMPUTED against GENUINE human expert-B (expert_b_raw_records, published "
        "Zenodo human_review_control). Replaces values computed from the Qwen-"
        "contaminated master_review_200ok.csv. Only severity + D2/D3 applicability "
        "are cleanly comparable (shared scale/binary); D1/D4-type/D5 fine labels use "
        "the expert's natural vocabulary and are NOT compared (crosswalk needed)."),
  genuine_source="human_review_control/expert_b_raw_records_20260522.csv",
  P8_severity_machine_vs_genuine_human=sev_res,
  P001_D2_D3_applicability_machine_vs_genuine_human=appl_res,
  CONTAMINATED_old_values_for_reference=dict(
    P8_severity="(from p8_expert_severity_validation.json, used Qwen master): "
                "exact 0.665, within1 0.955, weighted_kappa 0.365, rho 0.483, "
                "machine_high_precision 0.1538",
    P001_partial="(from p001_expert_partial_validation.json, used Qwen master): "
                 "D5 exact 0.605/kappa 0.4325; D4 exact 0.33/wk 0.1879; "
                 "D2 applic 0.785/k 0.4755; D3 0.655/k 0.1492"),
)
json.dump(out,open(OUT,"w"),ensure_ascii=False,indent=2)
print(json.dumps(out,ensure_ascii=False,indent=2))
print("wrote",OUT)
