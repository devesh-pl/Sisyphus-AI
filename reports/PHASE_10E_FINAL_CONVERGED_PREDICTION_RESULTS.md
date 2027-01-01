# Corrected predictions

The estimators minimize sample-weight-normalized multinomial negative log likelihood with a ridge penalty on non-intercept coefficients. Training means and population standard deviations determine feature scaling, with transformed features clipped at six standard deviations. The historical procedure records the gradient before update 450. Its class weights are divided out of held-out softmax odds. The corrected BFGS fits use the same partitions, weights and ridge penalty, with Armijo backtracking and a recomputed gradient infinity norm at most 0.0000001. An absent cause has an unbounded negative intercept in the full parameterization. Its limiting probability is zero. Optimizing over the observed causes estimates the same objective infimum. Intercepts are identifiable only up to a common additive shift. No finite coefficient for an absent class is estimated.

The historical principal gain was 0.00007570. The corrected B7 and B8 scores are 0.00320217 and 0.00312612. Positive gain denotes lower mean squared error with history. Each interval resamples layouts 10,000 times with held-out predictions fixed. Separate scenario refits assess changes to the training population. The intervals omit training-estimation uncertainty.

All engaged decisions. Historical gain 0.00007570, corrected gain 0.00007605, conditional 95% interval [0.00004893, 0.00010659].

Without SmolLM2 Dungeon. Historical gain -0.00000152, corrected gain 0.00000026, conditional 95% interval [-0.00000027, 0.00000090].

After decision five. Historical gain -0.00000028, corrected gain 0.00000179, conditional 95% interval [0.00000004, 0.00000401].

After decision ten. Historical gain -0.00000296, corrected gain 0.00000045, conditional 95% interval [-0.00000003, 0.00000110].

Three exclusion or later-decision point estimates changed sign. Removing SmolLM2 Dungeon leaves an interval spanning zero. After decision five the decision-weighted interval is narrowly positive, while the equal-layout interval spans zero. After decision ten both intervals span zero. These exploratory comparisons share layouts and decisions. They support neither a general stopping rule nor an independently validated predictive effect.
