# SPDX-FileCopyrightText: 2026 Teachometry
# SPDX-License-Identifier: Apache-2.0
"""Generate a versioned five-subject *preview* schema from the preserved v0.3.0 structure."""
import argparse,json
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parent
BASE=ROOT/"schema"/"teachometry-kg.schema.json"
VERSION="0.3.1-preview.1"
FIVE=("mathematics","physics","chemistry","biology","geography")
SCHEMA=ROOT/"schema"/"teachometry-kg-five-subject-preview.schema.json"
def build_schema(base_bytes=None):
    original=json.loads(BASE.read_bytes() if base_bytes is None else base_bytes)
    if original["properties"]["contract_version"]["const"]!="0.3.0":raise ValueError("BASE_VERSION")
    for name in ("domain","knowledge"):
        values=original["$defs"][name]["properties"]["subject_tags"]["items"]["enum"]
        if values!=list(FIVE[:3]):raise ValueError("BASE_SUBJECTS")
        values.extend(FIVE[3:])
    values=original["$defs"]["curriculum"]["properties"]["subject"]["enum"]
    if values!=list(FIVE[:3])+["integrated_science","other"]:raise ValueError("BASE_CURRICULUM_SUBJECTS")
    values.extend(FIVE[3:])
    original["title"]="Teachometry KG five-subject synthetic preview contract 0.3.1-preview.1"
    original["description"]="Independent engineering preview; not the official data contract, verified teaching content or publication approval."
    original["properties"]["contract_version"]["const"]=VERSION
    Draft202012Validator.check_schema(original)
    return (json.dumps(original,ensure_ascii=False,indent=2)+"\n").encode()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path);p.add_argument("--check",action="store_true");a=p.parse_args()
    if a.check==bool(a.out):p.error("choose exactly one of --check or --out")
    b=build_schema()
    if a.check:
        if SCHEMA.read_bytes()!=b:raise SystemExit("SCHEMA_REBUILD_MISMATCH")
        print("SCHEMA_REBUILD_OK")
    else:
        with a.out.open("xb") as f:f.write(b)
if __name__=="__main__":main()
