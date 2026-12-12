# Analysis plan

## 2026-12-12 · M1 specification

Freeze the event, windows and model before compiling the Ready Market series or estimating the
effect. The first case is the one-session Pakistan Stock Exchange closure on 9 November 2022 for
Allama Iqbal Day. The exchange announced it on 8 November. Its original November schedule
included trading on 9 November. [Closure notice](https://dps.psx.com.pk/download/attachment/197606-1.pdf) ·
[Original November schedule](https://www.psx.com.pk/psx/files/?file=196706-1.pdf)

### Outcome and windows

Use daily shares traded in the PSX Ready Market. Use trading dates in Karachi. The primary
outcome is the mean log-volume difference over the first three open sessions after the closure
compared with model predictions for normal trading. Report the three sessions before the closure
as a separate comparison. The announcement came during that pre-event window, and the
date alone cannot establish which trades followed the announcement. Exponentiate the contrasts
to report percentage differences in geometric mean daily volume.

Use the 20 scheduled trading sessions immediately before the three-session pre-event
window as the baseline. Reconcile expected sessions with the
[October schedule](https://www.psx.com.pk/psx/files/?file=193352-1.pdf) and the
[November schedule amendment](https://dps.psx.com.pk/download/attachment/197620-1.pdf).
For this case, the baseline is 7 October through 3 November, the pre-event dates are 4, 7
and 8 November, and the post-event dates are 10, 11 and 14 November. A missing or
nonpositive observation in any required session blocks the estimate.

### Model and identification

Fit ordinary least squares on baseline log volume with weekday indicators and a linear
calendar-time trend. The `closureimpact.design` graph treats weekday and calendar time as
common causes of closure exposure and volume. The adjustment set is the minimal
d-separator after removing arrows out of closure exposure. Anticipation is downstream of
the decision to close and is included in the effect without conditioning on it. The
single exchange fixes market identity.

The design assumes the baseline trend and weekday pattern would have held in the event
window without the closure. The national holiday may affect activity outside the exchange,
and coincident local news may move volume independently. With one closure and no comparison
exchange, the contrast is evidence about abnormal volume around the event and cannot isolate
the closure decision from these other changes.

### Uncertainty and validation

Use 95% Student-t prediction intervals for the average log-volume contrasts. Include
uncertainty about the estimated baseline and residual variation among the event sessions.
These intervals assume independent, homoskedastic errors with a normal distribution.
Report baseline residual dispersion and first-order autocorrelation. Report both window
estimates regardless of sign or significance, and apply the estimator to real data only
after known-effect recovery checks pass on synthetic data.

## 2026-12-12 · Source precision

The Ready Market series uses published market reports. Where a report gives only the market-wide
share count, the study uses that figure as a proxy. Its precision varies by publisher. The
event, windows, outcome scale and model follow the original specification.

## 2026-12-12 · Cross-exchange comparisons

Use the same baseline and event-window lengths on trading dates shared by the target and its
comparison markets. Candidate donors must have stayed open on the closure date. The adjusted
outcome is the change in the target log share count relative to the equal-weighted mean of
donor log share counts. Estimate the pre-event gap trend on baseline sessions and flag a
two-sided slope test with a p-value below 0.05. The test has limited power and the design
assumes the gap would have stayed stable and the closure did not affect donors. Inference
uses a Student-t interval with baseline and event noise under independent, comparable gaps.

The synthetic control uses nonnegative weights that sum to one. Fit the weights on the
first two thirds of the baseline after centering by the training means. Estimate the
typical gap, residual scale and fit error from the held-out baseline sessions. The
interval conditions on the fitted weights and assumes stable, independent gap errors.
Large held-out errors or exposure of the donors to the closure weaken the comparison.

## 2026-12-12 · Robustness and uncertainty

Use prior same-weekday dates as placebos. Use only dates whose entire fitting and
assessment windows precede the real pre-event window and avoid other registered
closures. Use verified open markets as placebo exchanges on the treatment date.
The rank probability uses the number of placebo contrasts at least as large in absolute
value as the observed contrast, with one added to both counts. Sparse or overlapping
placebos offer limited evidence. Refit comparison models after dropping each donor in turn.

Assess a binary unmeasured confounder with an absolute difference in prevalence between
the compared windows or a difference of differences in prevalence for matched designs.
The prevalence contrast times its possible log-volume effect bounds the absolute bias
under an additive log-scale model. Widen each end of the interval by that bound and report
the smallest magnitude of bias that would bring the original interval to zero.

Define the family of post-closure tests before inspecting, sorting or hiding rows.
Apply Holm correction to the whole family at the stated alpha level. The two-sided
model-based p-values use the sampling assumptions of the corresponding intervals.
Placebo probabilities and diagnostic tests each retain their own interpretations.

Fit the weekday-and-trend volume model on an initial span of ordinary sessions.
Use skpro lognormal distributions with log-scale dispersion from the fitted model.
Measure empirical 50%, 80% and 95% coverage on later ordinary sessions. The exact
binomial comparison assumes independent coverage hits. Use the 80% interval as the
primary calibration diagnostic and flag a binomial p-value below 0.05.

For volume accounting across markets, convert daily traded value to one currency.
Use an expected value for the closure day and a verified zero for the closed target.
Sum signed value gaps before and after the closure and on open comparison markets
within the supplied window. Subtract these from the target's expected closure-day
value. Interpret the remainder as unrecovered activity within this window and market
set. Market-level observations cannot trace individual orders or show permanent loss.

## 2026-12-12 · Multi-event specification

Use reviewed local schedules and daily cash-equities shares. A closure episode joins sessions
with the same notice, market, reason and classification when no trading occurs between them.
A donor must have traded on every recorded closure session. Weekends and other scheduled
closings remain distinct from unavailable observations. Preserve the source provenance and
report all candidates that could not be estimated.

Fit both comparison estimators on the 40 shared sessions immediately before the 10-session
lead window. Use that same baseline and donor set for the first 3 and first 10 shared open
sessions after each episode. Require support for both horizons and exclude episodes with a
second reviewed target closure within the analysis span. Anticipation that starts before
the lead window can affect the baseline. The comparison uses a target-donor gap in log
shares. Summaries by planned or surprise and by notice band describe the set of available
estimates, including flagged estimates. They do not identify an effect of advance notice.

Test each open donor's average log-volume contrast across the exact closure dates using
its own weekday-and-trend forecast. Fit it on 40 of the donor's sessions and reserve the
10 sessions directly preceding the episode. Apply Holm correction across all estimated
donor-episode anomalies at 0.05. Flag comparison estimates with a corrected donor anomaly.
A donor anomaly can also reflect shared news. Treat a missing donor check as inconclusive.
Report pre-trend, held-out fit and donor-deletion diagnostics. The last two use 0.10 in log
units as a descriptive threshold. Apply a separate Holm adjustment across all estimated
post-closure comparisons, including both horizons and both methods. The model intervals
assume baseline stability and independent errors. Group summaries have no separate causal
interpretation and are sensitive to event and data availability.
