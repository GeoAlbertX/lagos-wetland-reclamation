"""AI demo: a small convolutional neural network (CNN) vs Random Forest on Sentinel-2 patches.

Input: lagos_s2_patches.csv exported by gee_export_s2_patches.js (one row per training pin;
each band column holds a 15 x 15 patch of the Sentinel-2 dry-season composite, 10 m).

Comparison (same pins, same folds, stratified 5-fold cross-validation, seed 42):
  * RF-pixel : Random Forest (300 trees) on the 9 values of the centre pixel
               (what a pixel classifier such as the Earth Engine map sees)
  * RF-patch : Random Forest on per-band mean and standard deviation of the patch
               (gives RF the same neighbourhood information as the CNN)
  * CNN      : 3 convolutional layers, trained on the 9 x 15 x 15 patch with
               flip/rotation augmentation

  python ai_demo/cnn_vs_rf.py path/to/lagos_s2_patches.csv
Outputs: ai_demo/results.md, ai_demo/figures/*.png
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, cohen_kappa_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold

HERE = Path(__file__).parent
BANDS = ["blue", "green", "red", "nir", "swir1", "swir2", "NDVI", "MNDWI", "NDBI"]
NAMES = ["water", "wetland", "vegetation", "built-up", "sand/fill"]
SEED = 42
torch.manual_seed(SEED)
np.random.seed(SEED)


def load(path):
    df = pd.read_csv(path)
    X = np.stack([np.stack([np.array(json.loads(v), dtype="float32") for v in df[b]]) for b in BANDS], axis=1)
    y = df["class"].astype(int).to_numpy()
    keep = np.isfinite(X).all(axis=(1, 2, 3)) & (np.abs(X).sum(axis=(1, 2, 3)) > 0)
    return X[keep], y[keep], df.loc[keep, ["lon", "lat"]].reset_index(drop=True)


class SmallCNN(nn.Module):
    def __init__(self, nb, nc):
        super().__init__()
        self.f = nn.Sequential(
            nn.Conv2d(nb, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
            nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(64, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
            nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.3), nn.Linear(64, nc))

    def forward(self, x):
        return self.f(x)


def augment(x):
    k = np.random.randint(4)
    x = torch.rot90(x, k, dims=(2, 3))
    if np.random.rand() < 0.5:
        x = torch.flip(x, dims=(3,))
    return x


def train_cnn(Xtr, ytr, Xte, epochs=int(__import__("os").environ.get("EPOCHS", 80))):
    mu = Xtr.mean(axis=(0, 2, 3), keepdims=True)
    sd = Xtr.std(axis=(0, 2, 3), keepdims=True) + 1e-6
    xt = torch.tensor((Xtr - mu) / sd)
    yt = torch.tensor(ytr)
    xe = torch.tensor((Xte - mu) / sd)
    m = SmallCNN(Xtr.shape[1], len(NAMES))
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, weight_decay=1e-3)
    w = torch.tensor(len(ytr) / (len(NAMES) * np.maximum(np.bincount(ytr, minlength=len(NAMES)), 1)),
                     dtype=torch.float32)
    loss_fn = nn.CrossEntropyLoss(weight=w)
    for _ in range(epochs):
        m.train()
        perm = torch.randperm(len(xt))
        for i in range(0, len(xt), 32):
            idx = perm[i:i + 32]
            opt.zero_grad()
            loss = loss_fn(m(augment(xt[idx])), yt[idx])
            loss.backward()
            opt.step()
    m.eval()
    with torch.no_grad():  # test-time augmentation: average the 4 rotations
        p = sum(torch.softmax(m(torch.rot90(xe, k, dims=(2, 3))), 1) for k in range(4))
    return p.argmax(1).numpy()


def patch_stats(X):
    return np.concatenate([X.mean(axis=(2, 3)), X.std(axis=(2, 3))], axis=1)


def main():
    X, y, _ = load(sys.argv[1])
    c = X.shape[-1] // 2
    print(f"{len(y)} pins; per class: " + ", ".join(f"{NAMES[k]} {n}" for k, n in enumerate(np.bincount(y))))
    preds = {k: np.zeros_like(y) for k in ("RF-pixel", "RF-patch", "CNN")}
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    for fold, (tr, te) in enumerate(skf.split(X, y), 1):
        rf = RandomForestClassifier(n_estimators=300, random_state=SEED, n_jobs=-1)
        preds["RF-pixel"][te] = rf.fit(X[tr][:, :, c, c], y[tr]).predict(X[te][:, :, c, c])
        rf2 = RandomForestClassifier(n_estimators=300, random_state=SEED, n_jobs=-1)
        preds["RF-patch"][te] = rf2.fit(patch_stats(X[tr]), y[tr]).predict(patch_stats(X[te]))
        preds["CNN"][te] = train_cnn(X[tr], y[tr], X[te])
        print(f"fold {fold}: " + ", ".join(f"{k} {accuracy_score(y[te], v[te]):.3f}" for k, v in preds.items()))

    rows, cms = [], {}
    for k, p in preds.items():
        f1 = f1_score(y, p, average=None, labels=range(len(NAMES)))
        rows.append((k, accuracy_score(y, p), cohen_kappa_score(y, p), f1_score(y, p, average="macro"), f1))
        cms[k] = confusion_matrix(y, p, labels=range(len(NAMES)))
    out = ["# AI demo: CNN vs Random Forest on Sentinel-2 patches (Lagos, 2025)", "",
           f"{len(y)} training pins, stratified 5-fold cross-validation (seed {SEED}); "
           "Sentinel-2 dry-season composite Nov 2024 - Mar 2025, 15 x 15 patches at 10 m, 9 bands.", "",
           "| model | overall accuracy | kappa | macro F1 | " + " | ".join(f"F1 {n}" for n in NAMES) + " |",
           "|---|---|---|---|" + "---|" * len(NAMES)]
    for k, oa, ka, mf, f1 in rows:
        out.append(f"| {k} | {oa:.1%} | {ka:.2f} | {mf:.2f} | " + " | ".join(f"{v:.2f}" for v in f1) + " |")
    for k, cm in cms.items():
        out += ["", f"Confusion matrix, {k} (rows = label, columns = prediction: " + ", ".join(NAMES) + ")",
                "```", "\n".join(" ".join(f"{v:5d}" for v in r) for r in cm), "```"]
    (HERE / "results.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    (HERE / "figures").mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 3.6))
    xs = np.arange(len(NAMES))
    for i, (k, oa, ka, mf, f1) in enumerate(rows):
        ax.bar(xs + (i - 1) * 0.27, f1, width=0.27, label=f"{k} (OA {oa:.0%})")
    ax.set_xticks(xs, NAMES)
    ax.set_ylabel("F1 score")
    ax.set_ylim(0, 1.12)
    ax.set_title("Lagos land cover from Sentinel-2: CNN vs Random Forest (5-fold CV)")
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(HERE / "figures/cnn_vs_rf_f1.png", dpi=150)
    print("saved", HERE / "figures/cnn_vs_rf_f1.png")


if __name__ == "__main__":
    main()
