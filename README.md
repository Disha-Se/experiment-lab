# 🧪 Experiment Lab

**An interactive A/B testing playground.** Design an experiment, run the statistics, and watch how tests go wrong: sample ratio mismatch, underpowered tests, segment fishing, novelty effects and the peeking trap.

**Live demo:** _[Streamlit link]_

> All data is **synthetic**, generated from a "true" effect that you set with sliders, so you can check whether the analysis recovers the truth. You can also upload your own CSV (`group`, `converted`, optional `revenue`, `date`, `device`, `source`, `user_type`).

## Scenario
An e-commerce app tests a new checkout flow on 100,000 users. Does it increase conversion?

## What's inside
| Tab | What it teaches |
|---|---|
| 📋 Health check | Sample ratio mismatch (SRM): is the split really 50/50? |
| 🎯 Result | Conversion lift, confidence interval, p-value, and revenue per user (Welch t-test + bootstrap) |
| 🧩 Segments | Lift by device/source/user type, with Holm correction for multiple comparisons |
| 📅 Over time | Daily and cumulative lift: spotting novelty effects |
| 🧮 Sample size & power | How many users you need, and how power grows with sample size |
| 🎲 Peeking trap | Simulates thousands of A/A tests to show how checking early inflates false positives |
| 🔮 Bayesian view | P(variant is better), expected loss, credible interval |
| 📝 Decision memo | Auto-written ship / don't-ship recommendation, downloadable |

## What the default experiment shows
| Question | Finding |
|---|---|
| Overall result | 8.01% → 8.31% (+0.30 pp, 95% CI −0.04 to +0.64), **p = 0.082: not significant** |
| Bayesian view | 96% probability the variant is better, yet the frequentist test is inconclusive (different questions) |
| By device | Mobile **+0.70 pp** (p = 0.0006, Holm 0.0011); desktop −0.36 pp (not significant) |
| Over time | Lift fades: +0.62 pp in the first half, −0.02 pp in the second (novelty effect) |
| Early stopping | The cumulative result looked "significant" on 7 of 14 days, which would have tempted an early ship |
| Tracking bug | With the SRM toggle on, the test shows a fake **+1.6 pp** win, and the SRM check flags it (variant share 46%) |
| Peeking | Checking 10 times and stopping at the first "significant" result gives ~19% false positives instead of 5% |
| Planning | Detecting +0.5 pp on an 8% baseline needs ~47,500 users per group |

**Recommendation from the memo:** inconclusive overall; the effect is concentrated on mobile and fading, so run longer and consider a mobile-only rollout.

## Methods
Two-proportion z-test (pooled SE for p-value, unpooled for the CI) · chi-square SRM test · Welch t-test + bootstrap for revenue · Holm-Bonferroni correction · Beta-Binomial Bayesian model · closed-form sample-size and power · Monte Carlo A/A simulation.

## Run it
```bash
pip install -r requirements.txt
streamlit run app/app.py
```
`sample_experiment.csv` is the default scenario if you want to upload it or load it into PostgreSQL (`sql/experiment_analysis.sql`).

## Project structure
```
src/generate.py   synthetic experiment generator
src/stats.py      all the statistics, from first principles
app/app.py        Streamlit app
sql/              SQL for analysing an experiment table
docs/             study guide, LinkedIn plan
```

## Limitations and next steps
- Synthetic data follows my assumptions; real experiments have messier metrics and interference between users.
- Next: sequential testing (e.g. alpha spending), CUPED variance reduction, guardrail metrics.

**Author:** Disha Sejpal
