"""Targeted source edits to the delivered manuscripts; all empirical blocks retained."""

from copy import deepcopy
import base64
import json
import re
from research.document_authoring.manuscripts import REFERENCES
from .common import ROOT, OLD, OUT, read, save, sha
from .equations import freeze

PLACEHOLDERS = [
    ["Author", "[AUTHOR FULL NAME]"], ["Student ID", "[STUDENT ID]"],
    ["Supervisor", "[SUPERVISOR NAME AND TITLE]"], ["Department", "[DEPARTMENT]"],
    ["Institution", "[UNIVERSITY / INSTITUTION]"]]

REPLACEMENTS = {
"Housing recommendation is not only a prediction problem.":
"Rental decisions combine non-negotiable requirements with trade-offs that are difficult to assess from neighborhood labels alone. A home can meet a rent ceiling and minimum room counts yet be impractical for a tenant's workplace, educational institution or another daily destination. Conversely, excluding a broad area before considering routes may remove otherwise feasible homes. The research problem is therefore not simply to predict a rent or retrieve similar attributes, but to make eligibility, multi-destination accessibility and preference aggregation inspectable in one workflow. DhakaNest addresses that problem through explicit tenant inputs rather than assuming a usable history of clicks or purchases. Whether this workflow improves human choices is a separate empirical question, not a consequence of its implementation. [E24-E27,E31]",
"The contributions are an integrated auditable decision-support architecture;":
"This study makes three bounded contributions. First, it specifies an end-to-end decision-support computation whose hard constraints, destination normalization, content shortlist and five-criterion utility can be reconstructed independently. Second, it introduces a provenance-preserving evaluation layer that distinguishes provider success, acceptable route quality and unresolved commute feasibility. Third, it reports controlled development evidence, including tie-matched ablations, prespecified perturbations and an adverse runtime comparison. The scientific contribution is this audited integration and analysis, not a new regression, nearest-neighbor or weighted-sum algorithm. The registered relevance and user-decision hypotheses remain distinct from the computational questions answered here. [E15-E22,E27]",
"RE-RecSys presents a real-estate pipeline organized around available behavioral history":
"Existing real-estate recommendation research spans behavioral personalization, explicit requirements and interactive decision support. RE-RecSys uses different recommendation strategies according to the available user history [1]; its operational setting differs from a cold-start tenant who directly states constraints. The real-estate survey [2] organizes these methodological and evaluation differences. HomeFinder Revisited [3] places reachability and multiple criteria within interactive housing choice, providing a close conceptual precedent but using trajectory-informed accessibility and a different evaluation setting. Taken together, these works motivate destination-aware explicit-preference search, while also preventing a claim that hybridization or accessibility-aware housing choice originates with DhakaNest. [E32]",
"Random Forest, XGBoost and CatBoost offer distinct regression mechanisms":
"The gap addressed here is the lack of an explicit evidence chain linking a practical Dhaka rental workflow to reproducible component behavior under route-quality uncertainty. Earlier systems and surveys do not supply a result for this inventory, elicitation scheme or provider snapshot. Random Forest, XGBoost and CatBoost [4-6] are therefore compared locally rather than ranked by reputation. Multi-objective recommendation research [9] motivates reporting the assumptions behind scalar trade-offs, and candidate-set evaluation research [10] motivates reporting the universe that each method can rank. The present evaluation consequently treats candidate compression, score agreement and order sensitivity as engineering observations, not substitutes for independent relevance. [E04-E10,E32]",
"The seven timing/comparison methods are full hybrid, exact-cosine/ID KNN,":
"The design separates retrieval, reranking and universe effects. The exact-cosine/ID KNN comparator measures the end-to-end neighbor rule, while the matched-production-shortlist control holds the retrieved candidates fixed when examining WSM reranking. WSM-all asks what changes when the same five components are applied without the shortlist; filter-order, area-first and seeded-random supply simpler controls on the same resolved universe. Criterion removals retain the production shortlist, renormalize the remaining weights and use a tie-matched no-removal reference. Thus a changed rank is not automatically attributed to a removed criterion when a tie rule or candidate set also changed. Constraint-removal, preferred-size and no-route variants remain separately named interventions. [E15-E16,E20]",
"The full hybrid's median 11.2619 ms exceeds WSM-all 2.9522 ms":
"The full hybrid's median 11.2619 ms exceeds WSM-all's 2.9522 ms on the frozen prepared inputs. This adverse comparison is part of the result, not an exception to discard. Cosine feature construction and neighbor selection add work, and the hybrid path also constructs responses, explanations and affordability fields; WSM-all follows a more direct scalar-ranking path. These code-path differences are documented, but their individual causal costs were not isolated by this timing design. The observation therefore neither proves an intrinsic disadvantage of all two-stage methods nor supports a speed advantage from the measured 97.6415% candidate reduction. It supports only the stated implementation-path comparison on this workload, not service latency, asymptotic scalability or an optimized deployment claim. [E15-E18]",
"The results support inspectability: route-quality uncertainty, hard constraints":
"The most defensible result is that the computation can be audited across stages. Acquisition success does not remove snap uncertainty; hard-filter eligibility does not imply high soft utility; and agreement with a frozen formula does not establish that the formula captures a tenant's welfare. The conservative policy's empty outputs and the metadata-aware policy's wider resolved set demonstrate a coverage-versus-evidence trade-off. They do not show that a policy yielding more candidates is scientifically more accurate. Choosing between those policies requires a justified treatment of missing offsets and access displacement, not optimization against favorable rankings. [E13-E16,E21-E22]",
"Budget semantics illustrate the distinction between a requirement and a preference:":
"KNN and WSM play different but coupled roles. The shortlist restricts which feasible homes can be returned, whereas WSM expresses compensatory preferences within that set. Their shared structural and amenity information means they are not independent evidence sources, and the study does not establish that ten candidates retain the most relevant homes. The fixed-shortlist ablations show that criteria influence order; invariant membership is a consequence of their design. Budget and fairness also encode different constructs: maximum-budget eligibility is distinct from affordability headroom, and symmetric prediction agreement penalizes substantial underpricing as well as overpricing. A strong historical rent-model test result cannot validate that normative choice or the relevance of a composite rank. [E08-E10,E16-E17,E20,E24-E26,E30]",
"Candidate-relative normalization also means Location scores can change with inventory,":
"Candidate-relative Location normalization makes scores conditional on the resolved inventory: changing the pool can alter normalized accessibility without changing a particular route. Additive WSM then permits compensation among criteria according to elicited priorities. These properties improve transparency because the assumptions are explicit, but they are not evidence of independent criteria, a universally meaningful utility scale or resistance to rank reversal. Any alternative normalization, shortlist size or fairness semantics would require prospective specification and a new evaluated version; this revision does not tune those choices after seeing development outcomes. [E22,E24-E25,E31]",
"DhakaNest integrates explicit rental constraints, multiple destinations, stored rent prediction":
"DhakaNest provides a reproducible integration of explicit dwelling constraints, multi-destination road-model accessibility, content-based retrieval and five-criterion ranking. The historical rent-model study supports the validation-selected XGBoost candidate's reported official-test accuracy; it does not establish the accuracy of the later production refit. The recommendation study supports computational consistency, bounded candidate reduction and sensitivity to route policy, criteria and ties on the development scenarios. Its timing result does not establish a hybrid speed advantage. These findings answer a narrower question than whether tenants receive superior recommendations, but constitute a concrete, auditable foundation for supervisor review. Independent relevance assessment, approved protocol choices and authorized final-held-out evaluation remain separate requirements for stronger conclusions. [E07-E10,E12-E27]",
}

INSERT_AFTER = {
"The contributions are an integrated auditable":
"The hybrid architecture is a testable design choice rather than a guarantee of benefit. Hard constraints prevent soft compensation from admitting an explicitly unsuitable home. Destination scoring addresses accessibility over the feasible road-model inventory; content KNN limits subsequent ranking to attribute-near candidates; WSM exposes the requested trade-offs among five criteria. The WSM-all and matched-shortlist controls are necessary precisely because the shortlist may discard desirable alternatives or add more cost than it saves. This rationale explains the architecture without assuming its superiority before evaluation. [E15-E18,E24-E25]",
"Provisional Policy B yields":
"Quality-policy sensitivity must be interpreted at two levels. The 30,000 physical route pairs form the provider-evidence domain, whereas the reported feasible, uncertain and violating totals are tenant-specific profile-listing pairs after hard filtering. A questioned route can affect several scenarios differently depending on the selected destinations and limits. Policy B's reduced uncertainty therefore changes the pool on which Location is normalized, not only whether a few journeys are accepted. The derived destination-03 separation supports a clearly caveated treatment of one missing provider field; it does not validate exact addresses, traffic duration or unmeasured access travel. [E12-E16]",
"The recommendation benchmark has":
"The grouped scenario split is appropriate for preventing near-copy need families from appearing in both development and final evaluation. Its cost is a restricted generalization claim: the observed 60 profiles represent three designed families, not an independent sample of Dhaka tenants. Common candidate universes and frozen method definitions make computational differences interpretable within that design, but cannot repair missing population representativeness. All final-held-out inputs were checked for integrity without ranking them or selecting a policy from their outcomes. [E15,E21-E22,E26]",
}


def clean(text):
    # Repair list punctuation without altering thousands separators or numbers.
    return re.sub(r"(?<=[A-Za-z)])[,](?=\d)", ", ", text)


def create():
    specs=freeze()
    changes=[]
    for name in ("report","paper"):
        original=read(OLD/"sources/v4"/(name+".content.json"))
        book=deepcopy(original)
        book["identification"]=PLACEHOLDERS
        book["edition"]="Revised supervisor-review edition; editable identification placeholders"
        book["subtitle"]=book["subtitle"].replace("Supervisor Review Edition", "Revised Supervisor Review Edition")
        blocks=[]; eq=0
        for index,old in enumerate(original["blocks"]):
            block=deepcopy(old)
            if old["type"]=="equation":
                block["equation_id"]=specs[eq]["id"]
                block["source"]=specs[eq]["meaning"]+" Source: "+specs[eq]["implementation"]
                eq+=1
            elif old["type"]=="paragraph":
                block["text"]=clean(old["text"])
                if name=="paper":
                    for prefix,new in REPLACEMENTS.items():
                        if old["text"].startswith(prefix): block["text"]=new
                # Reconstitute canonical bibliography strings WITHOUT passing
                # DOI tokens through prose-spacing normalization.
                match=re.match(r"^\[(\d+)\] ",old["text"])
                if match:
                    ref=int(match[1]);citation,url=REFERENCES[ref-1]
                    block["text"]=f"[{ref}] {citation} {url}"
            blocks.append(block)
            if block!=old:changes.append({"document":name,"original_block":index,"type":old["type"],"before":old.get("text",old.get("source")),"after":block.get("text",block.get("source"))})
            if name=="paper" and old["type"]=="paragraph":
                for prefix,text in INSERT_AFTER.items():
                    if old["text"].startswith(prefix):
                        blocks.append({"type":"paragraph","text":text})
                        changes.append({"document":name,"after_original_block":index,"type":"insertion","reason":"Argument/design interpretation, not a new empirical result","after":text})
        assert eq==12
        # Explicit notation table is explanatory, not an empirical table.
        position=next(i for i,b in enumerate(blocks) if b["type"]=="heading" and "Recommendation" in b["text"] and b["level"]==1)+2
        blocks.insert(position,{"type":"table","caption":"Notation and units used consistently in Equations (1)-(12)",
          "headers":["Symbol","Definition and unit"],"rows":[
              ["i; q; D_q", "Listing; tenant profile; selected destination set"],
              ["I_q; C_q; K", "Resolved commute-feasible inventory; KNN shortlist; effective shortlist count"],
              ["r_i; B; r-hat_i", "Advertised rent; maximum rent budget; stored predicted rent (BDT/month)"],
              ["b_i; c_i; a_i; a*", "Bedrooms; bathrooms; floor area and preferred area (square feet)"],
              ["t_id; M_d; v_d", "Provider seconds; optional commute limit in minutes; destination importance"],
              ["x_i; s_iq", "20-dimensional content vector; unitless cosine similarity"],
              ["L_i; B_i; P_i; A_i; F_i", "Unitless Location, Budget, Space, Amenities and model-based Rent Fairness components"],
              ["p_j; w_j; S_i", "Priority1-5; normalized criterion weight; final unitless WSM score"],
              ["d_id; n_d; rho; T_i; E_i", "One-way km; travel days/month; BDT/km; travel cost and monthly spend (BDT/month)"]],
          "source":"E24-E25,E30-E31; equivalent notation, not changed methodology"})
        book["blocks"]=blocks
        save(OUT/"sources"/(name+".content.json"),book)
    registry=read(OLD/"figure_registry.json")
    for key,item in registry.items():
        if key.startswith("original_"):
            label=key.removeprefix("original_").replace("_"," ")
            label=label.replace("xgboost","XGBoost").replace("catboost","CatBoost").replace("random forest","Random Forest")
            unit="Boosting iterations are counts; the log-target curves show MAE in log-rent units, not BDT." if "log target learning curve" in label else "Original axis units and training/validation distinctions are retained."
            item["caption"]=label[0].upper()+label[1:]+". "+unit+" Reproduced unchanged from the historical ML workspace; no new model fitting."
    save(OUT/"figure_registry.json",registry)
    save(OUT/"revision_changes.json",changes)
    save(OUT/"references.json",[{"number":i,"citation":citation,"url":url} for i,(citation,url) in enumerate(REFERENCES,1)])
    save(OUT/"identification_evidence.json",{"status":"No authoritative submission author/supervisor/institution record found in inspected repository documentation or ML manifests",
        "notebook_display_names":"Notebook execution metadata are not treated as official submission identity or institutional affiliation",
        "editable_fields":PLACEHOLDERS,"supervisor_review_status_retained":True})
    rechecks=[]
    for name,local in (("production","ml/evidence/manifests/final_production_manifest.json"),("official_test","ml/evidence/metrics/xgboost_official_test_metrics.json")):
        value=read(OUT/"drive_recheck"/(name+".json"))
        data=base64.b64decode(value["payload_base64"]).decode("utf-8-sig") if value.get("payload_base64") else value["content"]
        if json.loads(data)!=read(ROOT/local): raise ValueError("Live Drive source disagreement")
        rechecks.append({"source":name,"url":value["url"],"matches_local":True,"local_sha256":sha(ROOT/local)})
    save(OUT/"ML_provenance_recheck.json",{"live_manifest_rechecks":rechecks,
        "five_original_notebooks":"Original connector-byte transports, parsed equality and source hashes retained in version1/source_reconciliation.json; revalidated by integrity checkpoint",
        "original_figure_bytes_unchanged":all(sha(OLD/item["png"])==sha(OUT/item["png"]) for item in registry.values())})
    print("Targeted revision complete; original empirical tables, metrics and visual bytes unchanged")


if __name__=="__main__":create()
