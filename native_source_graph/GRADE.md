# Engineering grade — native interconnected source graph
See `grade.json` and individual source receipts. The native six-stage source
graph V9 and V17–V21 executes with the inherited R61/R99 packets and paired
downstream engine. Reference comparison covers two real 8,000-quote September
windows, different offsets and batch sizes. 557,922 policy comparisons match;
10,924,304 reference fields checked (floating-point tolerance for continuous
values, exact policy decisions). 23 source/downstream binary artifacts match
the protected prior producer per window. 30,000-quote native V9 incremental
run also matches 23 artifacts from the native V17–V21 intermediate control.

The comparable 8,000-quote wall rate rose from 314.40 to 487.86 quotes/s.
The 30,000-quote final candidate wall rate was 697.12 quotes/s (see JSON for
quote-advance-only rate). Separate reference-check runs intentionally include
both original and native calculations and are excluded from speed grading.
No 2,000 or 30,000 quotes/s end-to-end claim. The remaining original source
transport (particularly V10–V11 and upstream source clock/callback pipeline)
requires structural redesign; this checkpoint cannot authorize full-scale
training, live deployment, or a full nine-month compute projection. Quality
parity is scoped to these windows, not economic performance or any date.
No model fitting, no profit training, no directional training.
