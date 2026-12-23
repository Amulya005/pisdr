# Effectiveness uncertainty

The primary comparison in [the frozen protocol](../docs/phase13_protocol.md) failed the superiority criterion. Lower-tail CVaR made zero attempts and tied the best simple baseline, no action. The difference and both paired limits were zero. It avoided 512.4 simulated loss units versus greedy (95% interval 321.59 to 704.71) across the equal-weight grid but gave up 1,798.8 units at nominal effectiveness.

## What is uncertain

The classifier estimates p, the probability of positive recorded excess after assigning cancellations zero. For offer j let m be mean positive excess capped at its recoverable duration, estimated by schedule on training orders. Nominal success s is assumed, never learned. If the true multiplier is u, predicted net value is

    u * s * p * (5*m + 1) - fee - 1

Every attempt pays its fee. Zero days saved incurs another unit. One saved day is worth five arbitrary units. Basic has fee 2, cap 1 and s=0.6. Premium has fee 5, cap 3 and s=0.8. There is no empirical success log. Neither calibration nor classifier disagreement estimates u. A positive-value action requires u above (fee + 1)/(s*p*(5*m+1)), infinite for a zero denominator. Feasibility and competing uses can still rule it out.

## What each policy solves

* Expected maximizes nominal net by multiple-choice dynamic programming within the current batch. Greedy takes positive net per fee, skipping conflicts. Severity substitutes direct boosted regression of capped days for p times m. Schedule uses duration-specific risk and capped means with calibration tuning. Prior disables tuning. None refuses all.
* Abstain requires nominal predicted net of at least one unit before optimization. Lower assumes half nominal efficacy. Mean uses 0.75, the mean of the five common multipliers 0.25 through 1.25 in 0.25 steps.
* CVaR maximizes average net over the worst 40% of these five equally weighted efficacy scenarios. Every feasible portfolio is monotone in the common multiplier, so the exact tail objective uses 0.375. This concerns uncertainty in expected outcomes, excluding Bernoulli noise. Even always-late premium orders can yield at most 0.375 times 0.8 times 16 minus 6, which is negative. Basic also loses at its maximum. Abstention follows from the assumptions alone.
* Robust maximizes minimum predicted net across paired basic/premium multipliers (0.5,1), (1,0.5), (0.75,0.75). This different uncertainty set tests asymmetric outages. Only three actions survived. Including a joint zero scenario forces no action under maximin.
* Minimax minimizes maximum shortfall from the scenario-specific best feasible forecast portfolio for this batch. The difference of optimal value and a fixed plan is convex in the common multiplier, so endpoints 0.25 and 1.25 suffice. Binary variables select at most one option per order. A continuous variable bounds each scenario shortfall. Robust uses the same formulation with zero offsets.
* Paced releases resources gradually. See [timing](intervention_timing.md). No optimizer is claimed optimal across unknown future arrivals.

## Evaluation

The true multiplier is applied after decisions. Conditional on historical excess D, savings replace p*m by min(D,cap) and p by the positive-delay indicator. The reported regret compares against a separate daily oracle with all arrivals, actual D, the evaluated success probabilities and identical windows and limits. The solver never sees these quantities during planning. Oracle value is integrated over success, independent of random draws. No action may have large regret under this clairvoyant benchmark.

The 5,000 paired bootstrap samples resample calendar weeks jointly across policies after averaging scenarios per day. Intervals in phase13_intervals.csv use reference minus other, and total belongs to other. Edge weeks are partial. These pointwise intervals condition on model fits, history and assumed grid, omit longer dependence and do not adjust for multiple comparisons or baseline selection. The equal-weight grid is a stress convention. Because savings are affine for fixed decisions, grid means equal the 0.75 scenario. They do not estimate a real-world distribution.
