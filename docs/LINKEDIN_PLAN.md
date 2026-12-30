# LinkedIn plan: Experiment Lab (4 weekly posts, link revealed in Week 4)

Suggested Thursdays: **14 Jan, 21 Jan, 28 Jan, 4 Feb**. Series tag: **#ExperimentLab**.
Keep the repo private until Week 4. Link goes in the first comment on reveal day. State "simulated data" in every post.

## Week 1 (14 Jan), Part 1/4: The test that said "ship it"... and shouldn't have
**Visual:** a slide with big text: "8.01% → 8.31%" and "96% chance it's better ✅ ... p = 0.08 ❌".
> My A/B test showed a 3.8% lift. A Bayesian model said there's a 96% chance the new design is better.
>
> The classic significance test said p = 0.08: not significant.
>
> So… do you ship? 🤔
>
> I've been building a simulator to explore exactly this, with simulated checkout data for 100K users. Over 4 weeks I'll share the traps hiding inside "the numbers look good".
>
> Part 1/4. The full thing goes live in Week 4.
>
> What would you do with this result? Ship, wait, or investigate?
>
> #ExperimentLab #ABTesting #DataScience #Statistics

## Week 2 (21 Jan), Part 2/4: The bug that looked like a win
**Visual:** side-by-side: "+1.6 pp lift, p ≈ 0" and "Variant share: 46.25% 🚨".
> My simulated test showed a huge win: +1.6 percentage points, p-value basically zero. 🎉
>
> It was fake. 🙃
>
> I had injected a tracking bug that silently dropped some non-converting users from the variant group. The giveaway: the traffic split was 46/54 instead of 50/50.
>
> That's called **sample ratio mismatch**, and it makes any result invalid. It's one of the most common (and most ignored) causes of wrong experiment conclusions.
>
> Always check the split before you look at the result.
>
> Have you ever caught an SRM in the wild?
>
> Part 2/4. Next: the peeking trap.
>
> #ExperimentLab #ABTesting #DataQuality

## Week 3 (28 Jan), Part 3/4: Checking the test every day
**Visual:** the bar chart "Test once ~5%" vs "Peek and stop early ~19%".
> I ran thousands of A/A tests, where there is NO real difference. 🧪
>
> If you test once at the end, ~5% show up as "winners" (the promised error rate).
>
> If you check 10 times and stop at the first "significant" result, **~19%** do.
>
> Same data. Same test. Nearly 4x the false wins, just from peeking.
>
> In my default experiment the cumulative result looked significant on 7 of 14 days. Stopping early would have meant shipping on a lift that was already fading.
>
> Part 3/4. The app goes live next week 👀
>
> Does your team have a rule about when to stop a test?
>
> #ExperimentLab #ABTesting #Statistics #DataScience

## Week 4 (4 Feb), Part 4/4: The reveal
**Visual:** 45-60 second screen recording: turn on the SRM bug → red alert; go to Peeking trap → drag the slider; open the Decision memo.
> It's live. 🧪
>
> **Experiment Lab**: an interactive A/B testing playground where you design an experiment, analyse it, and watch how tests go wrong.
>
> Inside:
> 📋 SRM health check
> 🎯 Lift, confidence intervals, p-values, revenue
> 🧩 Segments with multiple-testing correction
> 📅 Novelty-effect detection
> 🧮 Sample size & power calculator
> 🎲 The peeking trap, simulated
> 🔮 Bayesian view
> 📝 An auto-written ship / don't-ship memo
>
> What I learned:
> 1. Check the split before the result
> 2. "Significant" is not "worth shipping"
> 3. Slice the data and something will look significant by luck
> 4. Decide when to stop before you start
>
> All data is simulated. App + code in the first comment 👇
>
> #ExperimentLab #ABTesting #DataScience #OpenToWork
**First comment:** "Live app: [link] | Code: [GitHub]. Try turning on the tracking bug and watch the SRM alert fire!"

## Reveal-day checklist
- [ ] Repo public, app deployed and tested on your phone
- [ ] Add to Featured + CV
- [ ] CV line: "Built Experiment Lab, an interactive A/B testing simulator covering SRM checks, power analysis, Holm-corrected segment analysis, Bayesian inference and peeking-bias simulation. [link]"
