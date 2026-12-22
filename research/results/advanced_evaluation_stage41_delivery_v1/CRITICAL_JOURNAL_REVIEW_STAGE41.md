# Critical Journal Review Stage41

An interpretable comparison in Dhaka scenarios is supportable. Algorithmic priority, real-world effectiveness and scalable performance beyond this inventory are not. Objective agreement is circular as relevance evidence. Candidate normalization depends on which homes survive; synthetic geography, prediction-linked rent, related profiles and archived road times constrain external validity. Report direct and omission controls, model uncertainty and tie dependence. Below, historical evidence refers to original Stage 4 ties, not pooled with controlled estimates.

## 1. What is the contribution?
PARTIALLY_RESOLVED. A controlled separation of structural retrieval, accessibility and price effects. K10 retained 22.83% of the exhaustive ten; Location removal shifted homes 1.88 positions on average. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (B10.retention; drop_location.mad). Not a new similarity algorithm.

Controlled context: 9/40 winners changed after equalization. statistics.json: M8_equal.top1.

## 2. Is KNN required?
PARTIALLY_RESOLVED. No for WSM maximization. It is a structural preference. Mean cosine was 0.7871 at K10 and 0.7365 with the entire pool. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (B10.cosine; Ball.cosine). Similarity is not preference evidence.

Controlled context: Restricted retrieval excluded 77.67% of M7 Top-10 placements. statistics.json: M1.retain10.

## 3. Does it speed computation?
RESOLVED_WITH_EVIDENCE. No in either harness. Matched median latency was 23.45 ms at K10 versus 7.38 ms exhaustively. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (time_10.ms.median; time_exhaustive.ms.median). 600 warm repetitions per path; not web latency.

Controlled context: M7 median was 2.614 ms; not a web latency. statistics.json: M7.warm.

## 4. Does retrieval exclude high scorers?
RESOLVED_WITH_EVIDENCE. Yes. K10 omitted 77.17% of exhaustive Top-10 placements and changed 27 first choices. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (B10.retention; B10.top1). The reference is the objective only.

Controlled context: At K100, symmetric retention reached 72.33%. statistics.json: M5.retain10.

## 5. Is K10 justified?
REQUIRES_EXTERNAL_EVIDENCE. Only as a strict structural gate. Returning ten of ten candidates fixed membership in 60 of 60 profiles. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (C10.overlap10; B10.retrieved). No optimal K was identified.

Controlled context: Restricted retrieval excluded 77.67% of M7 Top-10 placements. statistics.json: M1.retain10.

## 6. Would a larger pool help?
PARTIALLY_RESOLVED. For objective preservation, yes. K100 reduced the mean score gap from 0.0972 to 0.0136. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (B10.loss; B100.loss). Structural similarity fell.

Controlled context: At K100, symmetric retention reached 72.33%. statistics.json: M5.retain10.

## 7. Why penalize discounts?
PARTIALLY_RESOLVED. Only to reward agreement with a prediction. A 1% price cut decreased symmetric utility in 10,087 of 28,545 feasible pairs. Stage 4: research/results/advanced_evaluation_stage4_v1/audit.json (audit.json counts.price; counts.price_n). Fixed-estimate simulation, not market valuation.

Controlled context: 10,087 reversals across 28,545 pairs. statistics.json: price-1.sym.

## 8. What changes under premium-only?
RESOLVED_WITH_EVIDENCE. The one-sided rule removes the price reversal in the tested pairs. At K50, mean monthly asking rent fell by BDT 1,197.50; K10 membership was unchanged. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (E50_prem30.rent_change; E10_prem30.overlap10). Not evidence of household welfare.

Controlled context: M8 lost 6.33 percentage points of preferred-amenity coverage. statistics.json: 8-7.amenities.

## 9. Do destination priorities change first choice?
RESOLVED_WITH_EVIDENCE. Yes, including moderate transformations. Equal and reversed priorities changed first choice for 7 and 8 of 40 multi-anchor scenarios. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (multi_Dequal.top1; multi_Dreverse.top1). Twenty single-anchor cases were inactive.

Controlled context: 20/40 winners changed on reversal. statistics.json: M8_reverse.top1.

## 10. How influential is Location?
RESOLVED_WITH_EVIDENCE. Largest average displacement, not largest first-choice effect. Omitting Location changed 27 first choices versus 29 for agreement. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (drop_location.top1; drop_rent_fairness.top1). Same ten homes.

Controlled context: 9/40 winners changed after equalization. statistics.json: M8_equal.top1.

## 11. Is the offset effect specific to D03?
PARTIALLY_RESOLVED. No; simulated masks also remove feasible options. Conservative treatment of D03 removed 4,697 feasible pairs compared with 6,421 for simulated D10 loss. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (destination-03.recovered; destination-10.recovered). Only D03 naturally lacked this field.

Controlled context: 20/40 winners changed on reversal. statistics.json: M8_reverse.top1.

## 12. Are families consistent?
PARTIALLY_RESOLVED. Direction is consistent but magnitude varies. K10 retention ranged from 14% to 32.5% across three families. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (B10.retention.families). Only 20 scenarios per family.

Controlled context: All three family means fell, 52/60 individual means fell. statistics.json: 8-7.rent.

## 13. What can be inferred without labels?
RESOLVED_WITH_EVIDENCE. Computational responsiveness and conditional compliance. None of 112,800 repeated returned slots lay outside the independently checked eligible set. Stage 4: research/results/advanced_evaluation_stage4_v1/verification/independent.json (verification/independent.json returned; profiles/*.json rows.*.violations). Slots include duplicate controls.

Controlled context: Exhaustive self-gap is zero by definition. statistics.json: M7.gap.

## 14. Which claims need qualification?
RESOLVED_WITH_EVIDENCE. Conditional correlation cannot establish complete agreement. K10 and exhaustive shared-item tau was one in 40 defined comparisons, with 20 undefined. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (B10.tau.mean; B10.tau.n). Orders restricted to intersections.

Controlled context: Seven first choices changed; membership changed for all 60. statistics.json: M1.tie_top1.

## 15. Which decisions have evidence?
RESOLVED_WITH_EVIDENCE. Separating hard constraints from soft ordering is testable. Reversal changed ordering in 34 of 40 multi-anchor scenarios without changing Top-10 membership. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (multi_Dreverse.changed; multi_Dreverse.overlap10). Fixed membership follows from K10.

Controlled context: 51/60 first choices changed. statistics.json: 9-8.top1.

## 16. What should be reconsidered?
PARTIALLY_RESOLVED. The shortlist cap and the price construct. An exhaustive premium-only alternative changed 18 first choices and reduced mean returned rent by BDT 1,784.17. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (Eall_prem30.top1; Eall_prem30.rent_change). Consider prospectively, not automatic adoption.

Controlled context: 43.5% of M8 placements were above prediction. statistics.json: M8.above.

## 17. What originality can be claimed?
REQUIRES_EXTERNAL_EVIDENCE. The integrated Dhaka scenario analysis, not priority of invention. Across 60 synthetic profiles, retrieval restricted membership while equalizing all criterion weights changed 10 first choices. Stage 4: research/results/advanced_evaluation_stage4_v1/statistics.json (B10.retention; equal_W.top1). No independent human relevance inference.

Controlled context: M1 median 8.958 ms is slower than M7. statistics.json: M1.warm.
