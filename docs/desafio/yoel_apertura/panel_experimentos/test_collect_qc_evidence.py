import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest

from collect_qc_evidence import collect, TAGS


class ReadOnlyFake:
    def __init__(self, orders=None):
        self.calls = []
        self.pages = list(orders or [{"orders": [], "length": 0}])
        self.api = NS(post=self.post)
    def post(self, endpoint, request):
        assert endpoint == "backtests/orders/read"
        assert 0 <= request["end"] - request["start"] < 100
        self.calls.append((endpoint, request["start"]))
        return self.pages.pop(0)
    def log_page(self, project, backtest, tag, start, end):
        assert 0 <= end-start < 100
        self.calls.append((tag, start))
        return {"logs": [], "length": 0}


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.spec = {"schema": "yoel-qc-plan-v1", "id": "TEST", "base_parameters": {"checks":"m5"},
                     "variants": {"control": {}}, "source_commit": "8bd3474df8bedb62048de0ca12ddc55a54c5e508"}
        self.spec_path, self.state_path = self.root/"spec.json", self.root/"state.json"
        self.spec_path.write_text(json.dumps(self.spec))
        fingerprint = hashlib.sha256(json.dumps(self.spec, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        self.state = {"schema":"yoel-qc-state-v1", "plan_sha256":fingerprint, "project_id":123,
                      "baseline_fill_by_fill_parity":"NOT_YET_VERIFIED", "runs":{"control":{
                          "status":"COMPLETED", "backtest_id":"recorded-backtest", "parameters":{"checks":"m5"}}}}
        self.write_state()
    def write_state(self): self.state_path.write_text(json.dumps(self.state))

    def test_loading_pagination_raw_bytes_hashes_and_no_state_write(self):
        api=ReadOnlyFake([{"status":"loading","progress":.5,"success":True},
                          {"orders":[{"id":1},{"id":2}],"length":3},
                          {"orders":[{"id":3}],"length":3}, {"orders":[],"length":3}])
        before=self.state_path.read_bytes()
        result=collect(self.spec_path,self.state_path,"control",self.root/"out",api,max_pages=20)
        self.assertEqual(result["status"],"COLLECTED")
        self.assertEqual(result["datasets"]["orders"]["count"],3)
        self.assertEqual([x[1] for x in api.calls if x[0]=="backtests/orders/read"],[0,0,2,3])
        self.assertEqual(self.state_path.read_bytes(),before)
        for record in result["files"]:
            self.assertEqual(hashlib.sha256((self.root/"out"/record["path"]).read_bytes()).hexdigest(),record["sha256"])

    def test_loading_consumes_global_budget_without_completeness_claim(self):
        api=ReadOnlyFake([{"status":"loading","progress":0}]*3)
        result=collect(self.spec_path,self.state_path,"control",self.root/"out",api,max_pages=3)
        self.assertEqual(result["status"],"INCOMPLETE")
        self.assertEqual(result["requests_used"],3)
        self.assertFalse(result["datasets"]["orders"]["complete"])
        self.assertEqual(len(api.calls),3)

    def test_empty_or_missing_order_fields_preserved_but_not_accepted(self):
        for i,response in enumerate(({"orders":[],"length":4},{"length":0})):
            with self.subTest(response=response):
                result=collect(self.spec_path,self.state_path,"control",self.root/str(i),ReadOnlyFake([response]),max_pages=20)
                self.assertEqual(result["status"],"INCOMPLETE")
                self.assertFalse(result["datasets"]["orders"]["complete"])
                self.assertTrue((self.root/str(i)/"orders/page_0001.json").exists())

    def test_plan_mismatch_and_incomplete_state_do_not_contact_cloud(self):
        for field,value in (("plan_sha256","bad"),("status","RUNNING")):
            state=json.loads(self.state_path.read_text())
            if field=="status":state["runs"]["control"][field]=value
            else:state[field]=value
            self.state_path.write_text(json.dumps(state));api=ReadOnlyFake()
            with self.assertRaises(ValueError):
                collect(self.spec_path,self.state_path,"control",self.root/field,api)
            self.assertEqual(api.calls,[])
            self.write_state()

    def test_existing_output_rejected_and_valid_empty_collection_is_explicit(self):
        out=self.root/"out";api=ReadOnlyFake()
        result=collect(self.spec_path,self.state_path,"control",out,api,max_pages=20)
        self.assertEqual(result["status"],"COLLECTED")
        self.assertEqual(result["datasets"]["orders"]["count"],0)
        self.assertEqual(set(result["datasets"]),{"orders", *TAGS})
        api=ReadOnlyFake()
        with self.assertRaises(FileExistsError): collect(self.spec_path,self.state_path,"control",out,api)
        self.assertEqual(api.calls,[])


if __name__=="__main__":unittest.main()
