#!/usr/bin/env python3
"""Regenerate P8 Fig_PD1/PD2 with English legend+title for submission figures.

Reads step4_manifest.csv (read-only) from the released dataset. Set
YONGLE_DATA_ROOT to the downloaded Zenodo package root. Output defaults
to figures/ in this repository.
"""
import os, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap, BoundaryNorm

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

ANN = os.path.expanduser(os.environ.get(
    "YONGLE_DATA_ROOT",
    "external_data/YongleAI_SciData_repository_upload_20260414",
))
OUT = os.path.expanduser(os.environ.get("P8_OUTPUT_DIR", "figures"))
os.makedirs(OUT, exist_ok=True)
man = pd.read_csv(os.path.join(ANN, "metadata/step4_manifest.csv"), dtype=str, keep_default_na=False)
man["row"] = pd.to_numeric(man["row"], errors="coerce")
man["col"] = pd.to_numeric(man["col"], errors="coerce")

sources = sorted(man.source_stem.unique())
SEV = {"完好": 0, "轻微": 1, "中度": 2, "严重": 3, "濒危": 4}
SEV_EN = ["Intact", "Minor", "Moderate", "Severe", "Critical"]
sev_colors = ["#e8e8e8", "#f6d96b", "#e8943a", "#c0392b", "#6b1f1f"]
cmap = ListedColormap(sev_colors); norm = BoundaryNorm([-0.5,0.5,1.5,2.5,3.5,4.5], cmap.N)

def grid(df, valuemap, col):
    R = int(man.row.max()) + 1
    C = int(df.col.max()) + 1
    g = np.full((R, C), np.nan)
    for _, r in df.iterrows():
        if pd.notna(r.row) and pd.notna(r.col):
            v = valuemap.get(r[col], np.nan) if isinstance(valuemap, dict) else valuemap(r[col])
            g[int(r.row), int(r.col)] = v
    return g

# ---- Fig_PD1: severity spatial heatmap ----
fig, axes = plt.subplots(len(sources), 1, figsize=(11, 2.2*len(sources)), constrained_layout=True)
for ax, s in zip(np.atleast_1d(axes), sources):
    sub = man[man.source_stem == s]
    g = grid(sub, SEV, "severity_cn")
    im = ax.imshow(g, aspect="auto", cmap=cmap, norm=norm, interpolation="nearest")
    ax.set_title(f"{s}  (n={len(sub)} patches, {int(sub.row.max())+1} x {int(sub.col.max())+1} grid)",
                 fontsize=9, loc="left")
    ax.set_xticks([]); ax.set_yticks([])
cbar = fig.colorbar(im, ax=np.atleast_1d(axes).tolist(), ticks=[0,1,2,3,4], shrink=0.6)
cbar.ax.set_yticklabels(SEV_EN, fontsize=8)
fig.suptitle("Fig. PD1. Full-grid spatial distribution of candidate damage severity across five Yongle Palace source regions", fontsize=10)
fig.savefig(os.path.join(OUT, "Fig_PD1.png"), dpi=180, bbox_inches="tight")
plt.close(fig)

# ---- Fig_PD2: dominant paint-layer (P1) pathology spatial map ----
P1cats = [c for c in man.P1.value_counts().index if c not in ("完好", "")][:6]
p1map = {c: i+1 for i, c in enumerate(P1cats)}; p1map["完好"] = 0
P1_EN = {
    "完好": "Intact",
    "龟裂": "Craquelure",
    "起甲": "Flaking",
    "变色": "Discoloration",
    "褪色": "Fading",
    "脱落": "Loss/detachment",
    "空鼓": "Hollowing",
}
pcolors = ["#e8e8e8","#4e79a7","#f28e2b","#59a14f","#b07aa1","#9c755f","#e15759"][:len(P1cats)+1]
pcmap = ListedColormap(pcolors); pnorm = BoundaryNorm([i-0.5 for i in range(len(P1cats)+2)], pcmap.N)
fig, axes = plt.subplots(len(sources), 1, figsize=(11, 2.2*len(sources)), constrained_layout=True)
for ax, s in zip(np.atleast_1d(axes), sources):
    sub = man[man.source_stem == s]
    g = grid(sub, p1map, "P1")
    im = ax.imshow(g, aspect="auto", cmap=pcmap, norm=pnorm, interpolation="nearest")
    ax.set_title(f"{s}", fontsize=9, loc="left"); ax.set_xticks([]); ax.set_yticks([])
cbar = fig.colorbar(im, ax=np.atleast_1d(axes).tolist(), ticks=list(range(len(P1cats)+1)), shrink=0.6)
cbar.ax.set_yticklabels([P1_EN.get("完好", "Intact")] + [P1_EN.get(c, c) for c in P1cats], fontsize=8)
fig.suptitle("Fig. PD2. Full-grid spatial distribution of dominant paint-layer (P1) damage type across five source regions", fontsize=10)
fig.savefig(os.path.join(OUT, "Fig_PD2.png"), dpi=180, bbox_inches="tight")
plt.close(fig)

print("wrote", OUT, "/Fig_PD1.png + Fig_PD2.png")
print("P1 categories:", list(P1cats))
