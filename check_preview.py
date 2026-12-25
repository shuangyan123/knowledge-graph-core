# SPDX-FileCopyrightText: 2026 Teachometry
# SPDX-License-Identifier: Apache-2.0
"""One command: inventory, reproducible preview schema, and the exact new fixture.
The framework is licensed separately; formal real-graph publication remains refused. A trusted ZIP digest and rights review are still necessary for release assurance.
"""
import argparse,json
from pathlib import Path
from verify_package import ROOT,directory_bytes,verify_bytes
from validate import validate,read
from make_schema import BASE,SCHEMA,build_schema,FIVE
from make_example import encoded_example
def check(root=ROOT,checkout=False):
    root=Path(root)
    files=directory_bytes(root,checkout)
    result=verify_bytes(files)
    base_name="schema/teachometry-kg.schema.json"
    preview_name="schema/teachometry-kg-five-subject-preview.schema.json"
    if build_schema(files[base_name])!=files[preview_name]:raise ValueError("SCHEMA_REBUILD_MISMATCH")
    # Validate with the trusted checker installation; a caller-selected root must
    # carry identical schema bytes, not substitute a more permissive schema.
    if files[base_name]!=BASE.read_bytes() or files[preview_name]!=SCHEMA.read_bytes():
        raise ValueError("SCHEMA_NOT_TRUSTED_LOCAL_COPY")
    d=read(root/"examples"/"synthetic.json")
    errors,warnings=validate(d)
    if errors:raise ValueError("FIXTURE_VALIDATION: "+"; ".join(errors))
    if files["examples/synthetic.json"]!=encoded_example():raise ValueError("FIXTURE_REBUILD_MISMATCH")
    tags={tag for k in d["knowledge"] for tag in k["subject_tags"]}
    curricula={c["subject"] for c in d["curricula"]}
    if tags!=set(FIVE) or curricula!=set(FIVE) or len(d["diagnostic_cases"])!=5:
        raise ValueError("FIVE_SUBJECT_EXAMPLE_INCOMPLETE")
    return dict(result,schema_rebuild=True,fixture_rebuild=True,fixture_valid=True,subjects=sorted(tags),diagnostics=len(d["diagnostic_cases"]),warnings=warnings)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--require-publishable",action="store_true",help="formal real-graph publication, refused");p.add_argument("--checkout",action="store_true",help="check complete tracked Git checkout");a=p.parse_args()
    try:
        result=check(checkout=a.checkout)
        if a.require_publishable:
            result["error"]="REAL_GRAPH_PUBLICATION_NOT_AUTHORIZED";print(json.dumps(result,indent=2));return 2
        print(json.dumps(result,indent=2));return 0
    except (OSError,ValueError,KeyError,TypeError,RuntimeError) as exc:
        print(json.dumps({"inventory_valid":False,"publication_authorized":False,"error":str(exc)}));return 1
if __name__=="__main__":raise SystemExit(main())
