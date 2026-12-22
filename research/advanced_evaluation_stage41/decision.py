from .reports import *
def main():
    reuse={}
    for k,title in zip('ABCDEFGHIJ',['baseline','retrieval','displacement','destination','rent','weights','constraints','timing','metadata','cases']):
        reuse[k]=dict(topic=title,status='REUSED_VERIFIED' if k in 'AI' else 'RECOMPUTED_FOR_COMPARABILITY',
           scope={'A':'production M1 hashes and archived order; exact replay','I':'D03 reconstruction and offset evidence only','H':'new timing harness; historical latency excluded','F':'same seed and validated raw random vectors, newly ranked'}.get(k,'reference controls only; controlled ID ties, new methods and paired endpoints require new computation'),
           compatibility='Stage4 protected inventory and member checks, identical split and Policy B; original full feasible normalization. No historical pooling. See STAGE4_RECORD_RECONCILIATION.md.')
    reuse['integration']=dict(status='NEW_EXPERIMENT',scope='M1-M9 factorial, common objectives, recovery, independent checks')
    save(V/'STAGE4_REUSE_MATRIX.json',reuse)
    answers=[
    ('K10 is not necessary for this objective.','M1','retain10','Restricted retrieval excluded 77.67% of M7 Top-10 placements.'),
    ('Larger pools preserve more of this benchmark.','M5','retain10','At K100, symmetric retention reached 72.33%.'),
    ('Structural similarity improves on average.','7-1','cos','M7 lost 0.05064 cosine relative to M1.'),
    ('Direct scoring is practical here.','M7','warm','M7 median was 2.614 ms; not a web latency.'),
    ('Symmetry conflicts with affordability.','price-1','sym','10,087 reversals across 28,545 pairs.'),
    ('Premium-only is weakly monotone for fixed feasible inputs.','price-1','premium','Zero reversals at a 1% cut.'),
    ('A trade-off remains.','8-7','amenities','M8 lost 6.33 percentage points of preferred-amenity coverage.'),
    ('Benchmark removal changes outcomes beyond Budget.','9-8','top1','51/60 first choices changed.'),
    ('The system is location-responsive.','M8_equal','top1','9/40 winners changed after equalization.'),
    ('Retrieval is not necessary for destination effects.','M8_reverse','top1','20/40 winners changed on reversal.'),
    ('Direction is consistent for mean rent, not every profile.','8-7','rent','All three family means fell, 52/60 individual means fell.'),
    ('Objective optimality is guaranteed, not preference quality.','M7','gap','Exhaustive self-gap is zero by definition.'),
    ('Tie rules matter.','M1','tie_top1','Seven first choices changed; membership changed for all 60.'),
    ('Under a premium-avoidance objective evaluate direct M8.','M8','above','43.5% of M8 placements were above prediction.'),
    ('Narrow efficiency and quality claims.','M1','warm','M1 median 8.958 ms is slower than M7.')]
    claims=[]
    for i,(answer,k,f,evidence) in enumerate(answers,1):
        v=s[k][f]
        claims.append(dict(id=i,claim=answer,evidence=evidence,source='statistics.json',field=k+'.'+f,aggregate='median' if f=='warm' else 'sum' if k.startswith('price') else 'mean',n=v['n'],status='conditional development evidence only'))
    save(V/'CLAIM_TO_EVIDENCE_MATRIX.json',claims)
    decisions='\n\n'.join(f"{r['id']}. {r['claim']} {r['evidence']} [statistics.json: {r['field']}]" for r in claims)
    write('METHODOLOGICAL_DECISION_REPORT',decisions+"""

## Alternatives, not deployment instructions
A. Preserve M1 as the production reference. Strongest structural restriction, but only 22.33% retention and no demonstrated latency benefit.
B. M5 preserves 72.33% with 0.760 cosine; still a gate and still symmetric.
C. M6 keeps a moderate structural constraint and monotonic price term; mean BDT 20,212.50 versus 19,558.33 direct. K is not optimized.
D. M7 is the direct comparator if proximity to a prediction is the intended construct. It retains the price reversal.
E. M8 is the leading candidate if discounts should not hurt and premiums matter. It loses amenity coverage versus M7 and can repeat part of Budget's price emphasis.
F. M9 avoids reliance on predictions. It is fastest here and has the shortest mean modeled durations, but 92.67% of placements exceed predictions.
G. Retain differentiated alternatives for the paper. High confidence in fixed-input arithmetic, moderate confidence in these sample-specific trade-offs and no inference about user welfare. Independently assess preference constructs and estimate uncertainty before any authorized generalization test.""")
    old=read(D/'CLAIM_TO_EVIDENCE_MATRIX.json')
    review=['An interpretable comparison in Dhaka scenarios is supportable. Algorithmic priority, real-world effectiveness and scalable performance beyond this inventory are not. Objective agreement is circular as relevance evidence. Candidate normalization depends on which homes survive; synthetic geography, prediction-linked rent, related profiles and archived road times constrain external validity. Report direct and omission controls, model uncertainty and tie dependence. Below, historical evidence refers to original Stage 4 ties, not pooled with controlled estimates.']
    for row,j in zip(old,[9,1,4,2,1,2,5,7,10,9,10,11,12,13,8,14,15]):
        i=row['id']
        status='REQUIRES_EXTERNAL_EVIDENCE' if i in [5,17] else 'PARTIALLY_RESOLVED' if i in [1,2,6,7,11,12,16] else 'RESOLVED_WITH_EVIDENCE'
        r=claims[j-1]
        review.append(f"## {i}. {row['question']}\n{status}. {row['condition']} {row['statement']} Stage 4: research/results/advanced_evaluation_stage4_v1/{row['source']} ({row['field']}). {row['limit']}\n\nControlled context: {r['evidence']} statistics.json: {r['field']}.")
    write('CRITICAL_JOURNAL_REVIEW_STAGE41','\n\n'.join(review))
    write('CENTRAL_RESEARCH_CLAIM_ASSESSMENT',"""The proposed claim is defensible if personalized means responding to supplied priorities, and interpretable means exposing component arithmetic, not demonstrated human comprehension.

1. Conservative: In 60 synthetic Dhaka scenarios, an explicit eligibility and scoring pipeline combined stored model assessments and archived road times. All 540 primary outputs passed feasibility checks (INDEPENDENT_VERIFICATION.json); 223 uncertain pairs remained outside. This establishes software consistency, not real availability.
2. Strongest supported: With fixed constraints, reversing anchor priorities changed 20/40 exhaustive premium winners (T41-10), while mandatory K10 preserved only 24.83% of that objective's ten (T41-04). A one-sided rule removed 10,087 one-percent price-cut reversals (T41-07), but reduced preferred-amenity coverage by 6.33 points vs exhaustive symmetry (T41-08). The result distinguishes membership control, soft responsiveness and price monotonicity; it cannot identify human preference or a universally best architecture.
3. Future hypothesis only: Independent renters may prefer transparent, priority-sensitive premium scoring to structural gating. There are zero independent labels in this evaluation; M1's 0.787 versus M8's 0.736 cosine is countervailing evidence. Test blinded, independently sampled assessments and unseen scenarios with approval. Do not claim satisfaction, fair-market calibration or population effects.""")
    write('MANUSCRIPT_INTEGRATION_RECOMMENDATIONS',"""Methods: distinguish production replay from controlled ID ties. State the fixed normalization universe, stored rounding, provisional ORS policy and three distinct price constructs. Keep the original hybrid as a reference; present direct M7-M9 as research alternatives.

Results: pair T41-04 with S41-03, then S41-06 and 08 for price monotonicity and membership. Show S41-11 for responsiveness and S41-14 for latency. Report 540 primary outputs separately from 65,400 perturbation rows.

Discussion: state the 0.05064 cosine loss versus M1 for M7, the M8 amenity trade-off, the 7/60 K10 tie-dependent winners, and the limitations of synthetic families and model-derived prices. Drop any implication that reducing candidate count necessarily saves time.

Conclusion: the strongest claim is a computational distinction between admission, ordering and price response. Do not claim improved human relevance or market fairness. No paper edits performed.""")
    write('README',"""Start with STAGE41_SCIENTIFIC_FINDINGS.md and METHODOLOGICAL_DECISION_REPORT.md. Companion outputs sit under research/results/advanced_evaluation_stage41_v1 in the archive; scripts live under research/advanced_evaluation_stage41. Statistics are JSON keyed by method, later-earlier pair, or method_trial. top1 is a change fraction, not stability. Minutes are modeled. No held-out ranking or approval implied.""")
    write('REPRODUCIBILITY',"""Use a separate Windows checkout of commit 816f4328e34e6b22d2d5cca5f757a82d32cfe122 with the same protected artifacts, no Stage 4.1 output folders, and only this source package added. Do not unpack the evidence onto the working outputs. Check before.json and protocol versions. From root use backend/.venv/Scripts/python.exe -B -m research.advanced_evaluation_stage41.NAME. Replace NAME in sequence:

base; monitor engine resumed interrupt (expected child exit 73 after first checkpoint); recover (resume, continuous comparison and primary); monitor verify; monitor analysis; monitor tests; tables; plot (research/.venv-documents Python); monitor audit; monitor supplement; reports; decision; bundle after review. The original failed display audit compared dictionaries with different schemas. Its log remains; the corrected audit also checks sign counts. The controlled drill tests scientific rows and deterministic RNG, not timing identity. For an interrupted primary use monitor engine after checking the stop marker, resources and hashes. A stale or corrupt checkpoint must be investigated, never overwritten. Never remove a stop marker to bypass a guard.

Source verification uses the sealed Stage 4 inventory, inert settings and offline guards. Numerical threads limited to one. First call per method/profile is separated, not a fresh-process cold launch. Fixed narrative numbers describe this run; review after replication rather than reusing prose for changed data. Synthetic input data and provider responses remain in their original protected locations. Historical infrastructure and unrelated compiler, installation and deployment suites were outside scope.""")
if __name__=='__main__':main()
