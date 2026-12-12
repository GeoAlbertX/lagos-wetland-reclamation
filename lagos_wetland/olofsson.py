"""Stratified area estimation with confidence intervals (Olofsson et al. 2014).

Olofsson, P. et al. (2014). Good practices for estimating area and assessing
accuracy of land change. Remote Sensing of Environment 148: 42-57.
"""
import numpy as np


def stratified_area(strata, indicator, strata_areas, z=1.96):
    """Estimate the area of a reference class from a stratified random sample.

    Parameters
    ----------
    strata : array-like of stratum ids, one per sample point
    indicator : array-like of 0/1, 1 where the reference label belongs to the class
    strata_areas : dict {stratum id: mapped area of the stratum (km²)}
    z : z-score for the confidence interval (1.96 = 95 %)

    Returns
    -------
    (estimate_km2, ci_half_width_km2)
    """
    strata = np.asarray(strata)
    y = np.asarray(indicator, dtype=float)
    total, var = 0.0, 0.0
    for h, a_h in strata_areas.items():
        y_h = y[strata == h]
        n_h = len(y_h)
        if n_h == 0:
            continue
        p = y_h.mean()
        total += a_h * p
        if n_h > 1:
            var += a_h ** 2 * p * (1 - p) / (n_h - 1)
    return total, z * np.sqrt(var)
