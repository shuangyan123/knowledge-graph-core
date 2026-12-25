# SPDX-FileCopyrightText: 2026 Teachometry
# SPDX-License-Identifier: Apache-2.0
"""Build a small, entirely invented, five-subject teaching-diagnosis fixture."""
import argparse,json
from pathlib import Path
from validate import COLLECTIONS
from make_schema import VERSION
SOURCE="PUBDEMO.SRC.AUTHORED.FIVE"
REV="PUBDEMO.REVISION.FIVE.1"
def review():return {"status":"candidate","reviewer":None,"date":None,"note":None}
def ev(locator):return {"source_id":SOURCE,"locator":locator,"role":"origin"}
def rid(part):return "PUBDEMO."+part
def record(name,**fields):
    ident=rid(name)
    return {"id":ident,"evidence":[ev(ident)],"review":review(),"synthetic":True,**fields}
def rel(code,kind,source,target,why):
    return record("R."+code,source=rid(source),target=rid(target),relation_type=kind,rationale=why,scope=None)
# Each row is newly authored, deliberately fictional, and not a real student's observation.
CASES_PATH=Path(__file__).resolve().parent/"examples"/"case-specs.json"
def load_cases():
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))

def example():
    d={"contract_version":VERSION,"dataset_id":"PUBDEMO.DATA.FIVE.CASES","revision":REV,
       "purpose":"synthetic_demo","legacy_source_ids":[],**{k:[] for k in COLLECTIONS}}
    d["sources"]=[{"id":SOURCE,"kind":"synthetic_example","title":"Five invented teaching tasks prepared solely for this preview","version":"1","url":None,"artifact":None,"sha256":None,"rights":{"status":"unknown","license_id":None,"basis":None},"synthetic":True}]
    for x in load_cases():
        c=x["code"];s=x["subject"]
        dk="D."+c;kk="K."+c;ck="C."+c;mk="M."+c;fk="F."+c;qk="Q."+c;mapk="MAP."+c
        d["domains"].append(record(dk,labels={"en":x["en"]+" (fictional unit)","zh-CN":x["zh"]+"（虚构单元）"},subject_tags=[s],stage_hint=None,display={"color":None}))
        d["knowledge"].append(record(kk,domain_id=rid(dk),labels={"en":x["en"],"zh-CN":x["zh"]},aliases={},descriptions={"en":x["concept"]},knowledge_class="concept",stage_hint=None,granularity="knowledge_unit",subject_tags=[s]))
        d["competencies"].append(record(ck,labels={"en":x["task"]},description={"en":x["task"]},task_scope="Invented mini-unit: "+s,observable_criteria=[x["criterion"]],conditions=["Only the stipulated fictional task conditions apply."],demand=["compute","explain"],stage_hint=None))
        d["misconceptions"].append(record(mk,labels={"en":"Possible unsupported shortcut: "+s},hypothesis=x["hypothesis"],observable_signals=[x["wrong"]],alternative_explanations=[x["alternative"]],disambiguation=[x["follow"]]))
        d["relations"] += [rel(c+".DOMAIN","part_of",kk,dk,"Primary classification in the invented domain."),rel(c+".USES","uses_knowledge",ck,kk,"The invented task uses this concept."),rel(c+".HYPOTHESIS","misconception_about",mk,ck,"Candidate hypothesis only; not a diagnosis.")]
        d["curricula"].append(record(fk,framework_kind="synthetic",jurisdiction="Fictional learning setting",authority="Invented classroom",framework_id="Invented "+s+" mini-unit",version="1",subject=s,effective_year=2026,title="Fictional exercise framework — "+s))
        d["requirements"].append(record(qk,curriculum_id=rid(fk),requirement_id="Invented-"+c+"-item-1",source_kind="synthetic_example",text=x["task"],locator=rid(qk),conditions=["Artificial exercise, not an official curriculum or exam."]))
        d["mappings"].append(record(mapk,requirement_id=rid(qk),target_id=rid(ck),scope_relation="partial",rationale="Illustrates one candidate mapping; not coverage evidence.",demand={"values":["compute","explain"],"review":review(),"evidence":[ev(rid(mapk)+"/demand")],"status":"proposed"},graph_revision=REV))
        def cc(answer,reason,correct,state,interpretation):
            return {"student_answer":answer,"observed_reasoning":reason,"answer_correctness":correct,"reasoning_state":state,"interpretation":interpretation,"follow_up":x["follow"]}
        d["diagnostic_cases"].append(record("X."+c,competency_id=rid(ck),misconception_ids=[rid(mk)],prompt=x["prompt"],expected_answer=x["answer"],contrast_cases=[
         cc(x["answer"],x["right"],"correct","supported","Stated reasoning supports this answer in the invented task; not evidence of long-term mastery."),
         cc(x["answer"],x["wrong"],"correct","contradicted","Numerical agreement is compatible with an incorrect general rule; ask a follow-up."),
         cc(x["answer"],None,"correct","not_shown","Method is not shown; do not infer comprehension."),
         cc(x["incorrect"],x["incorrect_reason"],"incorrect","contradicted","The stated method does not support the answer; explore the learner's reasoning.")],use_limit="illustrative_only"))
    # A second math node and competency illustrate a candidate learning route, not a universally necessary order.
    d["knowledge"].append(record("K.MATH.POSITION",domain_id=rid("D.MATH"),labels={"en":"Number-line position","zh-CN":"数轴位置"},aliases={},descriptions={"en":"A marked point can be assigned a coordinate relative to a chosen origin."},knowledge_class="concept",stage_hint=None,granularity="knowledge_unit",subject_tags=["mathematics"]))
    d["competencies"].append(record("C.MATH.POSITION",labels={"en":"Read a coordinate"},description={"en":"Locate or read a marked coordinate in the invented number-line task."},task_scope="Invented mini-unit: mathematics",observable_criteria=["Use the origin and signed markings."],conditions=[],demand=["identify"],stage_hint=None))
    d["relations"] += [rel("MATH.POSITION.DOMAIN","part_of","K.MATH.POSITION","D.MATH","Primary classification."),rel("MATH.POSITION.USES","uses_knowledge","C.MATH.POSITION","K.MATH.POSITION","Coordinate reading relies on position."),rel("MATH.POSITION.DISTANCE","suggested_prerequisite","K.MATH.POSITION","K.MATH","One possible route, not an obligatory sequence.")]
    d["prerequisite_rules"]=[record("P.MATH",target_competency=rid("C.MATH"),alternatives=[{"all_of":[rid("C.MATH.POSITION")]}],task_scope="Invented mini-unit: mathematics",rationale="Shows a candidate route, not a required path.")]
    return d
def encoded_example():
    return (json.dumps(example(),ensure_ascii=False,indent=2)+"\n").encode()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    with a.out.open("xb") as f:f.write(encoded_example())
if __name__=="__main__":main()
