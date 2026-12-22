# Xgboost Methodology And Interpretation

## Regression model
A size increment can have different rental implications by location and room configuration. Trees represent these interactions without imposing a common price per square foot. Let y denote recorded monthly BDT, z=log(1+y), x the five predictors, and F_t(x)=F_{t-1}(x)+eta f_t(x), starting from a constant margin. Each tree assigns leaf q(x) with value w_q. The rent estimate is exp(F)-1 with the historical nonnegative guard. This is a conditional log-scale reference, not a price guarantee.

## Derivation versus configured choices
For half squared loss l=(F-z)^2/2 the regularized objective sums l across records and Omega(f)=gamma T + lambda sum(w_j^2)/2 across trees of T leaves (L1 zero here). With current gradients g_i=F_i-z_i and Hessians h_i=1, the unshrunk tree increment minimizes sum_i[g_i f_i + h_i f_i^2/2]+Omega. This second-order expansion is exact for squared error. For leaf j sum gradients and Hessians as G_j,H_j. Differentiation gives w*_j=-G_j/(H_j+lambda). Splitting parent P into L,R gains

    0.5 [G_L²/(H_L+lambda) + G_R²/(H_R+lambda) - G_P²/(H_P+lambda)] - gamma.

Shrinkage eta scales the fitted contribution. Histogram candidates approximate split search; child Hessian threshold and depth constrain complexity even with zero gamma. This derivation does not imply MAE optimization, quantile loss, causal modeling or calibrated uncertainty.

## Archived implementation
Numerical floor area (sq ft), bedrooms and bathrooms use median imputation. Broad and pooled micro areas use mode imputation and sparse indicators; support pooling precedes partitioning, a transductive limitation. Candidate XGBoost reg:squarederror, hist, depth 7, child weight 10, eta .06, row .85, column .7, lambda 1, alpha and gamma 0. Grouped five-fold search on training, validation log MAE stopping (patience 75, cap 3000, best zero-based 467). Final comparison used BDT MAE, then RMSE and R². See T5-04, candidate best_parameters.json and winner_selection_manifest.json.

CatBoost handles categorical features natively and uses sequential boosting. RF averages randomized trees rather than fitting additive gradient corrections. XGBoost led validation MAE 3,571.57 vs 3,635.50 and 3,721.74, but CatBoost led median error and rents through 30k. Official selected-candidate test MAE 3,193.69 does not measure the refit. M8 compares asking rent to predicted rent rather than to a user's budget. Because that prediction is the denominator, underestimation can create apparent premiums. This is a model-relative signal, not ground truth. See T5-05 through 10 and T5-16.
