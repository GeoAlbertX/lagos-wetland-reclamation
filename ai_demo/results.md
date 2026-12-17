# AI demo: CNN vs Random Forest on Sentinel-2 patches (Lagos, 2025)

267 training pins, stratified 5-fold cross-validation (seed 42); Sentinel-2 dry-season composite Nov 2024 - Mar 2025, 15 x 15 patches at 10 m, 9 bands.

| model | overall accuracy | kappa | macro F1 | F1 water | F1 wetland | F1 vegetation | F1 built-up | F1 sand/fill |
|---|---|---|---|---|---|---|---|---|
| RF-pixel | 80.9% | 0.76 | 0.80 | 0.92 | 0.65 | 0.83 | 0.82 | 0.78 |
| RF-patch | 82.0% | 0.77 | 0.81 | 0.94 | 0.67 | 0.82 | 0.84 | 0.80 |
| CNN | 81.3% | 0.76 | 0.81 | 0.91 | 0.62 | 0.81 | 0.89 | 0.83 |

Confusion matrix, RF-pixel (rows = label, columns = prediction: water, wetland, vegetation, built-up, sand/fill)
```
   51     5     0     0     0
    4    30    14     1     1
    0     8    71     0     3
    0     0     2    33     7
    0     0     2     4    31
```

Confusion matrix, RF-patch (rows = label, columns = prediction: water, wetland, vegetation, built-up, sand/fill)
```
   53     3     0     0     0
    4    30    16     0     0
    0     6    71     2     3
    0     1     1    35     5
    0     0     3     4    30
```

Confusion matrix, CNN (rows = label, columns = prediction: water, wetland, vegetation, built-up, sand/fill)
```
   51     5     0     0     0
    4    31    14     0     1
    0    13    67     0     2
    1     1     0    38     2
    0     0     2     5    30
```

## What this shows
- All three models reach about **81-82 % overall accuracy**. With 267 pins the uncertainty is about +/- 2.4 points, so **none of them is clearly better overall**.
- The CNN, which looks at the 150 m neighbourhood, is **better on built-up (F1 0.89 vs 0.82) and sand/fill (0.83 vs 0.78)**. Texture and shape help with these classes.
- It is **worse on wetland (0.62)**. Wetland vs vegetation remains the main confusion for every model, as in the Earth Engine maps and the preprint.
- Next steps would be more wetland pins and adding Sentinel-1 radar as an input. A deep model needs more labels than a Random Forest.

## Statistical tests (267 pins)

### 1. Repeated cross-validation (10 x stratified 5-fold)

| model | mean accuracy | range over repeats | 95 % interval of the mean |
|---|---|---|---|
| RF-pixel | 79.6% | 77.9% - 80.9% | 79.0% - 80.1% |
| RF-patch | 83.5% | 81.6% - 84.6% | 82.8% - 84.2% |
| CNN | 83.1% | 80.9% - 85.4% | 82.1% - 84.1% |

Corrected resampled t-test (Nadeau & Bengio 2003) on the 50 fold accuracies:

- CNN - RF-pixel: mean difference +3.6 points, t = 1.23, p = 0.22
- CNN - RF-patch: mean difference -0.4 points, t = -0.12, p = 0.91

### 2. McNemar's exact test (same pins, paired)

| comparison | only A right | only B right | p (median over repeats) | repeats with p < 0.05 |
|---|---|---|---|---|
| CNN (A) vs RF-pixel (B) | 24 | 14 | 0.22 | 3 of 10 |
| CNN (A) vs RF-patch (B) | 14 | 16 | 0.86 | 0 of 10 |
| RF-patch (A) vs RF-pixel (B) | 25 | 14 | 0.08 | 3 of 10 |

### 3. Spatial cross-validation (114 blocks of ~5.5 km, test pins never in the same block as training pins)

| model | accuracy (spatial CV) | accuracy (random CV, mean) | drop |
|---|---|---|---|
| RF-pixel | 78.3% | 79.6% | -1.3 points |
| RF-patch | 81.6% | 83.5% | -1.8 points |
| CNN | 81.3% | 83.1% | -1.8 points |

McNemar, spatial CV: CNN vs RF-patch p = 1.00; CNN vs RF-pixel p = 0.29

### What the tests show
- Averaged over 10 repeats, the **CNN (83.1 %) and Random Forest with patch statistics (83.5 %) are equal** (p = 0.91). Both are about 3.5-4 points better than a Random Forest on the single centre pixel (79.6 %). That gain comes from **neighbourhood (texture) information**, not from deep learning as such, and with 267 pins it is not yet significant (p = 0.22 and 0.08).
- **Spatial cross-validation** lowers every model by only 1-2 points, so nearby pins inflate the scores only a little.
- To detect differences of 3-4 points with confidence, roughly 500+ labelled points would be needed.
