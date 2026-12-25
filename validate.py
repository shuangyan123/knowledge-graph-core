# SPDX-FileCopyrightText: 2026 Teachometry
# SPDX-License-Identifier: Apache-2.0
"""Synthetic-only five-subject engineering preview contract 0.3.1-preview.1. No formal real-graph publication approval."""
import argparse, collections, hashlib, json, re, unicodedata
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from make_schema import SCHEMA, FIVE
ROOT=Path(__file__).resolve().parent
COLLECTIONS=("sources","domains","knowledge","competencies","misconceptions","relations","prerequisite_rules","external_alignments","curricula","requirements","mappings","diagnostic_cases")
def unique_object(pairs):
    out={}
    for key,value in pairs:
        if key in out: raise ValueError("DUPLICATE_JSON_KEY: "+key)
        out[key]=value
    return out
def reject_constant(value):
    raise ValueError("NONFINITE_JSON: "+value)
def read(path):
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique_object,parse_constant=reject_constant)


OFFICIAL={"official_syllabus","official_sample","official_paper","official_mark_scheme","official_practical_specification"}
SUPPORT=OFFICIAL|{"reference","empirical_study","external_dataset"}
SYMMETRIC={"related_to","exact_match","close_match","partial_overlap"}
REL_ENDPOINTS={
    "part_of":({ "knowledge" },{"domains"}),
    "suggested_prerequisite":({"knowledge"},{"knowledge"}),
    "math_support":({"knowledge"},{"knowledge"}),
    "related_to":({"knowledge"},{"knowledge"}),
    "uses_knowledge":({"competencies"},{"knowledge"}),
    "useful_for":({"knowledge","competencies"},{"competencies"}),
    "misconception_about":({"misconceptions"},{"knowledge","competencies"}),
    "exact_match":({"knowledge"},{"knowledge"}),
    "close_match":({"knowledge"},{"knowledge"}),
    "partial_overlap":({"knowledge"},{"knowledge"}),
}
def is_dag(edges):
    adj=collections.defaultdict(set); deg=collections.defaultdict(int)
    for a,b in edges:
        if b not in adj[a]:
            adj[a].add(b);deg[b]+=1;deg.setdefault(a,0)
    q=collections.deque(k for k,v in deg.items() if v==0); n=0
    while q:
        a=q.popleft();n+=1
        for b in adj[a]:
            deg[b]-=1
            if not deg[b]:q.append(b)
    return n==len(deg)
def schema_errors(d):
    v=Draft202012Validator(read(SCHEMA),format_checker=FormatChecker())
    return [f"SCHEMA {e.json_path}: {e.message if len(e.message)<250 else e.message[:250]+'…'}" for e in v.iter_errors(d)]
def semantic_errors(d):
    err=[];warn=[]
    def fail(code,detail):err.append(f"{code}: {detail}")
    def warning(code,detail):warn.append(f"{code}: {detail}")
    table={}; kind={}; 
    for k in COLLECTIONS:
        for x in d[k]:
            i=x["id"]
            if i in table:fail("DUPLICATE_ID",i)
            else:table[i]=x;kind[i]=k
    sources={x["id"]:x for x in d["sources"]}
    def endpoint(id_,kinds,owner,synthetic=None):
        if kind.get(id_) not in kinds:
            fail("ENDPOINT_TYPE",f"{owner} -> {id_} (allowed: {','.join(sorted(kinds))})");return None
        x=table[id_]
        if synthetic is False and x["synthetic"]:fail("SYNTHETIC_LEAK",f"{owner} -> {id_}")
        return x
    for x in d["sources"]:
        i=x["id"]
        if x["kind"] in OFFICIAL and (not x["url"] or x["synthetic"]):fail("OFFICIAL_SOURCE",i)
        if (x["kind"]=="synthetic_example")!=x["synthetic"]:fail("SYNTHETIC_SOURCE",i)
        # External payloads are forbidden by the synthetic-only preflight.
        if x["rights"]["status"]=="approved" and not (x["rights"]["license_id"] and x["rights"]["basis"]):fail("RIGHTS_BASIS",i)
    def ev_review(x,owner,required_support=None,synthetic=False):
        seen=set();eligible=False
        for e in x["evidence"]:
            key=(e["source_id"],e["locator"],e["role"])
            if key in seen:fail("DUPLICATE_EVIDENCE",owner)
            seen.add(key)
            s=sources.get(e["source_id"])
            if s is None:fail("SOURCE_MISSING",f"{owner} -> {e['source_id']}");continue
            if not synthetic and s["synthetic"]:fail("SYNTHETIC_LEAK",f"{owner} -> {s['id']}")
            if e["role"]=="support" and s["kind"] in (required_support or SUPPORT) and not s["synthetic"]:eligible=True
        if x["review"]["status"]=="verified":
            if synthetic:fail("SYNTHETIC_VERIFIED",owner)
            if not eligible:fail("VERIFIED_NO_SUPPORT",owner)
            reviewer=x["review"]["reviewer"]
            if not (reviewer and reviewer["kind"]=="human" and x["review"]["date"] and x["review"]["note"]):fail("VERIFIED_NO_HUMAN_REVIEW",owner)
    for k in COLLECTIONS[1:]:
        for x in d[k]:
            i=x["id"];ev_review(x,i,synthetic=x["synthetic"])
            if not any(e["role"]=="origin" for e in x["evidence"]):fail("ORIGIN_REQUIRED",i)
            if d["purpose"]=="internal_draft" and x["synthetic"]:fail("SYNTHETIC_IN_BASELINE",i)
    if d["purpose"]=="internal_draft" and any(x["synthetic"] for x in sources.values()):fail("SYNTHETIC_IN_BASELINE","source")
    # Detect alias overlap as a review signal, never perform an ID merge.
    labels=collections.defaultdict(set)
    for x in d["knowledge"]:
        i=x["id"];endpoint(x["domain_id"],{"domains"},i,x["synthetic"])
        for lang,lab in x["labels"].items():
            for text in [lab,*x["aliases"].get(lang,[])]:
                labels[(lang,unicodedata.normalize("NFKC",text).strip().casefold())].add(i)
    for key,ids in labels.items():
        if len(ids)>1:warning("AMBIGUOUS_LABEL",f"{key}: {','.join(sorted(ids))}")
    seen=set();part=collections.defaultdict(list);prereq=[];uses=collections.defaultdict(list);mis=collections.defaultdict(set)
    for r in d["relations"]:
        i=r["id"];a,b,t=r["source"],r["target"],r["relation_type"]
        A=endpoint(a,REL_ENDPOINTS[t][0],i,r["synthetic"]);B=endpoint(b,REL_ENDPOINTS[t][1],i,r["synthetic"])
        key=(*sorted((a,b)),t) if t in SYMMETRIC else (a,b,t)
        if key in seen:fail("DUPLICATE_RELATION",i)
        seen.add(key)
        if a==b:fail("SELF_RELATION",i)
        if t=="part_of":part[a].append(b)
        if t=="suggested_prerequisite":
            prereq.append((a,b))
            if A and B and A["stage_hint"] and B["stage_hint"] and "FSUA".index(A["stage_hint"])>"FSUA".index(B["stage_hint"]):
                warning("STAGE_INVERSION",f"{a} -> {b}")
        # math_support is out of scope for this five-subject synthetic preview.
        if t=="uses_knowledge":uses[a].append(b)
        if t=="misconception_about":mis[a].add(b)
        if t in {"exact_match","close_match","partial_overlap"} and (not r["rationale"] or not r["scope"]):fail("ALIGNMENT_RATIONALE",i)
    for x in d["knowledge"]:
        if part[x["id"]]!=[x["domain_id"]]:fail("PRIMARY_DOMAIN",x["id"])
    if not is_dag(prereq):fail("SUGGESTED_PREREQUISITE_CYCLE","graph")
    for x in d["competencies"]:
        if not uses[x["id"]]:fail("COMPETENCY_NO_KNOWLEDGE",x["id"])
    for x in d["misconceptions"]:
        if not mis[x["id"]]:fail("MISCONCEPTION_NO_TARGET",x["id"])
    # Alternatives are OR of AND sets, task-scoped. Conservative cycle test on union of candidate branches.
    prereq_edges=[];rule_targets=set()
    for x in d["prerequisite_rules"]:
        i=x["id"];target=x["target_competency"]
        T=endpoint(target,{"competencies"},i,x["synthetic"])
        if target in rule_targets:fail("DUPLICATE_PREREQUISITE_RULE",target)
        rule_targets.add(target)
        if T and T["task_scope"]!=x["task_scope"]:fail("PREREQUISITE_SCOPE",i)
        altkeys=set()
        for alt in x["alternatives"]:
            key=tuple(sorted(alt["all_of"]))
            if key in altkeys:fail("DUPLICATE_ALTERNATIVE",i)
            altkeys.add(key)
            for a in alt["all_of"]:
                endpoint(a,{"competencies"},i,x["synthetic"])
                prereq_edges.append((a,target))
    if not is_dag(prereq_edges):fail("NECESSARY_PREREQUISITE_CYCLE","union of alternative branches")
    align=set()
    for x in d["external_alignments"]:
        i=x["id"];endpoint(x["internal_id"],{"knowledge","competencies"},i,x["synthetic"])
        s=sources.get(x["external_source_id"])
        if not s or s["kind"] not in {"reference","external_dataset","synthetic_example"}:fail("EXTERNAL_SOURCE",i)
        elif s["synthetic"] and not x["synthetic"]:fail("SYNTHETIC_LEAK",i)
        if not any(e["source_id"]==x["external_source_id"] for e in x["evidence"]):fail("EXTERNAL_SOURCE_EVIDENCE",i)
        if x["review"]["status"]=="verified":
            if not any(e["source_id"]==x["external_source_id"] and e["role"]=="support" for e in x["evidence"]):fail("EXTERNAL_SOURCE_SUPPORT",i)
        key=(x["internal_id"],x["external_source_id"],x["external_id"])
        if key in align:fail("DUPLICATE_ALIGNMENT",i)
        align.add(key)
        if x["relation"]=="uncertain" and x["review"]["status"]=="verified":fail("VERIFIED_UNCERTAIN",i)
    # Curriculum version and requirement namespaces distinct. Officiality follows declared source kind,
    # not a URL's text or a name looking like an authority.
    curkeys=set();reqkeys=set()
    for x in d["curricula"]:
        i=x["id"];syn=x["framework_kind"]=="synthetic"
        if syn!=x["synthetic"]:fail("CURRICULUM_SYNTHETIC",i)
        key=tuple(x[k] for k in ("jurisdiction","authority","framework_id","version","subject"))
        if key in curkeys:fail("DUPLICATE_CURRICULUM",i)
        curkeys.add(key)
        if not syn:
            if not any(sources.get(e["source_id"],{}).get("kind")=="official_syllabus" for e in x["evidence"]):fail("CURRICULUM_OFFICIAL_SOURCE",i)
            ev_review(x,i,{"official_syllabus"},False)
    for x in d["requirements"]:
        i=x["id"];C=endpoint(x["curriculum_id"],{"curricula"},i,x["synthetic"])
        if C and C["synthetic"]!=x["synthetic"]:fail("REQUIREMENT_SYNTHETIC",i)
        if (x["source_kind"]=="synthetic_example")!=x["synthetic"]:fail("REQUIREMENT_SOURCE_KIND",i)
        if not any(sources.get(e["source_id"],{}).get("kind")==x["source_kind"] and e["locator"]==x["locator"] for e in x["evidence"]):fail("REQUIREMENT_SOURCE_LOCATOR",i)
        key=(x["curriculum_id"],x["source_kind"],x["requirement_id"])
        if key in reqkeys:fail("DUPLICATE_REQUIREMENT",i)
        reqkeys.add(key)
        if x["review"]["status"]=="verified":
            if C and C["review"]["status"]!="verified":fail("UNVERIFIED_CURRICULUM",i)
            ev_review(x,i,{x["source_kind"]},x["synthetic"])
    mapkeys=set()
    for x in d["mappings"]:
        i=x["id"];R=endpoint(x["requirement_id"],{"requirements"},i,x["synthetic"]);T=endpoint(x["target_id"],{"knowledge","competencies"},i,x["synthetic"])
        if x["graph_revision"]!=d["revision"]:fail("MAPPING_VERSION",i)
        if R and R["synthetic"]!=x["synthetic"]:fail("MAPPING_SYNTHETIC",i)
        key=(x["requirement_id"],x["target_id"])
        if key in mapkeys:fail("DUPLICATE_MAPPING_TARGET",i)
        mapkeys.add(key)
        if x["review"]["status"]=="verified":
            if x["scope_relation"]=="uncertain":fail("VERIFIED_UNCERTAIN",i)
            if R and R["review"]["status"]!="verified":fail("UNVERIFIED_REQUIREMENT",i)
            if T and T["review"]["status"]!="verified":fail("UNVERIFIED_TARGET",i)
            if R:ev_review(x,i,{R["source_kind"]},x["synthetic"])
        dem=x["demand"];ev_review(dem,i+"/demand",synthetic=x["synthetic"])
        if dem["status"]=="verified" and (not R or R["review"]["status"]!="verified" or x["review"]["status"]!="verified"):fail("DEMAND_WITHOUT_VERIFIED_MAPPING",i)
        if dem["status"]=="verified" and R:ev_review(dem,i+"/demand",{R["source_kind"]},x["synthetic"])
    for x in d["diagnostic_cases"]:
        i=x["id"];endpoint(x["competency_id"],{"competencies"},i,x["synthetic"])
        if not x["synthetic"]:fail("ILLUSTRATIVE_CASE_NOT_SYNTHETIC",i)
        for m in x["misconception_ids"]:
            endpoint(m,{"misconceptions"},i,x["synthetic"])
            if x["competency_id"] not in mis[m] and not (set(uses[x["competency_id"]])&mis[m]):fail("DIAGNOSTIC_MISCONCEPTION_SCOPE",i)
        if not any(c["answer_correctness"]=="correct" and c["reasoning_state"]=="contradicted" for c in x["contrast_cases"]):fail("DIAGNOSTIC_CONTRAST",i)
    return list(dict.fromkeys(err)),list(dict.fromkeys(warn))
def synthetic_scope_errors(d):
    """Restrict this executable preview; the intact schema has more modes than this tool."""
    err=[]
    def reject(code, owner): err.append(f"{code}: {owner}")
    def pending_review(review,owner):
        if review["status"] not in ("draft","candidate") or review["reviewer"] is not None or review["date"] is not None:
            reject("DEMO_REVIEW_MUST_BE_UNATTESTED",owner)
    if d["purpose"]!="synthetic_demo":reject("DEMO_PURPOSE",d["purpose"])
    if not d["dataset_id"].startswith("PUBDEMO.") or not d["revision"].startswith("PUBDEMO."):
        reject("DEMO_NAMESPACE","dataset/revision")
    if d["legacy_source_ids"]:reject("DEMO_LEGACY_FORBIDDEN","legacy_source_ids")
    if not d["sources"] or not d["domains"] or not d["knowledge"]:
        reject("DEMO_EMPTY_GRAPH","sources/domains/knowledge")
    if d["external_alignments"]:reject("DEMO_EXTERNAL_ALIGNMENT_UNSUPPORTED","external_alignments")
    for k in COLLECTIONS:
        for x in d[k]:
            i=x["id"]
            if not i.startswith("PUBDEMO."):reject("DEMO_NAMESPACE",i)
            if not x["synthetic"]:reject("DEMO_NON_SYNTHETIC",i)
            if "legacy" in x or x.get("knowledge_class")=="legacy_skill":
                reject("DEMO_LEGACY_FORBIDDEN",i)
            if k=="sources":
                if x["kind"]!="synthetic_example":reject("DEMO_SOURCE_KIND",i)
                if any(x[field] is not None for field in ("url","artifact","sha256")):
                    reject("DEMO_EXTERNAL_PAYLOAD_FORBIDDEN",i)
                if x["rights"]!={"status":"unknown","license_id":None,"basis":None}:
                    reject("DEMO_RIGHTS_PENDING",i)
            else:
                pending_review(x["review"],i)
                if k=="relations" and x["relation_type"]=="math_support":
                    reject("DEMO_MATH_SUPPORT_UNSUPPORTED",i)
                if k=="curricula" and x["subject"] not in FIVE:reject("DEMO_SUBJECT_OUT_OF_SCOPE",i)
                if k=="mappings":
                    pending_review(x["demand"]["review"],i+"/demand")
                    if x["demand"]["status"]=="verified":reject("DEMO_DEMAND_UNVERIFIED",i)
    return err

def validate(d):
    e=schema_errors(d)
    if e:return e,[]
    e=synthetic_scope_errors(d)
    if e:return e,[]
    return semantic_errors(d)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("--require-publishable",action="store_true")
    a=p.parse_args()
    try:
        d=read(a.file); errors,warnings=validate(d)
        counts={k:len(d.get(k,[])) for k in COLLECTIONS} if isinstance(d,dict) and not errors else {}
    except (OSError,ValueError,TypeError) as exc:
        errors,warnings,counts=["INPUT_ERROR: "+str(exc)],[],{}
    if a.require_publishable:
        errors.append("REAL_GRAPH_PUBLICATION_NOT_AUTHORIZED: public framework licensing does not authorize formal admission or publication of real knowledge-graph data")
    print(json.dumps({"valid":not errors,"publication_authorized":False,"real_graph_publication_authorized":False,"counts":counts,"errors":errors,"warnings":warnings},ensure_ascii=False,indent=2))
    raise SystemExit(bool(errors))
if __name__=="__main__":main()
