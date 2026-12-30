"""Synthetic A/B test generator: a checkout-redesign experiment for an e-commerce app."""
import numpy as np
import pandas as pd

DEVICE = {"mobile": (0.62, 0.8), "desktop": (0.38, 1.3)}                       # share, baseline multiplier
SOURCE = {"organic": (0.40, 1.0), "paid": (0.30, 0.8), "email": (0.20, 1.5), "social": (0.10, 0.7)}
USER_TYPE = {"new": (0.55, 0.7), "returning": (0.45, 1.4)}


def _draw(rng, spec, n):
    keys = list(spec)
    return rng.choice(keys, size=n, p=[spec[k][0] for k in keys]), np.array([spec[k][1] for k in keys]), keys


def generate_experiment(n_users=40000, base_rate=0.08, lift_mobile=0.012, lift_desktop=-0.002,
                        days=14, novelty=True, srm_bug=False, seed=42) -> pd.DataFrame:
    """Return one row per user. Lifts are ABSOLUTE changes in conversion probability (0.012 = +1.2 percentage points).
    novelty: the effect fades over the test. srm_bug: tracking silently loses some non-converting variant users."""
    rng = np.random.default_rng(seed)
    dev, _, _ = _draw(rng, DEVICE, n_users)
    src, _, _ = _draw(rng, SOURCE, n_users)
    utype, _, _ = _draw(rng, USER_TYPE, n_users)
    day = rng.integers(0, days, n_users)
    group = rng.choice(["control", "variant"], size=n_users)

    mult = (np.vectorize(lambda d: DEVICE[d][1])(dev) * np.vectorize(lambda s: SOURCE[s][1])(src)
            * np.vectorize(lambda u: USER_TYPE[u][1])(utype))
    p = np.clip(base_rate * mult / mult.mean(), 0.001, 0.9)          # keeps the overall base rate near base_rate

    lift = np.where(dev == "mobile", lift_mobile, lift_desktop).astype(float)
    if novelty:
        lift = lift * (0.35 + 0.65 * np.exp(-day / 4.0))             # effect fades as the novelty wears off
    p = np.clip(p + np.where(group == "variant", lift, 0.0), 0.0005, 0.95)
    converted = rng.random(n_users) < p

    revenue = np.where(converted, rng.lognormal(mean=7.0, sigma=0.5, size=n_users)
                       * np.where(group == "variant", 1.02, 1.0), 0.0)

    df = pd.DataFrame({"user_id": [f"U{i+1:06d}" for i in range(n_users)],
                       "date": pd.Timestamp("2026-11-01") + pd.to_timedelta(day, unit="D"),
                       "group": group, "device": dev, "source": src, "user_type": utype,
                       "converted": converted.astype(int), "revenue": revenue.round(2)})
    if srm_bug:  # a logging bug: 15% of NON-converting variant users are never recorded -> biased result
        drop = (df.group == "variant") & (df.converted == 0) & (rng.random(n_users) < 0.15)
        df = df[~drop].reset_index(drop=True)
    return df.sort_values("date").reset_index(drop=True)


if __name__ == "__main__":
    d = generate_experiment()
    print(d.groupby("group").agg(users=("user_id", "count"), conv=("converted", "mean"), rev=("revenue", "mean")))
    d.to_csv("experiment.csv", index=False)
