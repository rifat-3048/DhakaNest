from .common import *
answers=[
('What is the contribution?','A controlled separation of structural retrieval, accessibility and price effects.','K10 retained 22.83% of the exhaustive ten; Location removal shifted homes 1.88 positions on average.','B10.retention; drop_location.mad','04','Not a new similarity algorithm.'),
('Is KNN required?','No for WSM maximization. It is a structural preference.','Mean cosine was 0.7871 at K10 and 0.7365 with the entire pool.','B10.cosine; Ball.cosine','03','Similarity is not preference evidence.'),
('Does it speed computation?','No in either harness.','Matched median latency was 23.45 ms at K10 versus 7.38 ms exhaustively.','time_10.ms.median; time_exhaustive.ms.median','11','600 warm repetitions per path; not web latency.'),
('Does retrieval exclude high scorers?','Yes.','K10 omitted 77.17% of exhaustive Top-10 placements and changed 27 first choices.','B10.retention; B10.top1','04','The reference is the objective only.'),
('Is K10 justified?','Only as a strict structural gate.','Returning ten of ten candidates fixed membership in 60 of 60 profiles.','C10.overlap10; B10.retrieved','03','No optimal K was identified.'),
('Would a larger pool help?','For objective preservation, yes.','K100 reduced the mean score gap from 0.0972 to 0.0136.','B10.loss; B100.loss','04','Structural similarity fell.'),
('Why penalize discounts?','Only to reward agreement with a prediction.','A 1% price cut decreased symmetric utility in 10,087 of 28,545 feasible pairs.','audit.json counts.price; counts.price_n','08','Fixed-estimate simulation, not market valuation.'),
('What changes under premium-only?','The one-sided rule removes the price reversal in the tested pairs.','At K50, mean monthly asking rent fell by BDT 1,197.50; K10 membership was unchanged.','E50_prem30.rent_change; E10_prem30.overlap10','07','Not evidence of household welfare.'),
('Do destination priorities change first choice?','Yes, including moderate transformations.','Equal and reversed priorities changed first choice for 7 and 8 of 40 multi-anchor scenarios.','multi_Dequal.top1; multi_Dreverse.top1','06','Twenty single-anchor cases were inactive.'),
('How influential is Location?','Largest average displacement, not largest first-choice effect.','Omitting Location changed 27 first choices versus 29 for agreement.','drop_location.top1; drop_rent_fairness.top1','05','Same ten homes.'),
('Is the offset effect specific to D03?','No; simulated masks also remove feasible options.','Conservative treatment of D03 removed 4,697 feasible pairs compared with 6,421 for simulated D10 loss.','destination-03.recovered; destination-10.recovered','12','Only D03 naturally lacked this field.'),
('Are families consistent?','Direction is consistent but magnitude varies.','K10 retention ranged from 14% to 32.5% across three families.','B10.retention.families','04','Only 20 scenarios per family.'),
('What can be inferred without labels?','Computational responsiveness and conditional compliance.','None of 112,800 repeated returned slots lay outside the independently checked eligible set.','verification/independent.json returned; profiles/*.json rows.*.violations','10','Slots include duplicate controls.'),
('Which claims need qualification?','Conditional correlation cannot establish complete agreement.','K10 and exhaustive shared-item tau was one in 40 defined comparisons, with 20 undefined.','B10.tau.mean; B10.tau.n','05','Orders restricted to intersections.'),
('Which decisions have evidence?','Separating hard constraints from soft ordering is testable.','Reversal changed ordering in 34 of 40 multi-anchor scenarios without changing Top-10 membership.','multi_Dreverse.changed; multi_Dreverse.overlap10','06','Fixed membership follows from K10.'),
('What should be reconsidered?','The shortlist cap and the price construct.','An exhaustive premium-only alternative changed 18 first choices and reduced mean returned rent by BDT 1,784.17.','Eall_prem30.top1; Eall_prem30.rent_change','07','Consider prospectively, not automatic adoption.'),
('What originality can be claimed?','The integrated Dhaka scenario analysis, not priority of invention.','Across 60 synthetic profiles, retrieval restricted membership while equalizing all criterion weights changed 10 first choices.','B10.retention; equal_W.top1','09','No independent human relevance inference.')]
def main():
    matrix=[]
    lines=['# Reviewer questions | evidence and suggested language','Evidence files relative to the results directory. Default statistic: profile mean.']
    for i,(q,answer,claim,metric,t,limit) in enumerate(answers,1):
        src='audit.json' if i==7 else 'verification/independent.json' if i==13 else 'statistics.json'
        sample={3:600,7:28545,9:40,12:3,13:112800,14:40,15:40}.get(i,60)
        exp=['BC','B','H','B','B','B','E','E','D','C','I','B','G','B','D','E','BF'][i-1]
        matrix.append(dict(id=i,question=q,statement=claim,experiment=exp,source=src,field=metric,n=sample,condition=answer,limit=limit,status='supported descriptively'))
        lines.append(f'## {i}. {q}\n{answer}\n\nSuggested wording: {claim}\n\nEvidence: {src}, {metric}; table S4-{t}. Limit: {limit}')
    save(D/'CLAIM_TO_EVIDENCE_MATRIX.json',matrix)
    (D/'REVIEWER_CONCERNS_AND_EVIDENCE.md').write_text('\n\n'.join(lines),encoding='utf8')
    (D/'REPRODUCIBILITY_INSTRUCTIONS.md').write_bytes((C/'README.md').read_bytes())
if __name__=='__main__':main()
