# Stage5 Claim To Evidence Matrix

## XGBoost achieved the lowest historical validation MAE.

- status: Supported
- population: 2289 matched historical validation rows, three candidates
- evidence: T5-05
- numbers: 3571.57 < 3635.50 < 3721.74
- counterevidence_and_limits: CatBoost has smaller median loss
- recommended: XGBoost minimized historical validation MAE.
- avoid: Generalizing this result to all Dhaka rentals or independent utility

## XGBoost achieved the lowest historical test MAE.

- status: Unsupported
- population: 2291 official historical XGBoost candidate test rows
- evidence: T5-06
- numbers: 3193.69 for one model
- counterevidence_and_limits: No matched competitors
- recommended: Only selected XGBoost was tested here.
- avoid: XGBoost achieved the lowest historical test MAE.

## XGBoost consistently outperformed both competing methods.

- status: Unsupported
- population: 2289 matched historical validation rows, three candidates
- evidence: T5-07
- numbers: 1154 wins vs CatBoost
- counterevidence_and_limits: 1135 losses
- recommended: Average loss favored XGBoost, not uniformly.
- avoid: XGBoost consistently outperformed both competing methods.

## XGBoost performed reliably across all rental segments.

- status: Unsupported
- population: 2289 matched historical validation rows, three candidates
- evidence: T5-09
- numbers: 45646 MAE over 100k
- counterevidence_and_limits: 28 cases; sparse tail
- recommended: Errors varied by price band.
- avoid: XGBoost performed reliably across all rental segments.

## The selected model explains a substantial proportion of historical rent variation.

- status: Supported
- population: 2291 official historical XGBoost candidate test rows
- evidence: T5-06
- numbers: R² 0.9001
- counterevidence_and_limits: P95 error 9476; not causal
- recommended: Historical test R² was 0.9001.
- avoid: Generalizing this result to all Dhaka rentals or independent utility

## The model accurately estimates current Dhaka rental prices.

- status: Unsupported
- population: 2291 official historical XGBoost candidate test rows
- evidence: T5-06
- numbers: 2291 historical records
- counterevidence_and_limits: No current leases or time validation
- recommended: Contemporary accuracy remains unknown.
- avoid: The model accurately estimates current Dhaka rental prices.

## The model provides a useful advertised-rent reference.

- status: Partially supported
- population: 2291 official historical XGBoost candidate test rows
- evidence: T5-18 and 06
- numbers: 3194 vs 5389 MAE
- counterevidence_and_limits: Not independent contracts
- recommended: The candidate improved historical MAE over simple references.
- avoid: The model provides a useful advertised-rent reference.

## The model identifies unfairly priced properties.

- status: Unsupported
- population: 2291 official historical XGBoost candidate test rows
- evidence: T5-16
- numbers: 103 zero utilities
- counterevidence_and_limits: Labels absent; error can create premiums
- recommended: Utility measures model-relative premium only.
- avoid: The model identifies unfairly priced properties.

## The predicted-rent criterion adds computational information beyond Budget.

- status: Supported
- population: 60 synthetic development profiles, production-linked assessments
- evidence: Stage 4.1 T41-08 8-7
- numbers: 30% first-choice change
- counterevidence_and_limits: Not a relevance test or proof of independence
- recommended: Adding the premium criterion changed outputs in this comparison.
- avoid: Generalizing this result to all Dhaka rentals or independent utility

## Model-based premium scoring can improve affordability.

- status: Partially supported
- population: 60 synthetic development profiles, production-linked assessments
- evidence: Stage 4.1 T41-08 8-7
- numbers: -1784.17 mean list BDT
- counterevidence_and_limits: Synthetic asks, no observed expenditure
- recommended: Mean recommended asking rent decreased in this development contrast.
- avoid: Model-based premium scoring can improve affordability.

## Model predictions remain reliable when transferred to the synthetic recommendation inventory.

- status: Unsupported
- population: 2500 synthetic properties, production-linked assessments
- evidence: T5-19
- numbers: micro TV 0.905
- counterevidence_and_limits: Production refit and no external targets
- recommended: Transfer requires independent validation.
- avoid: Model predictions remain reliable when transferred to the synthetic recommendation inventory.
