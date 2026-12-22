# Model Selection Decision Report

**Decision B: small aggregate advantage with meaningful segment dependence.** A is defensible only for the original validation objective. C holds descriptively in several bands. D has limited support: RF beats CatBoost on RMSE and leads one band. E applies to a general population winner, not the historical selection.

1. Yes: validation MAE determined selection (T5-05).
2. On matched cases XGBoost leads CatBoost by BDT 63.93 and RF by 150.17.
3. These are 1.76% and 4.03%; practical importance depends on application loss, with no validated minimum benefit.
4. Only the RF contrast excludes zero under conditional group resampling (T5-08).
5. Above 60k accounts for 78.43% of the net CatBoost margin.
6. Through 30k CatBoost wins by 9.34 BDT; through 60k XGBoost by 14.32.
7. CatBoost MedAE 1,621.41 is lowest. It also narrowly leads RMSLE (.17302 vs .17326).
8. XGBoost leads overall RMSE, P95 and maximum validation error, not every upper band.
9. All three win at least one rent band; no uniform winner.
10. Negative test mean bias but positive median is consistent with a tail effect, not proof of systematic log-induced bias.
11. Broad historical reference only: the training area/bedroom median test MAE is 5,389.36 versus 3,193.69.
12. Neither lease outcomes nor independent value judgments support fairness labels.
13. No: refitting changes model and preprocessing hashes.
14. A new property-disjoint and time-separated comparison of fixed artifacts with training-only transformations is needed.
15. Use split-specific signed, relative and log errors, recorded/predicted ratios and grouped prediction bins. See handoff. No production switch recommended.
