"""Statistical tests for the CNN vs Random Forest comparison (ai_demo/cnn_vs_rf.py).

1. Repeated stratified 5-fold CV (10 repeats): mean and 95 % interval of accuracy for each model,
   and the corrected resampled t-test (Nadeau & Bengio 2003) for CNN vs each RF.
2. McNemar's exact test on the pooled predictions of each repeat (paired: same pins).
3. Spatial CV: pins grouped into ~5.5 km blocks (0.05 deg), StratifiedGroupKFold, so test pins
   are never next to training pins.

  python ai_demo/stats_tests.py ai_demo/data/lagos_s2_patches.csv [repeats]
Appends to ai_demo/results.md.
"""
import math
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

sys.path.insert(0, str(Path(__file__).parent))
import cnn_vs_rf as base  # noqa: E402

MODELS = ("RF-pixel", "RF-patch", "CNN")


def run_cv(X, y, splits, seed):
    c = X.shape[-1] // 2
    pred = {k: np.zeros_like(y) for k in MODELS}
    fold_acc = {k: [] for k in MODELS}
    for tr, te in splits:
        rf = RandomForestClassifier(n_estimators=300, random_state=seed, n_jobs=-1)
        pred["RF-pixel"][te] = rf.fit(X[tr][:, :, c, c], y[tr]).predict(X[te][:, :, c, c])
        rf2 = RandomForestClassifier(n_estimators=300, random_state=seed, n_jobs=-1)
        pred["RF-patch"][te] = rf2.fit(base.patch_stats(X[tr]), y[tr]).predict(base.patch_stats(X[te]))
        base.torch.manual_seed(seed)
        np.random.seed(seed)
        pred["CNN"][te] = base.train_cnn(X[tr], y[tr], X[te])
        for k in MODELS:
            fold_acc[k].append(np.mean(pred[k][te] == y[te]))
    return pred, fold_acc


def mcnemar_exact(y, a, b):
    """b01 = A right & B wrong, b10 = A wrong & B right; two-sided exact binomial p."""
    ra, rb = a == y, b == y
    n01, n10 = int(np.sum(ra & ~rb)), int(np.sum(~ra & rb))
    n, k = n01 + n10, min(n01, n10)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    return n01, n10, p


def corrected_t(diffs, n_train, n_test):
    """Nadeau & Bengio corrected resampled t-test; returns t and two-sided p (t distribution)."""
    d = np.asarray(diffs)
    J = len(d)
    var = d.var(ddof=1)
    t = d.mean() / math.sqrt((1 / J + n_test / n_train) * var) if var > 0 else 0.0
    from scipy import stats
    return t, 2 * stats.t.sf(abs(t), J - 1)


def main():
    X, y, ll = base.load(sys.argv[1])
    R = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    out = ["", f"## Statistical tests ({len(y)} pins)", ""]

    accs = {k: [] for k in MODELS}
    folds = {k: [] for k in MODELS}
    mcn = {("CNN", "RF-pixel"): [], ("CNN", "RF-patch"): [], ("RF-patch", "RF-pixel"): []}
    for r in range(R):
        seed = 100 + r
        splits = list(StratifiedKFold(5, shuffle=True, random_state=seed).split(X, y))
        pred, fa = run_cv(X, y, splits, seed)
        for k in MODELS:
            accs[k].append(np.mean(pred[k] == y))
            folds[k] += fa[k]
        for (a, b) in mcn:
            mcn[(a, b)].append(mcnemar_exact(y, pred[a], pred[b]))
        print(f"repeat {r + 1}/{R}: " + ", ".join(f"{k} {accs[k][-1]:.3f}" for k in MODELS), flush=True)

    out += [f"### 1. Repeated cross-validation ({R} x stratified 5-fold)", "",
            "| model | mean accuracy | range over repeats | 95 % interval of the mean |", "|---|---|---|---|"]
    for k in MODELS:
        a = np.array(accs[k])
        se = a.std(ddof=1) / math.sqrt(len(a))
        out.append(f"| {k} | {a.mean():.1%} | {a.min():.1%} - {a.max():.1%} | {a.mean() - 1.96 * se:.1%} - {a.mean() + 1.96 * se:.1%} |")
    n_te = len(y) / 5
    out += ["", f"Corrected resampled t-test (Nadeau & Bengio 2003) on the {len(folds["CNN"])} fold accuracies:", ""]
    for a, b in (("CNN", "RF-pixel"), ("CNN", "RF-patch")):
        d = np.array(folds[a]) - np.array(folds[b])
        t, p = corrected_t(d, len(y) - n_te, n_te)
        out.append(f"- {a} - {b}: mean difference {100 * d.mean():+.1f} points, t = {t:.2f}, p = {p:.2f}")

    out += ["", "### 2. McNemar's exact test (same pins, paired)", "",
            "| comparison | only A right | only B right | p (median over repeats) | repeats with p < 0.05 |",
            "|---|---|---|---|---|"]
    for (a, b), v in mcn.items():
        n01 = np.median([x[0] for x in v])
        n10 = np.median([x[1] for x in v])
        ps = [x[2] for x in v]
        out.append(f"| {a} (A) vs {b} (B) | {n01:.0f} | {n10:.0f} | {np.median(ps):.2f} | {sum(p < 0.05 for p in ps)} of {len(ps)} |")

    blocks = (np.floor(ll["lon"].to_numpy() / 0.05).astype(int) * 1000
              + np.floor(ll["lat"].to_numpy() / 0.05).astype(int))
    sgkf = StratifiedGroupKFold(5, shuffle=True, random_state=42)
    pred, _ = run_cv(X, y, list(sgkf.split(X, y, blocks)), 42)
    out += ["", f"### 3. Spatial cross-validation ({len(np.unique(blocks))} blocks of ~5.5 km, "
            "test pins never in the same block as training pins)", "",
            "| model | accuracy (spatial CV) | accuracy (random CV, mean) | drop |", "|---|---|---|---|"]
    for k in MODELS:
        s, r_ = np.mean(pred[k] == y), np.mean(accs[k])
        out.append(f"| {k} | {s:.1%} | {r_:.1%} | {100 * (s - r_):+.1f} points |")
    _, _, p1 = mcnemar_exact(y, pred["CNN"], pred["RF-patch"])
    _, _, p2 = mcnemar_exact(y, pred["CNN"], pred["RF-pixel"])
    out.append(f"\nMcNemar, spatial CV: CNN vs RF-patch p = {p1:.2f}; CNN vs RF-pixel p = {p2:.2f}")

    text = "\n".join(out) + "\n"
    with open(Path(__file__).parent / "results.md", "a", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
