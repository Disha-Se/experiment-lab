"""Experiment Lab: an interactive A/B testing playground.   Run: streamlit run app/app.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import stats as S  # noqa: E402
from src.generate import generate_experiment  # noqa: E402

ORANGE, TEAL, RED, GREY, NAVY = "#E17055", "#00B894", "#D63031", "#B2BEC3", "#2D3436"
st.set_page_config(page_title="Experiment Lab", page_icon="🧪", layout="wide")


@st.cache_data(show_spinner="Generating experiment...")
def make_data(n, base, lm, ld, novelty, srm, seed):
    return generate_experiment(n_users=n, base_rate=base, lift_mobile=lm, lift_desktop=ld, novelty=novelty,
                               srm_bug=srm, seed=seed)


@st.cache_data
def cached_bootstrap(df_key, df):
    return S.revenue_test(df)


# ---------------- Sidebar: choose the experiment ----------------
st.sidebar.title("🧪 Experiment Lab")
src = st.sidebar.radio("Data", ["Simulated experiment", "Upload my own CSV"])
alpha = st.sidebar.select_slider("Significance level (α)", [0.01, 0.05, 0.10], value=0.05)
min_lift = st.sidebar.slider("Smallest lift worth shipping (pp)", 0.0, 2.0, 0.5, 0.1,
                             help="Practical significance: a result can be 'significant' yet too small to matter.")

if src == "Simulated experiment":
    st.sidebar.markdown("**Design the 'truth' (the app generates data from it)**")
    n_users = st.sidebar.slider("Users in the test", 5000, 200000, 100000, 5000)
    base = st.sidebar.slider("Baseline conversion rate", 0.02, 0.20, 0.08, 0.01)
    lm = st.sidebar.slider("TRUE lift on mobile (pp)", -3.0, 3.0, 1.6, 0.1) / 100
    ld = st.sidebar.slider("TRUE lift on desktop (pp)", -3.0, 3.0, -0.6, 0.1) / 100
    novelty = st.sidebar.toggle("Novelty effect (lift fades)", True)
    srm_bug = st.sidebar.toggle("Inject a tracking bug (SRM)", False)
    seed = st.sidebar.number_input("Random seed", 0, 9999, 7)
    df = make_data(n_users, base, lm, ld, novelty, srm_bug, int(seed))
    truth = f"Truth: mobile {lm*100:+.1f} pp, desktop {ld*100:+.1f} pp" + (", fading" if novelty else "")
else:
    up = st.sidebar.file_uploader("CSV with columns: group (control/variant), converted (0/1)", type="csv")
    st.sidebar.caption("Optional columns: revenue, date, device, source, user_type")
    if not up:
        st.info("Upload a CSV in the sidebar, or switch back to the simulated experiment.")
        st.stop()
    df = pd.read_csv(up)
    need = {"group", "converted"}
    if not need <= set(df.columns):
        st.error(f"Missing columns: {need - set(df.columns)}")
        st.stop()
    df["group"] = df["group"].str.lower()
    if "date" in df:
        df["date"] = pd.to_datetime(df["date"])
    if "revenue" not in df:
        df["revenue"] = 0.0
    truth = "Uploaded data"

st.title("🧪 Experiment Lab")
st.caption("An interactive A/B testing playground: design an experiment, run the statistics, and see how tests go wrong. "
           "**All simulated data is synthetic.**")

r = S.test_df(df, alpha)
srm = S.srm_test(r["n_control"], r["n_variant"])
cat_cols = [c for c in ["device", "source", "user_type"] if c in df.columns]

tabs = st.tabs(["📋 Health check", "🎯 Result", "🧩 Segments", "📅 Over time", "🧮 Sample size & power",
                "🎲 Peeking trap", "🔮 Bayesian view", "📝 Decision memo"])

# ---------------- Health check ----------------
with tabs[0]:
    st.subheader("Before looking at results: is the experiment trustworthy?")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Control users", f"{r['n_control']:,}")
    c2.metric("Variant users", f"{r['n_variant']:,}")
    c3.metric("Variant share", f"{srm['ratio_variant']:.2%}")
    c4.metric("SRM p-value", f"{srm['p_value']:.4f}")
    if srm["flag"]:
        st.error("🚨 Sample Ratio Mismatch! The split should be 50/50 but isn't. Assignment or tracking is broken, "
                 "so any result below is unreliable. In real life, stop and debug first.")
    else:
        st.success("✅ Traffic split looks healthy (SRM test passed).")
    if cat_cols:
        col = st.selectbox("Check balance across", cat_cols)
        bal = df.groupby([col, "group"]).size().reset_index(name="users")
        st.plotly_chart(px.bar(bal, x=col, y="users", color="group", barmode="group",
                               color_discrete_map={"control": GREY, "variant": ORANGE},
                               title=f"Users per {col} (groups should look alike)"), width="stretch")
    st.caption("SRM is checked with a chi-square test against the expected split. It's one of the most common, and most "
               "ignored, causes of wrong experiment conclusions.")
    if src == "Simulated experiment":
        st.caption(f"🔒 {truth}. Open the other tabs to see whether the test can recover it.")

# ---------------- Result ----------------
with tabs[1]:
    st.subheader("Did the new checkout increase conversion?")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Control", f"{r['p_control']:.2%}")
    c2.metric("Variant", f"{r['p_variant']:.2%}", f"{r['diff']*100:+.2f} pp")
    c3.metric("Relative lift", f"{r['rel_lift']:+.1%}")
    c4.metric("p-value", f"{r['p_value']:.4f}", "significant" if r["p_value"] < alpha else "not significant",
              delta_color="off")
    fig = go.Figure()
    fig.add_scatter(x=[r["diff"] * 100], y=["Overall"], mode="markers", marker=dict(size=14, color=ORANGE),
                    error_x=dict(type="data", symmetric=False, array=[(r["ci_high"] - r["diff"]) * 100],
                                 arrayminus=[(r["diff"] - r["ci_low"]) * 100], color=ORANGE), name="Lift")
    fig.add_vline(x=0, line_color=GREY)
    fig.add_vline(x=min_lift, line_dash="dash", line_color=TEAL, annotation_text="smallest lift worth shipping")
    fig.update_layout(title=f"Lift in conversion (pp) with {100*(1-alpha):.0f}% confidence interval",
                      xaxis_title="percentage points", showlegend=False, height=260)
    st.plotly_chart(fig, width="stretch")
    st.markdown(f"**How to read it:** we are {100*(1-alpha):.0f}% confident the true lift is between "
                f"**{r['ci_low']*100:+.2f}** and **{r['ci_high']*100:+.2f} pp**. "
                "If the interval crosses 0, we can't rule out 'no effect'. If it doesn't clear the dashed line, "
                "the gain may be too small to matter.")
    if df.revenue.sum() > 0:
        rv = cached_bootstrap(len(df), df)
        st.markdown("#### Revenue per user (includes non-buyers)")
        a, b, c = st.columns(3)
        a.metric("Control", f"₹{rv['mean_control']:.1f}")
        b.metric("Variant", f"₹{rv['mean_variant']:.1f}", f"₹{rv['diff']:+.1f}")
        c.metric("Welch p-value", f"{rv['p_value']:.4f}")
        st.caption(f"Bootstrap {100*(1-alpha):.0f}% CI for the difference: ₹{rv['boot_low']:+.1f} to ₹{rv['boot_high']:+.1f}. "
                   "Revenue is skewed (a few big orders), so we use Welch's t-test and a bootstrap, not a plain z-test.")

# ---------------- Segments ----------------
with tabs[2]:
    st.subheader("Does the effect differ for different users?")
    if not cat_cols:
        st.info("Your data has no segment columns (device, source, user_type).")
    else:
        seg = pd.concat([S.segment_table(df, c, alpha) for c in cat_cols], ignore_index=True)
        seg["p_holm"] = S.holm(seg.p_value.values)      # correct across ALL segments tested
        fig = go.Figure()
        for _, row in seg.iterrows():
            colr = TEAL if row.ci_low_pp > 0 else (RED if row.ci_high_pp < 0 else GREY)
            fig.add_scatter(x=[row.diff_pp], y=[row.segment], mode="markers",
                            marker=dict(color=colr, size=11),
                            error_x=dict(type="data", symmetric=False, array=[row.ci_high_pp - row.diff_pp],
                                         arrayminus=[row.diff_pp - row.ci_low_pp], color=colr), showlegend=False)
        fig.add_vline(x=0, line_color=GREY)
        fig.update_layout(title="Lift by segment (pp) with confidence intervals", height=380)
        st.plotly_chart(fig, width="stretch")
        st.dataframe(seg.round(4), width="stretch", hide_index=True)
        n_raw = int((seg.p_value < alpha).sum())
        n_adj = int((seg.p_holm < alpha).sum())
        st.warning(f"⚠️ {len(seg)} segments tested. {n_raw} look significant before correction and {n_adj} after "
                   "Holm correction. The more slices you check, the more likely one is significant by pure luck.")

# ---------------- Over time ----------------
with tabs[3]:
    st.subheader("Is the lift stable, or fading?")
    if "date" not in df.columns:
        st.info("Your data has no date column.")
    else:
        dl = S.daily_lift(df)
        dc = S.daily_cumulative(df, alpha)
        a, b = st.columns(2)
        a.plotly_chart(px.bar(dl, x="date", y="lift_pp", title="Daily lift (pp)", color_discrete_sequence=[ORANGE])
                       .update_layout(yaxis_title="pp"), width="stretch")
        f = go.Figure()
        f.add_scatter(x=dc.day, y=dc.diff_pp, name="Cumulative lift", line_color=ORANGE)
        f.add_scatter(x=dc.day, y=dc.ci_high_pp, line=dict(width=0), showlegend=False)
        f.add_scatter(x=dc.day, y=dc.ci_low_pp, fill="tonexty", fillcolor="rgba(225,112,85,0.2)", line=dict(width=0),
                      name="CI")
        f.add_hline(y=0, line_color=GREY)
        f.update_layout(title="Cumulative lift and confidence band", xaxis_title="day")
        b.plotly_chart(f, width="stretch")
        sig_days = dc[dc.p_value < alpha].day.tolist()
        st.markdown(f"On days {sig_days if sig_days else 'none'} the cumulative result looked significant. "
                    "Stopping the first time it did would be **peeking** (see the Peeking trap tab).")
        half = len(dl) // 2
        st.caption(f"Average daily lift: first half {dl.lift_pp.iloc[:half].mean():+.2f} pp, "
                   f"second half {dl.lift_pp.iloc[half:].mean():+.2f} pp. A big drop suggests a novelty effect.")

# ---------------- Sample size & power ----------------
with tabs[4]:
    st.subheader("How many users do you need? (Do this BEFORE the test)")
    c1, c2, c3 = st.columns(3)
    p0 = c1.slider("Baseline conversion", 0.01, 0.30, float(round(r["p_control"], 2)) or 0.08, 0.01)
    mde = c2.slider("Smallest lift to detect (pp)", 0.2, 3.0, 1.0, 0.1) / 100
    pw = c3.slider("Desired power", 0.5, 0.95, 0.8, 0.05)
    n_need = S.sample_size_per_group(p0, mde, alpha, pw)
    st.metric("Users needed per group", f"{n_need:,}", f"{2*n_need:,} total")
    ns = np.linspace(max(500, n_need // 10), n_need * 2, 60)
    pw_curve = [S.power_for_n(p0, mde, n, alpha) for n in ns]
    f = go.Figure()
    f.add_scatter(x=ns, y=pw_curve, line_color=ORANGE, name="Power")
    f.add_hline(y=pw, line_dash="dash", line_color=GREY)
    f.add_vline(x=n_need, line_dash="dash", line_color=TEAL)
    f.update_layout(title="Power vs sample size per group", xaxis_title="users per group",
                    yaxis_title="chance of detecting the effect", yaxis_tickformat=".0%")
    st.plotly_chart(f, width="stretch")
    cur = min(r["n_control"], r["n_variant"])
    st.info(f"Your current experiment has {cur:,} users per group, giving **{S.power_for_n(p0, mde, cur, alpha):.0%}** power "
            f"to detect a {mde*100:.1f} pp lift. Low power means real effects often show up as 'not significant'.")

# ---------------- Peeking ----------------
with tabs[5]:
    st.subheader("Why checking the test every day inflates false positives")
    st.caption("We run thousands of A/A tests where there is NO real difference. A correct test should be 'significant' "
               f"only {alpha:.0%} of the time.")
    c1, c2, c3 = st.columns(3)
    peeks = c1.slider("How many times you check", 1, 30, 10)
    nsim = c2.select_slider("Simulated tests", [500, 1000, 2000, 5000], value=2000)
    npg = c3.slider("Users per group", 1000, 20000, 5000, 1000)
    sim = S.peeking_simulation(p=max(r["p_control"], 0.01), n_per_group=npg, n_peeks=peeks, n_sims=nsim, alpha=alpha)
    a, b = st.columns(2)
    a.metric("False positives: test once at the end", f"{sim['fixed']:.1%}")
    b.metric(f"False positives: stop at first 'significant' look ({peeks} looks)", f"{sim['peeking']:.1%}",
             f"{sim['peeking']-sim['fixed']:+.1%}", delta_color="inverse")
    st.plotly_chart(px.bar(x=["Test once", "Peek and stop early"], y=[sim["fixed"], sim["peeking"]],
                           color_discrete_sequence=[ORANGE], title="Share of A/A tests declared 'winners'")
                    .update_layout(yaxis_tickformat=".0%", xaxis_title=None, yaxis_title=None)
                    .add_hline(y=alpha, line_dash="dash", line_color=TEAL, annotation_text="promised error rate"),
                    width="stretch")
    st.markdown("**Takeaway:** decide the sample size in advance and look once, or use a sequential testing method "
                "built for peeking. Otherwise 'we found a winner' is often just noise.")

# ---------------- Bayesian ----------------
with tabs[6]:
    st.subheader("A Bayesian view: what's the probability the variant is better?")
    c = df[df.group == "control"]
    v = df[df.group == "variant"]
    bz = S.bayes(c.converted.sum(), len(c), v.converted.sum(), len(v))
    a, b, c3 = st.columns(3)
    a.metric("P(variant better than control)", f"{bz['p_variant_better']:.1%}")
    b.metric("Expected loss if we ship", f"{bz['expected_loss_if_ship']*100:.3f} pp")
    c3.metric("95% credible interval", f"{bz['ci'][0]*100:+.2f} to {bz['ci'][1]*100:+.2f} pp")
    f = go.Figure()
    f.add_histogram(x=bz["pc"][:20000] * 100, name="Control", opacity=0.6, marker_color=GREY, histnorm="probability density")
    f.add_histogram(x=bz["pv"][:20000] * 100, name="Variant", opacity=0.6, marker_color=ORANGE, histnorm="probability density")
    f.update_layout(barmode="overlay", title="Posterior distribution of the true conversion rate (%)", xaxis_title="%")
    st.plotly_chart(f, width="stretch")
    st.caption("Bayesian answers are phrased the way stakeholders think ('87% chance variant is better'), but they depend on the "
               "prior (here, a flat Beta(1,1)) and don't fix peeking or SRM problems by themselves.")

# ---------------- Memo ----------------
with tabs[7]:
    st.subheader("Auto-generated decision memo")
    verdict, lines, r2, srm2 = S.decision_memo(df, alpha, min_lift)
    icon = "✅" if verdict == "SHIP" else ("🚨" if "NOT TRUST" in verdict else "🟡")
    st.markdown(f"### {icon} {verdict}")
    for ln in lines:
        st.markdown(f"- {ln}")
    memo = f"# Experiment decision memo\n\n**Recommendation: {verdict}**\n\n" + "\n".join(f"- {l}" for l in lines) + \
           f"\n\n_Users: {r2['n_control']:,} control / {r2['n_variant']:,} variant. α = {alpha}. " \
           f"Smallest lift worth shipping: {min_lift} pp._\n"
    st.download_button("Download memo (Markdown)", memo, file_name="decision_memo.md")
    st.caption("A rule-based summary: SRM check, significance, practical size, segment differences and fading. "
               "Always add business context before deciding.")

st.divider()
st.caption("Built with Python, SciPy, Plotly and Streamlit. Simulated data only.")
