# Numerical convergence audit

The estimators minimize sample-weight-normalized multinomial negative log likelihood with a ridge penalty on non-intercept coefficients. Training means and population standard deviations determine feature scaling, with transformed features clipped at six standard deviations. The historical procedure records the gradient before update 450. Its class weights are divided out of held-out softmax odds. The corrected BFGS fits use the same partitions, weights and ridge penalty, with Armijo backtracking and a recomputed gradient infinity norm at most 0.0000001. An absent cause has an unbounded negative intercept in the full parameterization. Its limiting probability is zero. Optimizing over the observed causes estimates the same objective infimum. Intercepts are identifiable only up to a common additive shift. No finite coefficient for an absent class is estimated.

The archived diagnostic exceeded 0.0001 in 960 fits. The corrected analysis contains 960 sensitivity fits with maximum gradient residual 9.99982592e-08. Absent causes occurred in 960 fits. The nonparametric prevalence scenario requires no optimization.

[Per-fit diagnostics](../outputs/phase-10e/final/completion/convergence/fit-diagnostics.json)
