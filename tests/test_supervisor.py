import unittest
from system_validation.orchestrator import run
class SupervisorTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(run({})["plan"],[])
    def test_route(self):
        r=run({"logs":{"a":"USB disconnect\nGPU engine timeout\nthermal throttling"}})
        self.assertEqual(r["plan"],["connectivity","power","graphics","performance"])
        self.assertEqual({x["domain"] for x in r["records"]},set(r["plan"]))
    def test_rca(self):
        r=run({"logs":{"a":"USB error"}},lambda log,ctx:[{"line":1,"cause":"possible cable","check":"inspect cable"},{"line":99,"cause":"invalid","check":"invalid"}],lambda log:[])
        self.assertEqual(len(r["hypotheses"]),1)
    def test_power(self):
        r=run({"turbostat":"CPU Busy% PkgWatt\n- 40 15\n0 40 -"})
        self.assertEqual(r["plan"],["power"])
        self.assertEqual(len(r["records"]),2)
