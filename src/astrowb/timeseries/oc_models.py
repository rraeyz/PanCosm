"""O-C models beyond a polynomial ephemeris.

Light-travel-time effect (LTTE) of a third body (Irwin 1952, ApJ 116, 211): the eclipsing pair orbits the
system's centre of mass, so the eclipses come early or late by
    tau(E) = A [ (1 - e^2) / (1 + e cos nu) sin(nu + omega) + e sin omega ],   A = a12 sin i / c,
with nu the true anomaly of the third-body orbit (period P3, periastron T3) at the time of minimum.
Mass function f(m3) = (a12 sin i)^3 / P3^2 (AU, years, solar masses).

Apsidal motion: timeseries.apsidal's exact times of minima (Lacy 1992) at i = 90 deg, omega = omega0 + d_omega E;
primary and secondary O-C swing in opposite directions over the apsidal period U = 360 / d_omega cycles.

The least-squares solutions and their covariances come from timeseries.ltte (a global search without start values,
then least squares) and timeseries.apsidal.fit (a grid over e and d_omega, then least squares); errors stay NaN
where the covariance is singular. On request (mcmc_steps > 0) the inference engine's chains around the
least-squares solution give 68 % intervals of every parameter (as OCFit does), with the priors of ui/oc_priors.
"""

from dataclasses import dataclass

import numpy as np

AU_PER_LIGHT_DAY = 173.1446  # c x 1 day in AU
DAYS_PER_YEAR = 365.25


@dataclass
class LTTEFit:
    t0: float
    period: float
    amplitude: float  # A = a12 sin i / c, days
    p3: float  # days
    t3: float  # periastron time of the third-body orbit
    e: float
    omega: float  # deg
    errors: dict
    chi2r: float
    epochs: np.ndarray
    o_minus_c: np.ndarray
    residuals: np.ndarray
    ref_t0: float
    ref_period: float
    mcmc: dict | None = None  # {"params": {name: (median, minus, plus)}, "acceptance": a, "correlation": {...}}

    def tau(self, e_cycles):
        return _tau(
            self.ref_t0 + self.ref_period * np.asarray(e_cycles, float),
            self.amplitude,
            self.p3,
            self.t3,
            self.e,
            self.omega,
        )

    def model_o_minus_c(self, e_cycles, kind="I"):
        e_cycles = np.asarray(e_cycles, float)
        return (self.t0 - self.ref_t0) + (self.period - self.ref_period) * e_cycles + self.tau(e_cycles)

    @property
    def mass_function(self):
        """f(m3) in solar masses."""
        return (self.amplitude * AU_PER_LIGHT_DAY) ** 3 / (self.p3 / DAYS_PER_YEAR) ** 2


@dataclass
class ApsidalFit:
    t0: float
    period: float  # sidereal
    e: float
    omega0: float  # deg at E = 0
    d_omega: float  # deg per cycle
    errors: dict
    chi2r: float
    epochs: np.ndarray
    o_minus_c: np.ndarray
    residuals: np.ndarray
    ref_t0: float
    ref_period: float
    mcmc: dict | None = None

    @property
    def u_years(self):
        """Apsidal period."""
        return 360.0 / self.d_omega * self.period / DAYS_PER_YEAR if self.d_omega else np.inf

    def model_o_minus_c(self, e_cycles, kind="I"):
        e_cycles = np.asarray(e_cycles, float)
        from .apsidal import times

        x = times(e_cycles, self.t0, self.period, self.e, self.omega0, self.d_omega, secondary=kind == "II")
        return x - (self.ref_t0 + self.ref_period * e_cycles)


def _tau(t, a, p3, t3, e, omega_deg):
    from ..models.eb import true_anomaly

    nu = true_anomaly(t, p3, t3, e)
    w = np.radians(omega_deg)
    return a * ((1 - e**2) / (1 + e * np.cos(nu)) * np.sin(nu + w) + e * np.sin(w))


def _prepare(minima, t0_ref, period_ref):
    from .ephemeris import epochs

    times = np.array([m.time for m in minima], float)
    errs = np.array([m.error if m.error else np.nan for m in minima], float)
    assumed = not np.isfinite(errs).any()  # no stated error: the scatter sets them (_scale)
    errs = np.where(np.isfinite(errs), errs, np.nanmedian(errs) if not assumed else 1e-3)
    kinds = np.array([m.kind for m in minima])
    return times, errs, kinds, epochs(minima, t0_ref, period_ref), assumed


def _scale(chi2r, assumed):
    """Covariance factor: chi2r when all errors were assumed, else max(chi2r, 1) (scatter above the stated errors)."""
    return chi2r if assumed else max(chi2r, 1.0)


def _posterior(resid, x0, err, s, physical, steps, seed=1, ctx=None, priors=None):
    """{name: (median, minus, plus)} (16th / 84th percentiles) of physical(x) over the shared inference engine's
    chains started around the least-squares x0 (at most `steps` generations; earlier when converged). Flat priors
    on the fitted parameters times `priors` {physical name: ("uniform", lo, hi) | ("gaussian", mu, sigma)} (units of
    physical(x); a prior on e or omega multiplies the flat prior on the fitted √e cos ω, √e sin ω); chi2 is divided
    by s, the factor the least-squares covariance is scaled by (_scale). "chain": a thinned copy of the draws
    ({"names", "samples"}, CHAIN_KEPT rows of plain floats) that the project log keeps for the corner plot."""
    from ..core.inference import mcmc as engine

    prior = _priors(priors or {}, physical(x0))

    def log_prob(x):
        r = resid(x)
        v = -0.5 * float(r @ r) / s
        if prior and np.isfinite(v):
            values = physical(x)
            v += sum(float(p.logpdf(values[k])) for k, p in prior.items())
        return v if np.isfinite(v) else -np.inf

    scale = np.where(np.isfinite(err) & (err > 0), err, 1e-6 * np.maximum(np.abs(x0), 1.0))
    post = engine.around(log_prob, x0, scale, [f"x{i}" for i in range(len(x0))], steps=steps, seed=seed, ctx=ctx,
                         progress=(0.1, 1.0))  # fmt: skip
    chain = post.samples[np.random.default_rng(seed).choice(len(post.samples), min(len(post.samples), 4000),
                                                            replace=False)]  # fmt: skip
    best = physical(x0)
    values = {k: np.array([physical(x)[k] for x in chain]) for k in best}
    from .oc_uncertainty import correlation_dict

    corr = correlation_dict(list(values), samples=values)
    out = {}
    for k, v in values.items():
        if k.startswith("omega"):  # an angle: keep the samples on the best value's side of 0/360
            v = values[k] = best[k] + (v - best[k] + 180) % 360 - 180
        p16, p50, p84 = np.percentile(v, [16, 50, 84])
        out[k] = (float(p50), float(p50 - p16), float(p84 - p50))
    diag = post.diagnostics or {}
    kept = np.column_stack(list(values.values()))[:CHAIN_KEPT]  # the draws are already in random order
    return {"params": out, "acceptance": float(post.acceptance), "converged": bool(post.converged),
            "rhat": max((float(r) for r, _, _ in diag.values()), default=float("nan")),
            "ess": min((float(min(b, t)) for _, b, t in diag.values()), default=float("nan")),
            "correlation": corr, "chain": {"names": list(values), "samples": kept.tolist()}}  # fmt: skip


CHAIN_KEPT = 1000  # rows of the chain kept with the fit: ~100 kB of JSON for 8 parameters, enough for a corner plot


def _priors(priors, best):
    """{name: prior object} of the core inference engine from ("uniform", lo, hi) / ("gaussian", mu, sigma)."""
    from ..core.inference.priors import Gaussian, Uniform

    out = {}
    for name, (kind, a, b) in priors.items():
        if name not in best:
            raise ValueError(f"no parameter {name} to put a prior on")
        if kind not in ("uniform", "gaussian"):
            raise ValueError(f"unknown prior {kind}")
        out[name] = Uniform(a, b) if kind == "uniform" else Gaussian(a, b)
    return out


def _use_posterior(fit, post):
    """Errors of the fit = the larger side of the 68 % intervals."""
    fit.mcmc = post
    fit.errors.update({k: max(v[1], v[2]) for k, v in post["params"].items()})
    return fit


def _ltte_errors(r, e, assumed):
    """Errors of LTTEFit's parameters from timeseries.ltte's covariance (one orbit, linear ephemeris), rescaled by
    chi2r when every error was assumed (_scale); NaN where the covariance is singular."""
    cov = r["cov"] * (_scale(r["chi2r"], assumed) / max(r["chi2r"], 1.0))
    k = np.sqrt(_scale(r["chi2r"], assumed) / max(r["chi2r"], 1.0))
    mid = float(np.round(np.median(e)))  # ltte's constant is at E = mid: T0 = c0 - mid P
    t0_var = cov[0, 0] + mid**2 * cov[1, 1] - 2 * mid * cov[0, 1]
    o = r["orbits"][0]
    errors = {"t0": float(np.sqrt(np.clip(t0_var, 0, None))), "period": float(np.sqrt(np.clip(cov[1, 1], 0, None)))}
    names = {"amplitude": "A", "p3": "P3", "t3": "T3", "e": "e", "omega": "omega"}
    return errors | {mine: k * o[theirs + "_err"] for mine, theirs in names.items()}, cov


def fit_ltte(minima, t0_ref, period_ref, p3_range=None, mcmc_steps=0, ctx=None, priors=None):
    """Linear ephemeris + light-travel-time orbit of a third body: timeseries.ltte's global search (no start
    values) and least squares; on request the inference engine's chains around that solution (_posterior)."""
    from . import ltte

    times, errs, _, e, assumed = _prepare(minima, t0_ref, period_ref)
    if len(times) < 8:
        raise ValueError("need at least 8 minima for a third-body orbit")
    base = t0_ref + period_ref * e
    r = ltte.search(times, e, errs, p3_range=p3_range)
    o = r["orbits"][0]
    errors, cov = _ltte_errors(r, e, assumed)
    fit = LTTEFit(
        t0=r["T0"],
        period=r["P"],
        amplitude=o["A"],
        p3=o["P3"],
        t3=o["T3"],
        e=o["e"],
        omega=o["omega"],
        errors=errors,
        chi2r=r["chi2r"],
        epochs=e,
        o_minus_c=times - base,
        residuals=np.asarray(r["residuals"], float),
        ref_t0=t0_ref,
        ref_period=period_ref,
    )
    if mcmc_steps:
        _ltte_posterior(fit, times, errs, base, cov, assumed, mcmc_steps, ctx, priors)
    return fit


def _ltte_posterior(fit, times, errs, base, cov, assumed, steps, ctx, priors):
    """_posterior in the sampled parameters (T0 and P offsets, A, ln P3, the mean anomaly at t_mid, √e cos ω,
    √e sin ω), started at the least-squares solution."""
    t_mid = float(np.median(times))
    e = fit.epochs
    m_ref = 2 * np.pi * (t_mid - fit.t3) / fit.p3
    turns = 2 * np.pi * np.floor(m_ref / (2 * np.pi))  # T3 is the periastron after t_mid - P3
    w = np.radians(fit.omega)
    x0 = np.array([fit.t0 - fit.ref_t0, fit.period - fit.ref_period, fit.amplitude, np.log(fit.p3), m_ref,
                   np.sqrt(fit.e) * np.cos(w), np.sqrt(fit.e) * np.sin(w)])  # fmt: skip
    err = fit.errors
    sc = np.sqrt(np.clip(np.diag(cov)[5:7], 0, None))  # ltte's √e cos ω, √e sin ω
    scale = np.array([err["t0"], err["period"], err["amplitude"], err["p3"] / fit.p3,
                      2 * np.pi * err["t3"] / fit.p3, *sc])  # fmt: skip

    def resid(x):  # periastron as the mean anomaly m0 at t_mid: well scaled, no wrapping by whole orbits
        dt0, dp, a3, lp3, m0, sec, ses = x
        ecc = sec**2 + ses**2
        if ecc >= 0.95:
            return np.full(len(times), 1e6)
        t3 = t_mid - m0 / (2 * np.pi) * np.exp(lp3)
        return (
            times - (base + dt0 + dp * e + _tau(times, a3, np.exp(lp3), t3, ecc, np.degrees(np.arctan2(ses, sec))))
        ) / errs

    def physical(x):
        dt0, dp, a3, lp3, m0, sec, ses = x
        omega = np.degrees(np.arctan2(ses, sec))
        if a3 < 0:  # the same orbit with the opposite sign of A is half a turn away in omega
            a3, omega = -a3, omega + 180
        p3 = np.exp(lp3)
        return {
            "t0": fit.ref_t0 + dt0,
            "period": fit.ref_period + dp,
            "amplitude": a3,
            "p3": p3,
            "t3": t_mid - (m0 - turns) / (2 * np.pi) * p3,
            "e": sec**2 + ses**2,
            "omega": omega % 360,
            "f_m3": (a3 * AU_PER_LIGHT_DAY) ** 3 / (p3 / DAYS_PER_YEAR) ** 2,
        }

    post = _posterior(resid, x0, scale, _scale(fit.chi2r, assumed), physical, steps, ctx=ctx, priors=priors)
    return _use_posterior(fit, post)


def fit_apsidal(minima, t0_ref, period_ref, mcmc_steps=0, ctx=None, priors=None):
    """Apsidal motion from primary and secondary minima: timeseries.apsidal's exact times of minima (i = 90°; the
    window has no inclination field), its grid over e and ω̇ and least squares; MCMC on request (_posterior)."""
    from . import apsidal

    times, errs, _, e, assumed = _prepare(minima, t0_ref, period_ref)
    r = apsidal.fit(e, times, errs)
    k = np.sqrt(_scale(r["chi2r"], assumed) / max(r["chi2r"], 1.0))  # assumed errors: the scatter sets them
    names = {"t0": "T0", "period": "Ps", "e": "e", "omega0": "omega0", "d_omega": "d_omega"}
    errors = {mine: k * r[theirs + "_err"] for mine, theirs in names.items()}
    errors["u_years"] = k * apsidal.derived(r)["U_years_err"]
    fit = ApsidalFit(
        t0=r["T0"],
        period=r["Ps"],
        e=r["e"],
        omega0=r["omega0"],
        d_omega=r["d_omega"],
        errors=errors,
        chi2r=r["chi2r"],
        epochs=e,
        o_minus_c=times - (t0_ref + period_ref * e),
        residuals=-np.asarray(r["residuals"], float),  # apsidal.fit's are model − observed
        ref_t0=t0_ref,
        ref_period=period_ref,
    )
    if not mcmc_steps:
        return fit
    rel = times - t0_ref  # T0 as an offset: at 2.4e6 the finite-difference steps are hours

    def resid(x):
        w = np.degrees(np.arctan2(x[3], x[2]))
        return (apsidal.times(e, x[0], x[1], np.hypot(x[2], x[3]), w, x[4]) - rel) / errs

    def physical(x):
        t0, ps, ec, es, dw = x
        return {
            "t0": t0 + t0_ref,
            "period": ps,
            "e": np.hypot(ec, es),
            "omega0": np.degrees(np.arctan2(es, ec)) % 360,
            "d_omega": dw,
            "u_years": 360.0 / dw * ps / DAYS_PER_YEAR if dw else np.inf,
        }

    w0 = np.radians(fit.omega0)
    x0 = np.array([fit.t0 - t0_ref, fit.period, fit.e * np.cos(w0), fit.e * np.sin(w0), fit.d_omega])
    scale = np.array([errors["t0"], errors["period"], errors["e"], errors["e"], errors["d_omega"]])
    post = _posterior(resid, x0, scale, _scale(fit.chi2r, assumed), physical, mcmc_steps, ctx=ctx, priors=priors)
    return _use_posterior(fit, post)


def to_dict(fit):
    """A third-body or apsidal fit as plain lists and floats (step outputs are kept as JSON in the project log)."""
    from dataclasses import asdict

    d = {k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in asdict(fit).items()}
    d["errors"] = {k: float(v) for k, v in fit.errors.items() if v is not None}
    d["model"] = "ltte" if isinstance(fit, LTTEFit) else "apsidal"
    return d


def from_dict(d):
    """The fit back from to_dict's dict (a fit object is passed through)."""
    if not isinstance(d, dict):
        return d
    d = dict(d)
    cls = LTTEFit if d.pop("model") == "ltte" else ApsidalFit
    for k in ("epochs", "o_minus_c", "residuals"):
        d[k] = np.asarray(d[k], float)
    return cls(**d)
