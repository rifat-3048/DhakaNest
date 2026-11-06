"""Equivalent typeset formulas: vector PDF glyphs and structured editable OMML."""

import hashlib
import os
from copy import deepcopy
from lxml import etree as X
from .common import OUT, save, sha
os.environ.setdefault("MPLCONFIGDIR", str(OUT / "runtime/matplotlib"))
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["mathtext.fontset"] = "stix"
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties
from reportlab.platypus import Flowable
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

NS = "http://www.w3.org/1998/Math/MathML"
XSL = "C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL"


def element(tag, *children, text=None):
    value = X.Element("{" + NS + "}" + tag)
    if text is not None: value.text = str(text)
    for child in children: value.append(child)
    return value


def i(value): return element("mi", text=value)
def n(value): return element("mn", text=value)
def o(value): return element("mo", text=value)
def row(*values): return element("mrow", *values)
def sub(value, index): return element("msub", i(value), i(index))
def sup(value, power): return element("msup", value, n(power))
def frac(a, b): return element("mfrac", a, b)
def par(*a): return row(o("("), *a, o(")"))
def absolute(a): return row(o("|"), a, o("|"))
def fun(name, *args):
    result = [i(name), o("(")]
    for j, value in enumerate(args):
        if j: result.append(o(","))
        result.append(value)
    return row(*result, o(")"))
def sum_(index, term):
    if " in " in index:
        variable, domain = index.split(" in ")
        domain = sub(domain[0],domain[1:]) if len(domain)==2 else i(domain)
        index = row(i(variable),o("\u2208"),domain)
    else:
        index=i(index)
    return row(element("munder", o("\u2211"), index), term)
def norm(a): return element("msub",row(o("\u2016"),a,o("\u2016")),n(2))
def clip(a): return fun("clip", a, n(0), n(1))


def specifications():
    # Each line has an explicit LaTeX and MathML representation of the SAME
    # frozen formula. Source/edge-case annotations are retained in the ledger.
    result = []
    def add(key, latex, math, meaning, authority):
        if len(latex) != len(math): raise ValueError("Equation line mismatch")
        result.append({"id": key, "latex_lines": latex,
            "mathml_lines": [X.tostring(v, encoding="unicode") for v in math],
            "meaning": meaning, "implementation": authority})
    add("eligibility", [r"r_{\min}\leq r_i\leq B(1+f/100),\qquad b_i\geq b_{\min},\quad c_i\geq c_{\min}"],
        [row(sub("r","min"),o("\u2264"),sub("r","i"),o("\u2264"),i("B"),par(n(1),o("+"),frac(i("f"),n(100))),o(","),sub("b","i"),o("\u2265"),sub("b","min"),o(","),sub("c","i"),o("\u2265"),sub("c","min"))],
        "Advertised monthly rents and B are BDT; f is percent. Omit an absent lower bound. Additional canonical, date, amenity and optional area constraints remain mandatory as described in the text.",
        "backend/app/services/recommendation_service.py:filter_recommendation_candidates; research/nohuman_stage21/adapter.py")
    add("commute", [r"\operatorname{Feasible}(i,q)\ \Longleftrightarrow\ t_{id}\leq 60M_d\quad\forall d\in D_q\ \mathrm{with\ a\ limit}"],
        [row(fun("Feasible",i("i"),i("q")),o("\u21d4"),sub("t","id"),o("\u2264"),n(60),sub("M","d"),o("\u2200"),i("d"),o("\u2208"),sub("D","q"),element("mtext",text=" with a limit"))],
        "Quality-resolved candidates only. t is provider seconds and M is the supplied minute limit; absent limits impose no cutoff. Review-required quality remains unknown before this predicate.",
        "research/ors_integration/adapter.py:feasibility; backend/app/services/recommendation_service.py:apply_commute_routes")
    add("accessibility", [r"\ell_{id}=1-\frac{t_{id}-t_d^-}{t_d^+-t_d^-}\quad(t_d^+>t_d^-)",r"L_i=\frac{\sum_{d\in D_q}v_d\ell_{id}}{\sum_{d\in D_q}v_d}"],
        [row(sub("\u2113","id"),o("="),n(1),o("-"),frac(row(sub("t","id"),o("-"),element("msubsup",i("t"),i("d"),o("-"))),row(element("msubsup",i("t"),i("d"),o("+")),o("-"),element("msubsup",i("t"),i("d"),o("-"))))),
         row(sub("L","i"),o("="),frac(sum_("d in Dq",row(sub("v","d"),sub("\u2113","id"))),sum_("d in Dq",sub("v","d"))))],
        "t_d^- and t_d^+ are destination-specific min/max seconds over resolved commute survivors before KNN; ell=1 when the range is constant. v is elicited destination importance; L is unitless.",
        "research/ors_integration/adapter.py:check_access; backend/app/services/recommendation_service.py:score_destination_access")
    add("features", [r"\mathbf{x}_i=\left[\nu(\mathbf{x}^{\mathrm{type}}_i),\nu(\mathbf{x}^{\mathrm{furn}}_i),\nu(\mathbf{x}^{\mathrm{struct}}_i),\nu(\mathbf{x}^{\mathrm{amen}}_i)\right]"],
        [row(sub("x","i"),o("="),o("["),fun("nu",sub("x","i,type")),o(","),fun("nu",sub("x","i,furn")),o(","),fun("nu",sub("x","i,struct")),o(","),fun("nu",sub("x","i,amen")),o("]"))],
        "nu(z)=z/||z||_2 for nonzero z, and zero otherwise. The concatenated blocks have4+3+3+10=20 dimensions; structural min-max scaling includes the query target.",
        "backend/app/services/property_knn_service.py:build_property_feature_space")
    add("cosine_knn", [r"s_{iq}=\frac{\mathbf{x}_i^\mathsf{T}\mathbf{x}_q}{\|\mathbf{x}_i\|_2\|\mathbf{x}_q\|_2}",r"C_q=\operatorname{TopK}_{i\in I_q}(s_{iq}),\qquad K=\min(10,|I_q|)"],
        [row(sub("s","iq"),o("="),frac(row(element("msup",sub("x","i"),i("T")),sub("x","q")),row(norm(sub("x","i")),norm(sub("x","q"))))),
         row(sub("C","q"),o("="),element("msub",i("TopK"),row(i("i"),o("\u2208"),sub("I","q"))),par(sub("s","iq")),o(","),i("K"),o("="),fun("min",n(10),absolute(sub("I","q"))))],
        "I_q is the resolved commute-feasible candidate set; C_q is the shortlist. Cosine uses full concatenated-vector Euclidean norms. Preserve the distinct production and comparator tie rules described in the text.",
        "backend/app/services/property_knn_service.py:select_property_neighbors; research/ors_integration/comparator_revision.py")
    add("wsm", [r"w_j=\frac{p_j}{\sum_{k\in\mathcal{C}}p_k},\qquad p_j\in\{1,2,3,4,5\}",r"S_i=w_LL_i+w_BB_i+w_PP_i+w_AA_i+w_FF_i"],
        [row(sub("w","j"),o("="),frac(sub("p","j"),sum_("k in C",sub("p","k"))),o(","),sub("p","j"),o("\u2208"),o("{"),n(1),o(","),n(2),o(","),n(3),o(","),n(4),o(","),n(5),o("}")),
         row(sub("S","i"),o("="),sub("w","L"),sub("L","i"),o("+"),sub("w","B"),sub("B","i"),o("+"),sub("w","P"),sub("P","i"),o("+"),sub("w","A"),sub("A","i"),o("+"),sub("w","F"),sub("F","i"))],
        "C={Location,Budget,Space,Amenities,RentFairness}; Space is denoted P to distinguish it from final score S. Scores and weights are unitless; weights sum to1. No sixth criterion is introduced.",
        "backend/app/services/wsm_service.py:normalize_priority_weights,calculate_weighted_suitability")
    add("budget", [r"B_i=\operatorname{clip}\left(1-\frac{r_i}{B},0,1\right)"],
        [row(sub("B","i"),o("="),clip(row(n(1),o("-"),frac(sub("r","i"),i("B")))))],
        "clip(x,0,1)=min(1,max(0,x)); B>0 is maximum advertised-rent budget. Rent only: transport cost is excluded. Eligibility and affordability headroom are distinct.",
        "backend/app/services/wsm_service.py:calculate_budget_score")
    add("space", [r"P_i=\frac{h(b_i,b_{\min})+h(c_i,c_{\min})+g_i}{3}",r"h(x,m)=\frac{1}{1+\max(0,x-m)}"],
        [row(sub("P","i"),o("="),frac(row(fun("h",sub("b","i"),sub("b","min")),o("+"),fun("h",sub("c","i"),sub("c","min")),o("+"),sub("g","i")),n(3))),
         row(fun("h",i("x"),i("m")),o("="),frac(n(1),row(n(1),o("+"),fun("max",n(0),row(i("x"),o("-"),i("m"))))))],
        "b and c are bedroom and bathroom counts; g is the unitless area-fit component. Hard room minima are enforced earlier; extra rooms are not monotonically rewarded by this preference model.",
        "backend/app/services/wsm_service.py:_minimum_component,calculate_space_score")
    add("area", [r"g_i=\operatorname{clip}\left(1-\frac{|a_i-a^*|}{0.4a^*},0,1\right),\qquad a^*>0"],
        [row(sub("g","i"),o("="),clip(row(n(1),o("-"),frac(absolute(row(sub("a","i"),o("-"),element("msup",i("a"),o("*")))),row(n("0.4"),element("msup",i("a"),o("*")))))),o(","),element("msup",i("a"),o("*")),o(">"),n(0))],
        "Preferred-area branch: a and a* are square feet. Legacy bound-only and absent-target branches retain their documented original implementation; this equation does not replace them.",
        "backend/app/services/wsm_service.py:calculate_area_score; PREFERRED_AREA_TOLERANCE=0.40")
    add("amenities", [r"A_i=\frac{|N_q\cap A_i^{\mathrm{list}}|}{|N_q|}\quad(N_q\ne\varnothing),\qquad A_i=1\quad(N_q=\varnothing)"],
        [row(sub("A","i"),o("="),frac(absolute(row(sub("N","q"),o("\u2229"),element("msubsup",i("A"),i("i"),i("list")))),absolute(sub("N","q"))),par(sub("N","q"),o("\u2260"),o("\u2205")),o(","),sub("A","i"),o("="),n(1),o("("),sub("N","q"),o("="),o("\u2205"),o(")"))],
        "The fraction applies only for a nonempty canonical nice-to-have set N_q; an empty set scores1. Must-have amenities remain separate hard constraints. A_i^list denotes the listing's amenity set.",
        "backend/app/services/wsm_service.py:calculate_amenities_score")
    add("rent_fairness", [r"\delta_i=100\frac{r_i-\widehat{r}_i}{\widehat{r}_i},\qquad \widehat{r}_i>0",r"F_i=\operatorname{clip}\left(1-\frac{|\delta_i|}{30},0,1\right)"],
        [row(sub("\u03b4","i"),o("="),n(100),frac(row(sub("r","i"),o("-"),element("mover",sub("r","i"),o("^"))),element("mover",sub("r","i"),o("^")))),
         row(sub("F","i"),o("="),clip(row(n(1),o("-"),frac(absolute(sub("\u03b4","i")),n(30)))))],
        "delta is a percent, read from the rounded stored admin assessment. rhat is the model-based rent in BDT/month. Symmetric agreement is not calibrated uncertainty, a bargain score or demographic fairness.",
        "backend/app/services/rent_fairness_service.py:build_rent_assessment; backend/app/services/wsm_service.py:calculate_rent_fairness_score")
    add("travel", [r"T_i=2\rho\sum_{d\in D_q}d_{id}n_d,\qquad E_i=r_i+T_i"],
        [row(sub("T","i"),o("="),n(2),i("\u03c1"),sum_("d in Dq",row(sub("d","id"),sub("n","d"))),o(","),sub("E","i"),o("="),sub("r","i"),o("+"),sub("T","i"))],
        "d_id is one-way road distance in km, n_d travel days/month, rho=5 BDT/km in the frozen configuration. T and E are advisory BDT/month totals, available only with complete frequency; no extra ranking factor.",
        "backend/app/services/wsm_service.py:calculate_monthly_travel_cost,calculate_candidate_affordability")
    return result


def omml(spec):
    math = element("math")
    math.set("display", "block")
    table = element("mtable")
    for source in spec["mathml_lines"]:
        table.append(element("mtr", element("mtd", X.fromstring(source.encode()))))
    math.append(table)
    transform = X.XSLT(X.parse(XSL), access_control=X.XSLTAccessControl.DENY_ALL)
    result = transform(math).getroot()
    if result.tag.endswith("oMathPara"):
        return deepcopy(result.find("{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath"))
    return deepcopy(result)


class Equation(Flowable):
    """Vector math glyphs and fraction/radical rules, not a screenshot."""
    def __init__(self, spec, number, max_width=489):
        super().__init__()
        self.number = number
        parser = MathTextParser("path")
        self.lines = [parser.parse("$"+s+"$", dpi=72, prop=FontProperties(size=11.4)) for s in spec["latex_lines"]]
        self.scale = min(1., (max_width-35)/max(v.width for v in self.lines))
        if self.scale*11.4 < 9.4: raise ValueError("Equation must be split rather than made illegible: " + spec["id"])
        self.width = max_width
        self.height = sum((v.height+8)*self.scale for v in self.lines)+5

    def draw(self):
        canvas = self.canv
        top = self.height-3
        for line in self.lines:
            baseline = top-(line.height-line.depth)*self.scale
            for glyph in line.glyphs:
                if len(glyph)==6:
                    font,size,code,glyph_index,x,y=glyph
                else:
                    font,size,code,x,y=glyph
                name = "Eq"+hashlib.sha256(font.fname.encode()).hexdigest()[:12]
                if name not in pdfmetrics.getRegisteredFontNames(): pdfmetrics.registerFont(TTFont(name,font.fname))
                canvas.setFont(name,size*self.scale)
                canvas.drawString(x*self.scale,baseline+y*self.scale,chr(code))
            for x,y,w,h in line.rects:
                canvas.rect(x*self.scale,baseline+y*self.scale,w*self.scale,h*self.scale,fill=1,stroke=0)
            top -= (line.height+8)*self.scale
        canvas.setFont("Scholar",10)
        canvas.drawRightString(self.width,self.height/2-3,f"({self.number})")


def freeze():
    specs=specifications()
    for spec in specs:
        fragment=omml(spec)
        if fragment is None: raise ValueError("Missing OMML")
        spec["omml_xml"]=X.tostring(fragment,encoding="unicode")
        paths=[p.split(":")[0] for p in spec["implementation"].split("; ") if p.split(":")[0].endswith(".py")]
        spec["implementation_sha256"]={p:sha(__import__("research.document_authoring.prepare",fromlist=["ROOT"]).ROOT/p) for p in paths}
    save(OUT/"equation_specifications_v2.json",{"stylesheet_sha256":sha(XSL),"formulas":specs,
         "scope":"Equivalent notation only; no changed algorithm, threshold, weight or experimental output"})
    return specs
