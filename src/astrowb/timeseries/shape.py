"""The shape of a folded light curve (plans/period.md PER-10): the Fourier decomposition of Simon & Lee 1981,

    y(φ) = A₀ + Σ_k A_k sin(2π k φ + φ_k),   R_k1 = A_k / A₁,   φ_k1 = φ_k − k φ₁ (mod 2π),

its order chosen by BIC, every parameter with its error propagated from the fit's covariance; the rise time (from
minimum to maximum light) and the skewness of the curve. Magnitudes: maximum light is the smallest value.
"""

import numpy as np

from ..core.citations import cites


def _design(phase, order):
    cols = [np.ones_like(phase)]
    for k in range(1, order + 1):
        cols += [np.sin(2 * np.pi * k * phase), np.cos(2 * np.pi * k * phase)]
    return np.column_stack(cols)


def decompose(phase, y, err=None, max_order=10, order=None):
    """{"order", "A0", "A" (k = 1 …), "phi" (radians), "R" {k: (R_k1, error)}, "phi_k1" {k: (value, error)},
    "coef", "cov", "rms"}."""
    phase, y = np.asarray(phase, float) % 1.0, np.asarray(y, float)
    w = np.ones_like(y) if err is None else 1 / np.asarray(err, float)
    best = None
    for k in [order] if order else range(1, max_order + 1):
        a = _design(phase, k) * w[:, None]
        coef, *_ = np.linalg.lstsq(a, y * w, rcond=None)
        r = y * w - a @ coef
        n = len(y)
        bic = n * np.log(np.mean(r * r)) + (2 * k + 1) * np.log(n)
        if best is None or bic < best[0]:
            best = (bic, k, coef, a, r)
    _bic, k, coef, a, r = best
    cov = np.linalg.inv(a.T @ a) * (r @ r / max(len(y) - len(coef), 1)) if err is None else np.linalg.inv(a.T @ a)
    s, c = coef[1::2], coef[2::2]  # sin and cos coefficients: A sin(x + φ) = A cos φ sin x + A sin φ cos x
    amp, phi = np.hypot(s, c), np.arctan2(c, s)
    # Jacobian of (A_k, φ_k) for all k with respect to the coefficients, for the propagation
    jac = np.zeros((2 * k, len(coef)))
    for i in range(k):
        jac[i, 1 + 2 * i], jac[i, 2 + 2 * i] = s[i] / amp[i], c[i] / amp[i]
        jac[k + i, 1 + 2 * i], jac[k + i, 2 + 2 * i] = -c[i] / amp[i] ** 2, s[i] / amp[i] ** 2
    v = jac @ cov @ jac.T
    out = {"order": k, "A0": float(coef[0]), "A": amp, "phi": phi, "R": {}, "phi_k1": {}, "coef": coef, "cov": cov,
           "rms": float(np.sqrt(np.mean((r / w) ** 2)))}  # fmt: skip
    for j in range(2, k + 1):
        i = j - 1
        ratio = amp[i] / amp[0]
        g = np.zeros(2 * k)
        g[i], g[0] = 1 / amp[0], -amp[i] / amp[0] ** 2
        out["R"][j] = (float(ratio), float(np.sqrt(g @ v @ g)))
        h = np.zeros(2 * k)
        h[k + i], h[k] = 1.0, -float(j)
        out["phi_k1"][j] = (float((phi[i] - j * phi[0]) % (2 * np.pi)), float(np.sqrt(h @ v @ h)))
    return out


def curve(d, phase):
    return _design(np.asarray(phase, float) % 1.0, d["order"]) @ d["coef"]


def rise_time(d, magnitudes=True, n=20000):
    """The phase interval from minimum to maximum light of the fitted curve (0 … 1)."""
    ph = np.arange(n) / n
    y = curve(d, ph)
    bright = y if not magnitudes else -y
    return float((ph[np.argmax(bright)] - ph[np.argmin(bright)]) % 1.0)


def skewness(d, magnitudes=True, n=20000):
    """The skewness of the fitted curve's values over phase (brightness made positive for magnitudes)."""
    y = curve(d, np.arange(n) / n)
    y = -y if magnitudes else y
    z = (y - y.mean()) / y.std()
    return float(np.mean(z**3))


# Jurcsik & Kovács 1996 (A&A 312, 111): the sample means of φ_k1 that fix the 2π choice (Sects. 3 and 4.1) and the
# interrelations of Table 6 as (parameter, constant, {parameter: coefficient}, σ); "A3" is A₃, "p31" is φ31.
_JK_MEAN = {2: 2.4, 3: 5.1, 4: 1.6, 5: 4.3, 6: 1.0}
_JK_TABLE6 = (
    ("A1", 0.540, {"A2": 1.054, "p21": 0.142, "A3": 0.568, "p31": -0.153}, 0.0101),
    ("A2", -0.436, {"A1": 0.690, "p21": -0.107, "p31": 0.122}, 0.0082),
    ("p21", -0.237, {"A1": 2.177, "A2": -2.939, "p31": 0.386, "p41": 0.263}, 0.0400),
    ("A3", 0.005, {"A1": 0.144, "A4": 0.821}, 0.0052),
    ("p31", 3.545, {"A1": -2.251, "A2": 3.327, "p21": 0.516, "p41": 0.333}, 0.0462),
    ("A4", 0.001, {"A3": 0.367, "A5": 0.666}, 0.0040),
    ("p41", -3.739, {"A3": 3.162, "p31": 0.535, "A4": -4.786, "p51": 0.617, "p61": -0.124}, 0.0441),
    ("A5", -0.002, {"A4": 0.388, "A6": 0.675}, 0.0020),
    ("p51", 2.646, {"A4": 6.420, "p41": 0.734, "A6": -8.287, "p61": 0.357}, 0.0496),
)


@cites("jurcsik1996")
def rrab_metallicity(d, period):
    """[Fe/H] of an RRab star from a V-band decomposition `d` and the period in days (Jurcsik & Kovács 1996).

    Eq. (3): [Fe/H] = −5.038 − 5.394 P + 1.345 φ31, with φ31 of the sine series V = A₀ + Σ A_i sin(iω(t − t₀) + φ_i)
    (their Sect. 3; Kovács & Zsoldos 1995 Eq. 1) — the series of `decompose` — and each φ_k1 taken as the value
    nearest the sample mean (⟨φ31⟩ = 5.1). Its error from Eqs. (4)–(5), the period's error left out as in the paper;
    the calibrating set's residual scatter is 0.13 dex (Sect. 3). The compatibility condition (Sect. 4.1): the
    deviation D_F = |F_obs − F_calc| / σ_F (Eq. 6) of each interrelation of Table 6, D_m = max D_F < 3; Table 6 needs
    the decomposition to order 6. The relation is for V light curves only: the band is the caller's to check.
    {"feh", "feh_err", "phi31", "dm", "valid", "reason"}, JSON floats."""
    if d["order"] < 3:
        return {"feh": None, "feh_err": None, "phi31": None, "dm": None, "valid": False,
                "reason": "the decomposition has fewer than 3 harmonics: no φ31"}  # fmt: skip
    k_max = min(d["order"], 6)
    f = {f"A{k}": float(d["A"][k - 1]) for k in range(1, k_max + 1)}
    for k in range(2, k_max + 1):
        v = float(d["phi"][k - 1] - k * d["phi"][0])
        f[f"p{k}1"] = v + 2 * np.pi * round((_JK_MEAN[k] - v) / (2 * np.pi))
    p, p31, e31 = float(period), f["p31"], float(d["phi_k1"][3][1])
    var = (1.809 * e31**2 + 2 * 0.00116 * p - 2 * 0.01753 * p31 - 2 * 0.00289 * p * p31
           + 0.08910 + 0.02529 * p**2 + 0.00374 * p31**2)  # fmt: skip
    out = {"feh": -5.038 - 5.394 * p + 1.345 * p31, "feh_err": float(np.sqrt(max(var, 0.0))), "phi31": p31}
    if k_max < 6:
        return out | {"dm": None, "valid": False, "reason": "the compatibility test needs the decomposition to order 6"}
    dev = {n: abs(f[n] - c0 - sum(c * f[m] for m, c in cs.items())) / s for n, c0, cs, s in _JK_TABLE6}
    worst = max(dev, key=dev.get)
    dm = dev[worst]
    reason = "" if dm < 3 else f"D_m = {dm:.1f} ≥ 3 (at {worst}): the curve fails the compatibility condition"
    return out | {"dm": dm, "valid": dm < 3, "reason": reason}
