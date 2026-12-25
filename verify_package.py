# SPDX-FileCopyrightText: 2026 Teachometry
# SPDX-License-Identifier: Apache-2.0
"""Verify the exact public framework inventory and declared license separation.
This is a consistency check, not identity authentication, a security signature, or a real-data release gate.
"""
import argparse,hashlib,json,os,stat,zipfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
LICENSE_MAP={'.gitattributes': ('project_configuration', 'Apache-2.0'), 'README.md': ('project_documentation', 'CC-BY-4.0'), 'LICENSE-SCOPE.md': ('project_documentation', 'CC-BY-4.0'), 'NOTICE': ('project_documentation', 'CC-BY-4.0'), 'LICENSE': ('standard_license_text', 'Apache-2.0-text'), 'LICENSES/CC-BY-4.0.txt': ('standard_license_text', 'CC-BY-4.0-text'), 'release-scope.json': ('project_configuration', 'Apache-2.0'), 'requirements.txt': ('dependency_declaration', 'Apache-2.0'), 'constraints.txt': ('dependency_declaration', 'Apache-2.0'), 'schema/teachometry-kg.schema.json': ('project_source', 'Apache-2.0'), 'schema/teachometry-kg-five-subject-preview.schema.json': ('project_source', 'Apache-2.0'), 'validate.py': ('project_source', 'Apache-2.0'), 'make_schema.py': ('project_source', 'Apache-2.0'), 'make_example.py': ('project_source', 'Apache-2.0'), 'examples/case-specs.json': ('synthetic_fixture', 'CC-BY-4.0'), 'examples/synthetic.json': ('synthetic_fixture', 'CC-BY-4.0'), 'tests/test_candidate.py': ('project_source', 'Apache-2.0'), 'verify_package.py': ('project_source', 'Apache-2.0'), 'check_preview.py': ('project_source', 'Apache-2.0')}
SCOPE={'format': 'teachometry.kg.framework-release-scope.v1', 'framework_distribution_authorized': True, 'copyright_notice': 'Copyright 2026 Teachometry', 'scope': 'framework-code-and-new-synthetic-example-only', 'licenses': {'project_code_schema_tests_configuration': 'Apache-2.0', 'project_documentation_and_new_synthetic_examples': 'CC-BY-4.0'}, 'real_graph_included': False, 'real_graph_formal_admission_authorized': False, 'real_graph_publication_authorized': False, 'third_party_implementations_included': False}
LICENSE_HASHES={'LICENSE': 'cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30', 'LICENSES/CC-BY-4.0.txt': '9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411'}
PAYLOAD=frozenset(LICENSE_MAP)
ALL=PAYLOAD|{"manifest.json","SHA256SUMS"}
MAX_FILE=2*1024*1024
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("DUPLICATE_JSON_KEY")
        out[k]=v
    return out
def loads(b):return json.loads(b.decode("utf-8"),object_pairs_hook=pairs)
def directory_bytes(root,checkout=False):
    root=Path(root)
    def link(p):return p.is_symlink() or getattr(p,"is_junction",lambda:False)()
    if link(root):raise ValueError("ROOT_LINK")
    if checkout:
        metadata=root/".git"
        if not metadata.is_dir() or link(metadata):raise ValueError("CHECKOUT_METADATA_REQUIRED")
        opts={"cwd":root,"check":True,"capture_output":True,"text":True, "encoding":"utf-8"}
        try:
            top=subprocess.run(["git","rev-parse","--show-toplevel"],**opts).stdout.strip()
            tracked=subprocess.run(["git","ls-files","-z"],**opts).stdout.split("\0")
        except (OSError,subprocess.CalledProcessError) as e:raise ValueError("CHECKOUT_GIT_FAILED") from e
        if Path(top).resolve()!=root.resolve() or set(tracked)-{""}!=ALL:raise ValueError("CHECKOUT_TRACKED_SET_MISMATCH")
    result={}
    allowed_dirs={Path(x).parent.as_posix() for x in ALL}-{".",""}
    for current,dirs,files in os.walk(root,followlinks=False):
        # An actual checked-out repository may have only its root Git metadata excluded.
        # A default directory check or ZIP check rejects it, so it cannot enter a release export.
        if checkout and Path(current)==root and ".git" in dirs:dirs.remove(".git")
        for name in dirs:
            p=Path(current)/name;rel=p.relative_to(root).as_posix()
            if link(p) or rel not in allowed_dirs:raise ValueError("UNEXPECTED_DIRECTORY: "+rel)
        for name in files:
            p=Path(current)/name;rel=p.relative_to(root).as_posix()
            if rel not in ALL or link(p) or not p.is_file():raise ValueError("UNEXPECTED_FILE: "+rel)
            if p.stat().st_size>MAX_FILE:raise ValueError("FILE_TOO_LARGE")
            result[rel]=p.read_bytes()
    return result
def zip_bytes(path):
    with zipfile.ZipFile(path) as z:
        members=z.infolist();names=[x.filename for x in members]
        if len(names)!=len(set(names)) or set(names)!=ALL:raise ValueError("UNEXPECTED_OR_DUPLICATE_ZIP_MEMBER")
        result={}
        for x in members:
            ty=stat.S_IFMT(x.external_attr>>16)
            if x.is_dir() or ty not in (0,stat.S_IFREG) or x.file_size>MAX_FILE:raise ValueError("UNSAFE_ZIP_MEMBER")
            result[x.filename]=z.read(x)
        return result
def verify_bytes(files):
    if set(files)!=ALL:raise ValueError("FILE_SET_MISMATCH")
    m=loads(files["manifest.json"])
    if set(m)!={"format","framework_distribution_authorized","real_graph_publication_authorized","real_graph_formal_admission_authorized","files"} or m["format"]!="teachometry.kg.framework-release-inventory.v2" or m["framework_distribution_authorized"] is not True or m["real_graph_publication_authorized"] is not False or m["real_graph_formal_admission_authorized"] is not False:raise ValueError("MANIFEST_STATE")
    rows=m["files"]
    if not isinstance(rows,list) or len(rows)!=len(PAYLOAD):raise ValueError("MANIFEST_ROWS")
    seen=set()
    for row in rows:
        if set(row)!={"path","sha256","bytes","license","component"}:raise ValueError("MANIFEST_FIELDS")
        path=row["path"]
        if path in seen or path not in PAYLOAD:raise ValueError("MANIFEST_DUPLICATE_OR_UNKNOWN")
        seen.add(path)
        if (row["component"],row["license"])!=LICENSE_MAP[path]:raise ValueError("MANIFEST_LICENSE_SCOPE")
        if type(row["bytes"]) is not int or row["bytes"]!=len(files[path]) or row["sha256"]!=sha(files[path]):raise ValueError("FILE_DIGEST_MISMATCH: "+path)
    if seen!=PAYLOAD:raise ValueError("MANIFEST_COVERAGE")
    expected="".join(sha(files[path])+"  "+path+"\n" for path in sorted(ALL-{"SHA256SUMS"}))
    if files["SHA256SUMS"]!=expected.encode():raise ValueError("SHA256SUMS_MISMATCH")
    for name,h in LICENSE_HASHES.items():
        if sha(files[name])!=h:raise ValueError("LICENSE_TEXT_MISMATCH")
    scope=loads(files["release-scope.json"])
    if scope!=SCOPE or scope["framework_distribution_authorized"] is not True or scope["real_graph_included"] is not False or scope["real_graph_formal_admission_authorized"] is not False or scope["real_graph_publication_authorized"] is not False or scope["third_party_implementations_included"] is not False:raise ValueError("FRAMEWORK_REAL_DATA_SCOPE_MISMATCH")
    return {"inventory_valid":True,"framework_distribution_authorized":True,"publication_authorized":False,"real_graph_publication_authorized":False,"real_graph_formal_admission_authorized":False,"files":len(files),"manifest_sha256":sha(files["manifest.json"]),"fixture_sha256":sha(files["examples/synthetic.json"])}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--zip",type=Path);p.add_argument("--checkout",action="store_true",help="check a Git clone with the exact tracked file list; archive never allows .git");p.add_argument("--require-publishable",action="store_true",help="require formal real-graph publication (always refused in framework)");a=p.parse_args()
    if a.zip and a.checkout:p.error("choose ZIP or Git checkout, not both")
    try:
        result=verify_bytes(zip_bytes(a.zip) if a.zip else directory_bytes(ROOT,a.checkout))
        if a.require_publishable:
            result["error"]="REAL_GRAPH_PUBLICATION_NOT_AUTHORIZED";print(json.dumps(result,indent=2));return 2
        print(json.dumps(result,indent=2));return 0
    except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile,RuntimeError) as exc:
        print(json.dumps({"inventory_valid":False,"publication_authorized":False,"real_graph_publication_authorized":False,"error":str(exc)}));return 1
if __name__=="__main__":raise SystemExit(main())
