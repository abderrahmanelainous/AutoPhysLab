# Scientific methodology

Each scaling experiment measures a single input x and response y. The working family is y = a x^p with a preregistered exponent. The scale estimate is the mean of y/x^p, appropriate for the instrument's proportional Gaussian noise model. Each subsequent trial is predicted with the preceding fit. Relative RMSE uses the measured response as denominator. In-sample MAE and RMSE are reported separately.

A support decision requires six trials, a three-trial checkpoint, more than one quarter of the transformed control range covered, and relative prediction RMSE at most 5%. A six-trial error above 15% can trigger one exploratory log-log exponent revision while budget remains. Reusing data for revision limits the final verdict to inconclusive. These operational thresholds are a teaching design, not a calibrated sequential significance test.

For the pendulum the small-angle estimate of gravity is (2π/a)². For cooling the estimate of the decay rate is −log(a)/10. Fixed nonzero amplitude produces a small systematic pendulum bias. The trajectory is noise-free and the summary measurement has seeded noise. All initial samples count against the budget.
At prespecified three-trial checkpoints the original model also reports a Student-t interval for the mean of y/x^p. A Bonferroni correction across the planned checkpoints controls the familywise error under the registered scaling and independent Gaussian ratio assumptions. The interval is suppressed after exponent revision.
