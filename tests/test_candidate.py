# SPDX-FileCopyrightText: 2026 Teachometry
# SPDX-License-Identifier: Apache-2.0
"""Offline contract, synthetic isolation, and packaging negative tests."""
import copy,json,subprocess,sys,tempfile,unittest,warnings,zipfile,shutil
from pathlib import Path
from validate import validate,read,ROOT
from make_example import encoded_example
from verify_package import verify_bytes,zip_bytes,directory_bytes,sha,ALL,LICENSE_MAP,SCOPE,LICENSE_HASHES
from make_schema import FIVE,VERSION,BASE,SCHEMA,build_schema
from check_preview import check
from jsonschema import Draft202012Validator
FIXTURE=ROOT/"examples"/"synthetic.json"
class Contract(unittest.TestCase):
    def setUp(self):self.d=read(FIXTURE)
    def rejected(self,code):
        errors,_=validate(self.d); self.assertTrue(any(x.startswith(code) for x in errors),errors)
    def test_valid(self):self.assertEqual(validate(self.d),([],[]))
    def test_generator(self):self.assertEqual(FIXTURE.read_bytes(),encoded_example())
    def test_required(self):
        del self.d["contract_version"];self.rejected("SCHEMA")
    def test_purpose(self):
        self.d["purpose"]="internal_draft";self.rejected("DEMO_PURPOSE")
    def test_synthetic(self):
        self.d["knowledge"][0]["synthetic"]=False;self.rejected("DEMO_NON_SYNTHETIC")
    def test_namespace(self):
        self.d["knowledge"][0]["id"]="OUTSIDE.ID";self.rejected("DEMO_NAMESPACE")
    def test_legacy_ids(self):
        self.d["legacy_source_ids"]=["OUTSIDE.ID"];self.rejected("DEMO_LEGACY_FORBIDDEN")
    def test_legacy_record(self):
        self.d["knowledge"][0]["legacy"]={"source_id":"OUTSIDE.ID","pointer":"/nodes/0","record":{"x":"not allowed"}};self.rejected("DEMO_LEGACY_FORBIDDEN")
    def test_artifact(self):
        self.d["sources"][0]["artifact"]="../outside.json";self.d["sources"][0]["sha256"]="0"*64;self.rejected("DEMO_EXTERNAL_PAYLOAD_FORBIDDEN")
    def test_url(self):
        self.d["sources"][0]["url"]="https://example.invalid/";self.rejected("DEMO_EXTERNAL_PAYLOAD_FORBIDDEN")
    def test_rights(self):
        self.d["sources"][0]["rights"]={"status":"approved","license_id":"invented","basis":"fake"};self.rejected("DEMO_RIGHTS_PENDING")
    def test_review(self):
        self.d["knowledge"][0]["review"]={"status":"verified","reviewer":{"id":"invented","kind":"human"},"date":"2026-01-01","note":"invented"};self.rejected("DEMO_REVIEW_MUST_BE_UNATTESTED")
    def test_duplicate(self):
        self.d["domains"][0]["id"]=self.d["knowledge"][0]["id"];self.rejected("DUPLICATE_ID")
    def test_endpoint(self):
        self.d["relations"][0]["target"]="PUBDEMO.MISSING";self.rejected("ENDPOINT_TYPE")
    def test_source(self):
        self.d["knowledge"][0]["evidence"][0]["source_id"]="PUBDEMO.MISSING";self.rejected("SOURCE_MISSING")
    def test_origin(self):
        self.d["knowledge"][0]["evidence"][0]["role"]="support";self.rejected("ORIGIN_REQUIRED")
    def test_domain(self):
        self.d["relations"].pop(0);self.rejected("PRIMARY_DOMAIN")
    def test_cycle(self):
        r=copy.deepcopy(next(r for r in self.d["relations"] if r["relation_type"]=="suggested_prerequisite"));r["id"]="PUBDEMO.CYCLE";r["source"],r["target"]=r["target"],r["source"];self.d["relations"].append(r);self.rejected("SUGGESTED_PREREQUISITE_CYCLE")
    def test_binding(self):
        self.d["mappings"][0]["graph_revision"]="PUBDEMO.WRONG";self.rejected("MAPPING_VERSION")
    def test_duplicate_mapping(self):
        r=copy.deepcopy(self.d["mappings"][0]);r["id"]="PUBDEMO.OTHERMAP";self.d["mappings"].append(r);self.rejected("DUPLICATE_MAPPING_TARGET")
    def test_locator(self):
        self.d["requirements"][0]["locator"]="wrong";self.rejected("REQUIREMENT_SOURCE_LOCATOR")
    def test_official(self):
        self.d["curricula"][0]["framework_kind"]="official";self.rejected("CURRICULUM_SYNTHETIC")
    def test_contrast(self):
        self.d["diagnostic_cases"][0]["contrast_cases"].pop(1);self.rejected("DIAGNOSTIC_CONTRAST")
    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.json";p.write_text('{"a":1,"a":2}',encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"DUPLICATE_JSON_KEY"):read(p)
    def test_publication(self):
        p=subprocess.run([sys.executable,"-B",str(ROOT/"validate.py"),str(FIXTURE),"--require-publishable"],capture_output=True,text=True,encoding="utf-8");self.assertNotEqual(p.returncode,0);self.assertFalse(json.loads(p.stdout)["publication_authorized"])
class Inventory(unittest.TestCase):
    def setUp(self):self.files={n:(ROOT/n).read_bytes() for n in ALL}
    def test_inventory(self):self.assertEqual(verify_bytes(self.files)["files"],len(ALL))
    def test_extra(self):
        self.files["private.json"]=b"x"
        with self.assertRaisesRegex(ValueError,"FILE_SET"):verify_bytes(self.files)
    def test_tamper(self):
        self.files["examples/synthetic.json"]+=b" "
        with self.assertRaisesRegex(ValueError,"FILE_DIGEST"):verify_bytes(self.files)
    def test_rehash_approval(self):
        a=json.loads(self.files["release-scope.json"]);a["real_graph_publication_authorized"]=True;self.files["release-scope.json"]=json.dumps(a).encode()
        m=json.loads(self.files["manifest.json"])
        for r in m["files"]:
            if r["path"]=="release-scope.json":
                r["sha256"]=sha(self.files[r["path"]]);r["bytes"]=len(self.files[r["path"]])
        self.files["manifest.json"]=json.dumps(m).encode();self.files["SHA256SUMS"]="".join(sha(self.files[n])+"  "+n+"\n" for n in sorted(ALL-{"SHA256SUMS"})).encode()
        with self.assertRaisesRegex(ValueError,"FRAMEWORK_REAL_DATA_SCOPE_MISMATCH"):verify_bytes(self.files)
    def make_zip(self,p,extra=None):
        with zipfile.ZipFile(p,"w") as z:
            for k,b in self.files.items():z.writestr(k,b)
            if extra:
                with warnings.catch_warnings():warnings.simplefilter("ignore");z.writestr(*extra)
    def test_zip_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.zip";self.make_zip(p);self.assertEqual(zip_bytes(p),self.files)
    def test_zip_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.zip";self.make_zip(p,("../escape.json",b"x"))
            with self.assertRaisesRegex(ValueError,"UNEXPECTED_OR_DUPLICATE"):zip_bytes(p)
    def test_zip_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.zip";self.make_zip(p,("README.md",b"x"))
            with self.assertRaisesRegex(ValueError,"UNEXPECTED_OR_DUPLICATE"):zip_bytes(p)
    def test_dir_extra(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/"rogue").mkdir()
            with self.assertRaisesRegex(ValueError,"UNEXPECTED_DIRECTORY"):directory_bytes(p)
    def test_package_publication(self):
        p=subprocess.run([sys.executable,"-B",str(ROOT/"verify_package.py"),"--require-publishable",*(["--checkout"] if (ROOT/".git").is_dir() else [])],capture_output=True,text=True,encoding="utf-8");self.assertEqual(p.returncode,2);self.assertFalse(json.loads(p.stdout)["publication_authorized"])
class FiveSubjects(unittest.TestCase):
    def setUp(self):self.d=read(FIXTURE)
    def test_preview_version(self):
        self.assertEqual(self.d["contract_version"],VERSION)
        self.assertEqual(read(BASE)["properties"]["contract_version"]["const"],"0.3.0")
        self.assertEqual(read(SCHEMA)["properties"]["contract_version"]["const"],VERSION)
    def test_schema_rebuild(self):self.assertEqual(build_schema(),SCHEMA.read_bytes())
    def test_only_declared_extension(self):
        baseline=read(BASE);preview=read(SCHEMA)
        preview["title"]=baseline["title"];preview["description"]=baseline["description"]
        preview["properties"]["contract_version"]=baseline["properties"]["contract_version"]
        for d in ("domain","knowledge"):
            items=preview["$defs"][d]["properties"]["subject_tags"]["items"]["enum"]
            self.assertEqual(items,list(FIVE));del items[-2:]
        items=preview["$defs"]["curriculum"]["properties"]["subject"]["enum"]
        self.assertEqual(items[-2:],["biology","geography"]);del items[-2:]
        self.assertEqual(preview,baseline)
    def test_original_rejects_extension(self):
        self.d["contract_version"]="0.3.0"
        e=list(Draft202012Validator(read(BASE)).iter_errors(self.d))
        self.assertTrue(any("biology" in x.message for x in e));self.assertTrue(any("geography" in x.message for x in e))
    def test_preview_rejects_old_version(self):
        self.d["contract_version"]="0.3.0";self.assertTrue(validate(self.d)[0])
    def test_five_subjects(self):
        self.assertEqual({s for k in self.d["knowledge"] for s in k["subject_tags"]},set(FIVE))
        self.assertEqual({c["subject"] for c in self.d["curricula"]},set(FIVE))
        self.assertEqual(len(self.d["diagnostic_cases"]),5)
        for x in self.d["diagnostic_cases"]:
            self.assertEqual({c["reasoning_state"] for c in x["contrast_cases"]},{"supported","contradicted","not_shown"})
    def test_extra_subject(self):
        self.d["knowledge"][0]["subject_tags"]=["unlisted"];self.assertTrue(validate(self.d)[0])
    def test_curriculum_other_out_of_scope(self):
        self.d["curricula"][0]["subject"]="other";self.assertTrue(any(e.startswith("DEMO_SUBJECT_OUT_OF_SCOPE") for e in validate(self.d)[0]))
    def test_math_support_stays_out_of_scope(self):
        r=copy.deepcopy(self.d["relations"][0]);r["id"]="PUBDEMO.XSUPPORT";r["relation_type"]="math_support";r["target"]="PUBDEMO.K.BIO";self.d["relations"].append(r)
        self.assertTrue(any(e.startswith("DEMO_MATH_SUPPORT_UNSUPPORTED") for e in validate(self.d)[0]))
    def test_integrated_check(self):
        result=check(checkout=(ROOT/".git").is_dir());self.assertTrue(result["fixture_valid"]);self.assertFalse(result["publication_authorized"])
    def test_integrated_rejects_rehashed_semantic_or_fixture_drift(self):
        files={n:(ROOT/n).read_bytes() for n in ALL}
        for payload in ("bad-semantic","benign-but-not-approved-fixture"):
            with self.subTest(payload=payload),tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp);d=copy.deepcopy(self.d)
                if payload=="bad-semantic":d["knowledge"][0]["synthetic"]=False
                else:d["knowledge"][0]["descriptions"]["en"]+=" Extra invented wording."
                files["examples/synthetic.json"]=json.dumps(d).encode()
                m=json.loads(files["manifest.json"])
                for r in m["files"]:
                    if r["path"]=="examples/synthetic.json":
                        r["sha256"]=sha(files[r["path"]]);r["bytes"]=len(files[r["path"]])
                files["manifest.json"]=json.dumps(m).encode()
                files["SHA256SUMS"]="".join(sha(files[n])+"  "+n+"\n" for n in sorted(ALL-{"SHA256SUMS"})).encode()
                for n,b in files.items():
                    x=p/n;x.parent.mkdir(parents=True,exist_ok=True);x.write_bytes(b)
                self.assertTrue(verify_bytes(files)["inventory_valid"])
                with self.assertRaisesRegex(ValueError,"FIXTURE_VALIDATION|FIXTURE_REBUILD_MISMATCH"):check(p)
class PublicDistribution(unittest.TestCase):
    def setUp(self):self.files={n:(ROOT/n).read_bytes() for n in ALL}
    def rehash(self,path):
        m=json.loads(self.files["manifest.json"])
        for r in m["files"]:
            if r["path"]==path:r["sha256"]=sha(self.files[path]);r["bytes"]=len(self.files[path])
        self.files["manifest.json"]=json.dumps(m).encode()
        self.files["SHA256SUMS"]="".join(sha(self.files[n])+"  "+n+"\n" for n in sorted(ALL-{"SHA256SUMS"})).encode()
    def test_authorized_framework_not_real_graph(self):
        scope=json.loads(self.files["release-scope.json"]);result=verify_bytes(self.files)
        self.assertTrue(scope["framework_distribution_authorized"])
        for k in ("real_graph_included","real_graph_formal_admission_authorized","real_graph_publication_authorized"):self.assertFalse(scope[k])
        self.assertTrue(result["framework_distribution_authorized"]);self.assertFalse(result["publication_authorized"]);self.assertFalse(result["real_graph_publication_authorized"])
    def test_checkout_byte_preservation(self):
        self.assertIn(b"* -text\n",self.files[".gitattributes"])
        self.assertEqual(LICENSE_MAP[".gitattributes"][1],"Apache-2.0")
    def test_standard_license_texts(self):
        for name,digest in LICENSE_HASHES.items():self.assertEqual(sha(self.files[name]),digest)
    def test_manifest_exact_license_scope(self):
        for r in json.loads(self.files["manifest.json"])["files"]:
            self.assertEqual((r["component"],r["license"]),LICENSE_MAP[r["path"]])
        self.assertEqual(LICENSE_MAP["examples/case-specs.json"][1],"CC-BY-4.0")
        self.assertEqual(LICENSE_MAP["examples/synthetic.json"][1],"CC-BY-4.0")
        self.assertEqual(LICENSE_MAP["schema/teachometry-kg.schema.json"][1],"Apache-2.0")
    def test_rehashed_license_changes_are_rejected(self):
        self.files["LICENSE"]+=b" ";self.rehash("LICENSE")
        with self.assertRaisesRegex(ValueError,"LICENSE_TEXT_MISMATCH"):verify_bytes(self.files)
    def test_renaming_fixture_license_refused(self):
        m=json.loads(self.files["manifest.json"])
        next(r for r in m["files"] if r["path"]=="examples/synthetic.json")["license"]="Apache-2.0"
        self.files["manifest.json"]=json.dumps(m).encode()
        self.files["SHA256SUMS"]="".join(sha(self.files[n])+"  "+n+"\n" for n in sorted(ALL-{"SHA256SUMS"})).encode()
        with self.assertRaisesRegex(ValueError,"MANIFEST_LICENSE_SCOPE"):verify_bytes(self.files)
    def test_geography_written_scale(self):
        d=read(FIXTURE)
        geo=next(r for r in d["knowledge"] if "geography" in r["subject_tags"])
        self.assertIn("written",geo["labels"]["en"])
        case=next(x for x in d["diagnostic_cases"] if x["id"].endswith(".GEO"))
        self.assertIn("written scale",case["prompt"]);self.assertNotIn("line scale",case["prompt"])
    @unittest.skipUnless(shutil.which("git"),"Git not installed; archive mode is still supported")
    def test_checkout_and_export_separation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for n,b in self.files.items():
                path=p/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
            subprocess.run(["git","init","-q"],cwd=p,check=True)
            subprocess.run(["git","add","--all"],cwd=p,check=True)
            with self.assertRaisesRegex(ValueError,"UNEXPECTED_DIRECTORY"):directory_bytes(p)
            self.assertEqual(set(directory_bytes(p,checkout=True)),ALL)
            self.assertTrue(check(p,checkout=True)["framework_distribution_authorized"])
            (p/"unexpected.txt").write_text("do not include")
            with self.assertRaisesRegex(ValueError,"UNEXPECTED_FILE"):directory_bytes(p,checkout=True)
    def test_integrated_formal_publication_blocked(self):
        p=subprocess.run([sys.executable,"-B",str(ROOT/"check_preview.py"),"--require-publishable",*(["--checkout"] if (ROOT/".git").is_dir() else [])],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(p.returncode,2)
        r=json.loads(p.stdout);self.assertTrue(r["framework_distribution_authorized"]);self.assertFalse(r["real_graph_publication_authorized"])
if __name__=="__main__":unittest.main()


