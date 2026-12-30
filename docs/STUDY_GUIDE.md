# Study Guide: Experiment Lab (A/B testing)

```bash
pip install -r requirements.txt
streamlit run app/app.py
```
Spend time in the app: change the sliders, turn the SRM toggle on, and watch what changes in each tab.

## 1. Your 30-second pitch
> "A/B tests fail in predictable ways: broken traffic splits, underpowered tests, slicing the data until something looks
> significant, effects that fade, and checking results early. I built an interactive app that simulates an experiment with a
> known truth, runs the full analysis, and demonstrates each failure mode with numbers."

## 2. Concepts in plain English
| Concept | Plain answer |
|---|---|
| **A/B test** | Randomly split users into control and variant, change one thing, compare an outcome. |
| **Null hypothesis** | "There is no real difference." We ask: how surprising is our data if that were true? |
| **p-value** | The chance of seeing a difference at least this big if there were truly no effect. It is NOT the probability the variant is better. |
| **Significance level (α)** | The false-alarm rate we accept, usually 5%. |
| **Confidence interval** | The range of true lifts consistent with our data. If it crosses 0, "no effect" is still plausible. |
| **Statistical vs practical significance** | A tiny lift can be significant with huge data but not worth shipping. Hence the "smallest lift worth shipping". |
| **Power** | Chance of detecting a real effect of a given size. Low power → real wins look "not significant". |
| **MDE** | Minimum detectable effect: the smallest lift you design the test to catch. |
| **SRM** | Sample ratio mismatch: group sizes differ from the planned split. Signals a bug; results are invalid. |
| **Multiple comparisons** | Test 20 segments and one will look significant by luck. Holm correction controls this. |
| **Heterogeneous effects** | The change helps some users and hurts others (here: mobile vs desktop). |
| **Novelty effect** | Users react to something new, then behave normally again. Lift fades. |
| **Peeking** | Checking repeatedly and stopping at the first p < 0.05. This inflates false positives far above 5%. |
| **Bayesian view** | Gives "probability variant is better" using a prior. Easier to explain but doesn't remove peeking or SRM issues. |
| **Why Welch's t-test for revenue?** | Revenue is skewed and groups may have different variances; Welch doesn't assume equal variance. |

## 3. Numbers to know (default scenario)
- Overall: 8.01% → 8.31% (+0.30 pp), 95% CI −0.04 to +0.64, **p = 0.082**.
- Mobile +0.70 pp (Holm p = 0.0011). Desktop −0.36 pp (not significant).
- First-half lift +0.62 pp, second-half −0.02 pp: novelty.
- SRM bug scenario: fake +1.6 pp lift; variant share 46.25%; SRM p ≈ 0.
- Peeking: ~19% false positives with 10 looks (vs ~5%).
- Needed users: ~47,500 per group to detect +0.5 pp on an 8% baseline.

## 4. Interview questions
1. Your A/B test shows p = 0.04. Do you ship? (check SRM, effect size, CI, power, segments, how many looks)
2. What does a p-value actually mean? What doesn't it mean?
3. How do you decide the sample size before a test? What inputs do you need?
4. What is SRM and what would you do if you found it?
5. A PM keeps checking the test daily and wants to stop when it's significant. What do you say?
6. Overall result is flat but mobile is up and desktop is down. What do you do? (avoid cherry-picking: pre-register segments, correct for multiple tests, consider rollout by segment)
7. What is a novelty effect and how would you detect it?
8. Frequentist vs Bayesian: when would you prefer each?
9. Why is the confidence interval more useful than the p-value alone?
10. Conversion went up but revenue per user didn't. How do you interpret that?
11. What are guardrail metrics? (metrics that must not get worse: latency, refunds, churn)
12. How would you handle users who appear in both groups? (randomise by user id, not session)

## 5. Practice tasks
1. Set both true lifts to 0. How often do you still see "significant" results across seeds 1-20? (about 1 in 20 is expected)
2. Set users to 10,000. What happens to the CI and the verdict? Explain why.
3. Turn the SRM bug on. Which tabs still "look fine"?
4. In the Peeking tab, move checks from 1 to 30. Describe the curve.
5. Upload `sample_experiment.csv` and reproduce one number by hand using the formulas in `src/stats.py`.

## 6. Be honest about how you built it
Say you built it with AI assistance and then studied and extended it. Be ready to derive a z-test and sample size on a whiteboard.
