from .base import *
write('XGBOOST_METHODOLOGY_AND_INTERPRETATION',"""## Regression model
A size increment can have different rental implications by location and room configuration. Trees represent these interactions without imposing a common price per square foot. Let y denote recorded monthly BDT, z=log(1+y), x the five predictors, and F_t(x)=F_{t-1}(x)+eta f_t(x), starting from a constant margin. Each tree assigns leaf q(x) with value w_q. The rent estimate is exp(F)-1 with the historical nonnegative guard. This is a conditional log-scale reference, not a price guarantee.

## Derivation versus configured choices
For half squared loss l=(F-z)^2/2 the regularized objective sums l across records and Omega(f)=gamma T + lambda sum(w_j^2)/2 across trees of T leaves (L1 zero here). With current gradients g_i=F_i-z_i and Hessians h_i=1, the unshrunk tree increment minimizes sum_i[g_i f_i + h_i f_i^2/2]+Omega. This second-order expansion is exact for squared error. For leaf j sum gradients and Hessians as G_j,H_j. Differentiation gives w*_j=-G_j/(H_j+lambda). Splitting parent P into L,R gains

    0.5 [G_L²/(H_L+lambda) + G_R²/(H_R+lambda) - G_P²/(H_P+lambda)] - gamma.

Shrinkage eta scales the fitted contribution. Histogram candidates approximate split search; child Hessian threshold and depth constrain complexity even with zero gamma. This derivation does not imply MAE optimization, quantile loss, causal modeling or calibrated uncertainty.

## Archived implementation
Numerical floor area (sq ft), bedrooms and bathrooms use median imputation. Broad and pooled micro areas use mode imputation and sparse indicators; support pooling precedes partitioning, a transductive limitation. Candidate XGBoost reg:squarederror, hist, depth 7, child weight 10, eta .06, row .85, column .7, lambda 1, alpha and gamma 0. Grouped five-fold search on training, validation log MAE stopping (patience 75, cap 3000, best zero-based 467). Final comparison used BDT MAE, then RMSE and R². See T5-04, candidate best_parameters.json and winner_selection_manifest.json.

CatBoost handles categorical features natively and uses sequential boosting. RF averages randomized trees rather than fitting additive gradient corrections. XGBoost led validation MAE 3,571.57 vs 3,635.50 and 3,721.74, but CatBoost led median error and rents through 30k. Official selected-candidate test MAE 3,193.69 does not measure the refit. M8 compares asking rent to predicted rent rather than to a user's budget. Because that prediction is the denominator, underestimation can create apparent premiums. This is a model-relative signal, not ground truth. See T5-05 through 10 and T5-16.""")
write('MODEL_SELECTION_DECISION_REPORT',"""**Decision B: small aggregate advantage with meaningful segment dependence.** A is defensible only for the original validation objective. C holds descriptively in several bands. D has limited support: RF beats CatBoost on RMSE and leads one band. E applies to a general population winner, not the historical selection.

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
15. Use split-specific signed, relative and log errors, recorded/predicted ratios and grouped prediction bins. See handoff. No production switch recommended.""")
claims=["XGBoost achieved the lowest historical validation MAE.","XGBoost achieved the lowest historical test MAE.","XGBoost consistently outperformed both competing methods.","XGBoost performed reliably across all rental segments.","The selected model explains a substantial proportion of historical rent variation.","The model accurately estimates current Dhaka rental prices.","The model provides a useful advertised-rent reference.","The model identifies unfairly priced properties.","The predicted-rent criterion adds computational information beyond Budget.","Model-based premium scoring can improve affordability.","Model predictions remain reliable when transferred to the synthetic recommendation inventory."]
facts=[
('Supported','validation','T5-05','3571.57 < 3635.50 < 3721.74','CatBoost has smaller median loss','XGBoost minimized historical validation MAE.'),
('Unsupported','test','T5-06','3193.69 for one model','No matched competitors','Only selected XGBoost was tested here.'),
('Unsupported','validation','T5-07','1154 wins vs CatBoost','1135 losses','Average loss favored XGBoost, not uniformly.'),
('Unsupported','validation','T5-09','45646 MAE over 100k','28 cases; sparse tail','Errors varied by price band.'),
('Supported','test','T5-06','R² 0.9001','P95 error 9476; not causal','Historical test R² was 0.9001.'),
('Unsupported','test','T5-06','2291 historical records','No current leases or time validation','Contemporary accuracy remains unknown.'),
('Partially supported','test','T5-18 and 06','3194 vs 5389 MAE','Not independent contracts','The candidate improved historical MAE over simple references.'),
('Unsupported','test','T5-16','103 zero utilities','Labels absent; error can create premiums','Utility measures model-relative premium only.'),
('Supported','development','Stage 4.1 T41-08 8-7','30% first-choice change','Not a relevance test or proof of independence','Adding the premium criterion changed outputs in this comparison.'),
('Partially supported','development','Stage 4.1 T41-08 8-7','-1784.17 mean list BDT','Synthetic asks, no observed expenditure','Mean recommended asking rent decreased in this development contrast.'),
('Unsupported','inventory','T5-19','micro TV 0.905','Production refit and no external targets','Transfer requires independent validation.')]
pop={'validation':'2289 matched historical validation rows, three candidates','test':'2291 official historical XGBoost candidate test rows','development':'60 synthetic development profiles, production-linked assessments','inventory':'2500 synthetic properties, production-linked assessments'}
matrix=[dict(claim=c,status=s,population=pop[k],evidence=e,numbers=n,counterevidence_and_limits=l,recommended=w,avoid=c if s!='Supported' else 'Generalizing this result to all Dhaka rentals or independent utility') for c,(s,k,e,n,l,w) in zip(claims,facts)]
check(len(matrix)==11)
atomic(D/'STAGE5_CLAIM_TO_EVIDENCE_MATRIX.json',matrix)
write('STAGE5_CLAIM_TO_EVIDENCE_MATRIX','\n\n'.join('## '+r['claim']+'\n\n'+'\n'.join('- '+k+': '+v for k,v in list(r.items())[1:]) for r in matrix))
review="""Data credibility|N|Are recorded asks leases? 15,248 valid rows (T5-01); restrict to historical proxies until linked contracts exist.
Selection|N|Who was sampled? 28,800 raw rows are not a probability sample; publish flow, seek frame and inclusion weights.
Time|N|Does it hold today? No temporal holdout in the three splits; obtain dated transactions.
Geography|P|Coverage uniform? Only 17 test broad areas reach 30; show T5-11 and avoid locality claims.
Leakage|C|Training-only vocabulary? 190 validation support decisions change (T5-02); repeat pooling within folds in a new study.
Duplicates|P|Independent properties? Zero overlapping groups but 1459 feature matches in test (dependence CSV); obtain dwelling IDs.
Validation|P|Unbiased comparison? 2289 validation rows also inform stopping; label retrospective.
Test independence|P|Untouched? One access recorded after lock (lineage); chronology is not an access audit.
Selection bias|C|Winner generalizes? Only one official test candidate; require fresh comparison.
References|P|Trivial comparisons? Five training anchors T5-18; add hedonic alternatives in future.
Search parity|P|Equal effort? 18 vs 15 draws, different feature handling; compare pipelines not algorithms in isolation.
Metrics|R|Does R² hide scale? T5-06 MAE 3194 and T5-14 tolerances address scale, not economic welfare.
Uncertainty|P|Independent errors? 2083 validation groups; conditional intervals T5-08 omit fitting variation.
Segments|P|Uniform? Eight bands T5-09 include only 28 top validation cases; no subgroup superiority inference.
Tail influence|R|Do large rents dominate? 85 drive 78.43% of net contrast T5-10; preserve primary analysis.
Explainability|P|Causal attribution? 197 micro indicators T5-17; descriptive importance only.
Economic meaning|N|Unfair prices? 103 zero utilities T5-16 lack independent judgments; collect valuation evidence.
Deployment attribution|R|Same estimator? 12957 refit rows and distinct hashes in lineage; exclude production accuracy claim.
Synthetic transfer|N|Does overlap suffice? 12 micro labels and TV .905 T5-19; obtain external labels.
Reproduction|P|Can metrics be replicated? 9158 saved outputs independently checked; no training replay or audit of original collection."""
statuses=dict(N='REQUIRES_NEW_DATA',R='RESOLVED_WITH_EVIDENCE',P='PARTIALLY_RESOLVED',C='REQUIRES_ADDITIONAL_COMPUTATION')
audit=[dict(issue=a,status=statuses[b],challenge_and_response=c) for a,b,c in (x.split('|') for x in review.splitlines())]
atomic(D/'review.json',audit)
write('CRITICAL_JOURNAL_REVIEW_STAGE5','\n\n'.join('### '+r['issue']+' | '+r['status']+'\n'+r['challenge_and_response'] for r in audit))
write('MANUSCRIPT_INTEGRATION_RECOMMENDATIONS',"""Use T5-05 and T5-06 separately. State the selection rule, matched n, error units, hyperparameter search differences and the transductive vocabulary. Report the conditional contrast intervals alongside median error and the low-rent reversal. Reserve the premium result for sensitivity discussion; contextualize the synthetic ranking contrast separately. Do not equate R² with percentage accuracy or infer fair pricing, current market validity, user welfare or deployment performance. See the claim matrix for sentence-level wording. No paper edits.""")
h=D/'stage51_handoff'
note="""**Ready for scenario design, not calibrated deployment inference.** STAGE51_ERROR_PROPAGATION_INPUTS.json contains 9,158 rows (3 x 2,289 matched validation plus 2,291 XGBoost test); never pool splits or count matched candidates as independent. Use the embedded dictionary and source hashes. Bands end at 10/15/20/30/40/60/100k BDT inclusive. Group and area are historical, not synthetic identities. T5-09, 11 and 13 give counts; sparse strata need explicit fallback reporting.

After separate authorization, freeze development candidate sets, weights and route inputs. Specify independent listing perturbations versus common area or global shocks, reuse a listing draw across profiles, and contrast systematic upward/downward bias. Use prediction-decile empirical recorded/predicted ratios as hypothetical reference multipliers, not forecast intervals. For simulated prediction relative to recorded value the orientation reverses. Avoid conditioning on inaccessible true rent. Keep the test sensitivity separate and compare supported strata to broad pooled scenarios. Recompute premium utility with rounding, monitor zero crossings, paired top-10 overlap, first-choice changes, rent, budget use, accessibility and missing coverage. Resample at profile or shared shock level as appropriate. Report Monte Carlo variability separately from external validity.

Production refit has no linked independent residuals; no matched competitor test, building/time identifiers, human judgments or validated transport law. Micro TV .905. Historical errors cannot be assigned as actual errors on synthetic listings. No authorization or execution implied."""
write('STAGE51_EXPERIMENT_RECOMMENDATIONS',note)
import shutil
shutil.copyfile(D/'STAGE51_EXPERIMENT_RECOMMENDATIONS.md',h/'STAGE51_EXPERIMENT_RECOMMENDATIONS.md')
for stem in ['REGRESSION_CALIBRATION','GEOGRAPHIC_ERROR_ANALYSIS','RENT_SEGMENT_PERFORMANCE']:
    shutil.copyfile(D/(stem+'.csv'),h/(stem+'.csv'))
atomic(h/'STAGE51_HANDOFF_CHECKSUMS.json',{p.name:sha(p) for p in h.iterdir()})
