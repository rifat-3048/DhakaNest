# Mathematical Monotonicity Analysis

Hold all prediction inputs and non-price terms fixed. For valid positive maximum B, predicted rent p and asking rent r, let b and f denote raw priorities divided by the sum of active priorities. Budget L = max(0,1-r/B). It decreases with slope -1/B below B and is flat above. Optional minimum rent and maximum with flexibility govern eligibility, not the slope. The model feature schema excludes asking rent. Invalid predictions or budgets fail the input contract; no substitution is permitted.

With c=0.30, symmetric agreement is zero outside [p(1-c),p(1+c)], increases linearly to one at p and then decreases linearly. Premium-only replaces the entire lower branch by one. For U=C+bL+fF, the continuous symmetric derivative below p inside the agreement ramp is f/(cp) minus b/B if r<B, otherwise f/(cp). A reversal inside both ramps therefore requires fB>bcp. Above p inside the upper ramp subtract f/(cp) instead. Outside the ramps only Budget changes. At knots use one-sided differences. Zero f removes the reversal; zero b leaves the symmetric lower ramp unopposed. If all active weights are zero normalization is undefined and refused.

Production reads the stored percentage rounded to two decimals. For any feasible l<h, a reversal occurs exactly when f[F(h)-F(l)] > b[L(l)-L(h)]. Quantization creates plateaus and jumps; the derivative describes the unquantized model only. Since rounding and positive-part clipping preserve order, both premium-only terms are nonincreasing with price, so cheaper cannot reduce fixed-input utility. This does not compare different homes or a re-normalized universe. The four-component omission also has this property.

We rounded altered prices to paisa and recomputed both percentages from the fixed stored prediction. The ranking itself uses the frozen percentages. The raw counterfactual endpoint is the direction-inconsistent score change beyond 1e-12, including increases; eligible_sym additionally requires continued eligibility. All decreases stayed eligible; a 10% rise left 27,033. The 1% reduction replicated 10,087/28,545 symmetric reversals and zero premium reversals. S41-06 uses illustrative unquantized functions, not observed prices.

### Counterfactual pair counts

percent | n | eligible | symmetric | premium | eligible_sym
--- | --- | --- | --- | --- | ---
-10 | 28545 | 28545 | 11800 | 0 | 11800
-5 | 28545 | 28545 | 11770 | 0 | 11770
-2 | 28545 | 28545 | 11008 | 0 | 11008
-1 | 28545 | 28545 | 10087 | 0 | 10087
-0.5000 | 28545 | 28545 | 9110 | 0 | 9110
0.5000 | 28545 | 28399 | 7789 | 0 | 7753
1 | 28545 | 28379 | 6741 | 0 | 6711
2 | 28545 | 28191 | 6571 | 0 | 6515
5 | 28545 | 27780 | 9464 | 0 | 9360
10 | 28545 | 27033 | 10328 | 0 | 10169
