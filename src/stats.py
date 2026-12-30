"""Core A/B testing statistics (frequentist + Bayesian), written from first principles with scipy."""
import numpy as np
import pandas as pd
from scipy import stats


# ---------- Two-proportion test ----------
def prop_test(x_c, n_c, x_v, n_v, alpha=0.05):
    p_c, p_v = x_c / n_c, x_v / n_v
    diff = p_v - p_c
    pooled = (x_c + x_v) / (n_c + n_v)
    se_pooled = np.sqrt(pooled * (1 - pooled) * (1 / n_c + 1 / n_v))
    z = diff / se_pooled if se_pooled > 0 else 0.0
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))
    se = np.sqrt(p_c * (1 - p_c) / n_c + p_v * (1 - p_v) / n_v)      # unpooled SE for the confidence interval
    zc = stats.norm.ppf(1 - alpha / 2)
    return {"p_control": p_c, "p_variant": p_v, "diff": diff, "rel_lift": diff / p_c if p_c else np.nan,
            "ci_low": diff - zc * se, "ci_high": diff + zc * se, "z": z, "p_value": p_value,
            "n_control": n_c, "n_variant": n_v}


def test_df(df, alpha=0.05):
    c, v = df[df.group == "control"], df[df.group == "variant"]
    return prop_test(c.converted.sum(), len(c), v.converted.sum(), len(v), alpha)


# ---------- Sample ratio mismatch ----------
def srm_test(n_control, n_variant, expected_variant_share=0.5):
    total = n_control + n_variant
    exp = [total * (1 - expected_variant_share), total * expected_variant_share]
    chi2, p = stats.chisquare([n_control, n_variant], exp)
    return {"chi2": chi2, "p_value": p, "ratio_variant": n_variant / total, "flag": p < 0.001}


# ---------- Revenue (continuous, heavy-tailed) ----------
def revenue_test(df, alpha=0.05, n_boot=1000, seed=0):
    a = df[df.group == "control"].revenue.values
    b = df[df.group == "variant"].revenue.values
    t, p = stats.ttest_ind(b, a, equal_var=False)
    diff = b.mean() - a.mean()
    rng = np.random.default_rng(seed)
    boots = np.array([rng.choice(b, len(b)).mean() - rng.choice(a, len(a)).mean() for _ in range(n_boot)])
    lo, hi = np.quantile(boots, [alpha / 2, 1 - alpha / 2])
    return {"mean_control": a.mean(), "mean_variant": b.mean(), "diff": diff, "p_value": p, "boot_low": lo, "boot_high": hi}


# ---------- Sample size and power ----------
def sample_size_per_group(p_base, mde_abs, alpha=0.05, power=0.8):
    p2 = p_base + mde_abs
    za, zb = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    pbar = (p_base + p2) / 2
    n = ((za * np.sqrt(2 * pbar * (1 - pbar)) + zb * np.sqrt(p_base * (1 - p_base) + p2 * (1 - p2))) ** 2) / mde_abs ** 2
    return int(np.ceil(n))


def power_for_n(p_base, mde_abs, n_per_group, alpha=0.05):
    p2 = p_base + mde_abs
    se = np.sqrt(p_base * (1 - p_base) / n_per_group + p2 * (1 - p2) / n_per_group)
    za = stats.norm.ppf(1 - alpha / 2)
    return float(1 - stats.norm.cdf(za - abs(mde_abs) / se) + stats.norm.cdf(-za - abs(mde_abs) / se))


# ---------- Segments with multiple-testing correction ----------
def holm(pvals):
    """Holm-Bonferroni adjusted p-values."""
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    m = len(p)
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * p[idx])
        adj[idx] = min(running, 1.0)
    return adj


def segment_table(df, col, alpha=0.05):
    rows = []
    for level, g in df.groupby(col):
        r = test_df(g, alpha)
        rows.append({"segment": f"{col}={level}", "users": len(g), "control": r["p_control"], "variant": r["p_variant"],
                     "diff_pp": r["diff"] * 100, "ci_low_pp": r["ci_low"] * 100, "ci_high_pp": r["ci_high"] * 100,
                     "p_value": r["p_value"]})
    out = pd.DataFrame(rows)
    out["p_holm"] = holm(out.p_value.values)
    return out


# ---------- Bayesian view ----------
def bayes(x_c, n_c, x_v, n_v, draws=100000, seed=0):
    rng = np.random.default_rng(seed)
    pc = rng.beta(1 + x_c, 1 + n_c - x_c, draws)
    pv = rng.beta(1 + x_v, 1 + n_v - x_v, draws)
    diff = pv - pc
    return {"p_variant_better": float((diff > 0).mean()), "expected_loss_if_ship": float(np.maximum(-diff, 0).mean()),
            "ci": (float(np.quantile(diff, 0.025)), float(np.quantile(diff, 0.975))), "pc": pc, "pv": pv, "diff": diff}


# ---------- Over time ----------
def daily_cumulative(df, alpha=0.05):
    rows = []
    days = sorted(df.date.unique())
    for i, d in enumerate(days, start=1):
        sub = df[df.date <= d]
        r = test_df(sub, alpha)
        rows.append({"day": i, "date": d, "diff_pp": r["diff"] * 100, "ci_low_pp": r["ci_low"] * 100,
                     "ci_high_pp": r["ci_high"] * 100, "p_value": r["p_value"]})
    return pd.DataFrame(rows)


def daily_lift(df):
    g = df.groupby(["date", "group"]).converted.mean().unstack()
    g["lift_pp"] = (g["variant"] - g["control"]) * 100
    return g.reset_index()


# ---------- The peeking problem ----------
def peeking_simulation(p=0.08, n_per_group=5000, n_peeks=10, n_sims=2000, alpha=0.05, seed=1):
    """Simulate A/A tests (NO real difference). Fixed-horizon: test once at the end. Peeking: stop at the first p<alpha."""
    rng = np.random.default_rng(seed)
    step = n_per_group // n_peeks
    ca = rng.binomial(step, p, (n_sims, n_peeks)).cumsum(axis=1)
    cb = rng.binomial(step, p, (n_sims, n_peeks)).cumsum(axis=1)
    n = step * np.arange(1, n_peeks + 1)
    pool = (ca + cb) / (2 * n)
    se = np.sqrt(np.clip(pool * (1 - pool) * 2 / n, 1e-12, None))
    z = (cb / n - ca / n) / se
    sig = 2 * (1 - stats.norm.cdf(np.abs(z))) < alpha
    return {"fixed": float(sig[:, -1].mean()), "peeking": float(sig.any(axis=1).mean()), "n_peeks": n_peeks}


# ---------- Plain-English memo ----------
def decision_memo(df, alpha=0.05, min_lift_pp=0.5):
    r = test_df(df, alpha)
    srm = srm_test(r["n_control"], r["n_variant"])
    seg = segment_table(df, "device", alpha)
    daily = daily_lift(df)
    half = len(daily) // 2
    early, late = daily.lift_pp.iloc[:half].mean(), daily.lift_pp.iloc[half:].mean()
    lines, verdict = [], ""
    if srm["flag"]:
        verdict = "DO NOT TRUST THIS RESULT"
        lines.append(f"Sample ratio mismatch detected (variant share {srm['ratio_variant']:.1%}, p={srm['p_value']:.4f}). "
                     "Assignment or tracking is broken, so the comparison is invalid. Fix the bug and rerun.")
    else:
        sig = r["p_value"] < alpha
        lines.append(f"Conversion moved from {r['p_control']:.2%} to {r['p_variant']:.2%} "
                     f"({r['diff']*100:+.2f} pp, {r['rel_lift']:+.1%} relative; {100*(1-alpha):.0f}% CI "
                     f"{r['ci_low']*100:+.2f} to {r['ci_high']*100:+.2f} pp, p={r['p_value']:.4f}).")
        if sig and r["ci_low"] * 100 >= min_lift_pp:
            verdict = "SHIP"
        elif sig and r["diff"] * 100 >= min_lift_pp:
            verdict = "PROMISING, BUT UNCERTAIN"
        elif sig:
            verdict = "STATISTICALLY SIGNIFICANT BUT TOO SMALL TO MATTER"
        elif r["ci_high"] * 100 < min_lift_pp:
            verdict = "DON'T SHIP: NO MEANINGFUL EFFECT"
        else:
            verdict = "INCONCLUSIVE: NEED MORE DATA"
        worst = seg.sort_values("diff_pp").iloc[0]
        best = seg.sort_values("diff_pp").iloc[-1]
        if worst.diff_pp < 0 and best.diff_pp > 0 and (worst.ci_high_pp < 0 or best.ci_low_pp > 0):
            lines.append(f"Effects differ by device: {best.segment} {best.diff_pp:+.2f} pp vs {worst.segment} "
                         f"{worst.diff_pp:+.2f} pp. Consider shipping only where it helps.")
        if half >= 3 and early > 0 and late < 0.5 * early:
            lines.append(f"The lift is fading over time (first half {early:+.2f} pp, second half {late:+.2f} pp). "
                         "This looks like a novelty effect, so run longer before committing.")
    return verdict, lines, r, srm
