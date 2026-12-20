# Reviewer questions | evidence and suggested language

Evidence files relative to the results directory. Default statistic: profile mean.

## 1. What is the contribution?
A controlled separation of structural retrieval, accessibility and price effects.

Suggested wording: K10 retained 22.83% of the exhaustive ten; Location removal shifted homes 1.88 positions on average.

Evidence: statistics.json, B10.retention; drop_location.mad; table S4-04. Limit: Not a new similarity algorithm.

## 2. Is KNN required?
No for WSM maximization. It is a structural preference.

Suggested wording: Mean cosine was 0.7871 at K10 and 0.7365 with the entire pool.

Evidence: statistics.json, B10.cosine; Ball.cosine; table S4-03. Limit: Similarity is not preference evidence.

## 3. Does it speed computation?
No in either harness.

Suggested wording: Matched median latency was 23.45 ms at K10 versus 7.38 ms exhaustively.

Evidence: statistics.json, time_10.ms.median; time_exhaustive.ms.median; table S4-11. Limit: 600 warm repetitions per path; not web latency.

## 4. Does retrieval exclude high scorers?
Yes.

Suggested wording: K10 omitted 77.17% of exhaustive Top-10 placements and changed 27 first choices.

Evidence: statistics.json, B10.retention; B10.top1; table S4-04. Limit: The reference is the objective only.

## 5. Is K10 justified?
Only as a strict structural gate.

Suggested wording: Returning ten of ten candidates fixed membership in 60 of 60 profiles.

Evidence: statistics.json, C10.overlap10; B10.retrieved; table S4-03. Limit: No optimal K was identified.

## 6. Would a larger pool help?
For objective preservation, yes.

Suggested wording: K100 reduced the mean score gap from 0.0972 to 0.0136.

Evidence: statistics.json, B10.loss; B100.loss; table S4-04. Limit: Structural similarity fell.

## 7. Why penalize discounts?
Only to reward agreement with a prediction.

Suggested wording: A 1% price cut decreased symmetric utility in 10,087 of 28,545 feasible pairs.

Evidence: audit.json, audit.json counts.price; counts.price_n; table S4-08. Limit: Fixed-estimate simulation, not market valuation.

## 8. What changes under premium-only?
The one-sided rule removes the price reversal in the tested pairs.

Suggested wording: At K50, mean monthly asking rent fell by BDT 1,197.50; K10 membership was unchanged.

Evidence: statistics.json, E50_prem30.rent_change; E10_prem30.overlap10; table S4-07. Limit: Not evidence of household welfare.

## 9. Do destination priorities change first choice?
Yes, including moderate transformations.

Suggested wording: Equal and reversed priorities changed first choice for 7 and 8 of 40 multi-anchor scenarios.

Evidence: statistics.json, multi_Dequal.top1; multi_Dreverse.top1; table S4-06. Limit: Twenty single-anchor cases were inactive.

## 10. How influential is Location?
Largest average displacement, not largest first-choice effect.

Suggested wording: Omitting Location changed 27 first choices versus 29 for agreement.

Evidence: statistics.json, drop_location.top1; drop_rent_fairness.top1; table S4-05. Limit: Same ten homes.

## 11. Is the offset effect specific to D03?
No; simulated masks also remove feasible options.

Suggested wording: Conservative treatment of D03 removed 4,697 feasible pairs compared with 6,421 for simulated D10 loss.

Evidence: statistics.json, destination-03.recovered; destination-10.recovered; table S4-12. Limit: Only D03 naturally lacked this field.

## 12. Are families consistent?
Direction is consistent but magnitude varies.

Suggested wording: K10 retention ranged from 14% to 32.5% across three families.

Evidence: statistics.json, B10.retention.families; table S4-04. Limit: Only 20 scenarios per family.

## 13. What can be inferred without labels?
Computational responsiveness and conditional compliance.

Suggested wording: None of 112,800 repeated returned slots lay outside the independently checked eligible set.

Evidence: verification/independent.json, verification/independent.json returned; profiles/*.json rows.*.violations; table S4-10. Limit: Slots include duplicate controls.

## 14. Which claims need qualification?
Conditional correlation cannot establish complete agreement.

Suggested wording: K10 and exhaustive shared-item tau was one in 40 defined comparisons, with 20 undefined.

Evidence: statistics.json, B10.tau.mean; B10.tau.n; table S4-05. Limit: Orders restricted to intersections.

## 15. Which decisions have evidence?
Separating hard constraints from soft ordering is testable.

Suggested wording: Reversal changed ordering in 34 of 40 multi-anchor scenarios without changing Top-10 membership.

Evidence: statistics.json, multi_Dreverse.changed; multi_Dreverse.overlap10; table S4-06. Limit: Fixed membership follows from K10.

## 16. What should be reconsidered?
The shortlist cap and the price construct.

Suggested wording: An exhaustive premium-only alternative changed 18 first choices and reduced mean returned rent by BDT 1,784.17.

Evidence: statistics.json, Eall_prem30.top1; Eall_prem30.rent_change; table S4-07. Limit: Consider prospectively, not automatic adoption.

## 17. What originality can be claimed?
The integrated Dhaka scenario analysis, not priority of invention.

Suggested wording: Across 60 synthetic profiles, retrieval restricted membership while equalizing all criterion weights changed 10 first choices.

Evidence: statistics.json, B10.retention; equal_W.top1; table S4-09. Limit: No independent human relevance inference.