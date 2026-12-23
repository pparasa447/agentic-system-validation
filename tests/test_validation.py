import unittest
from validation import analyze

class ValidationTests(unittest.TestCase):
    def test_pcie(self):
        result = analyze("boot complete\nPCIe link timeout")
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["findings"][0]["line"], 2)
        self.assertEqual(result["findings"][0]["subsystem"], "pcie")

    def test_clean(self):
        self.assertEqual(analyze("boot complete")["status"], "no_known_patterns")

    def test_multiple(self):
        result = analyze("USB disconnect\nBluetooth pairing failed\nOut of memory")
        self.assertEqual(len(result["findings"]), 3)

    def test_empty(self):
        self.assertEqual(analyze("")["findings"], [])

if __name__ == "__main__":
    unittest.main()
