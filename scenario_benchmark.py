"""Evaluate timestamped synthetic scenarios independently of the LLM."""
import json
from pathlib import Path
from validation import analyze

ROOT = Path(__file__).parent / "sample_logs" / "complex"

def evaluate():
    cases = json.loads((ROOT / "manifest.json").read_text())
    results = []
    for case in cases:
        log = (ROOT / case["file"]).read_text()
        findings = analyze(log)["findings"]
        predicted = sorted({f["subsystem"] for f in findings})
        expected = sorted(case["expected_subsystems"])
        results.append({"file":case["file"],"expected":expected,"predicted":predicted,
                        "exact_match":expected == predicted,"finding_lines":[f["line"] for f in findings]})
    return {"cases":results,"exact_match":sum(r["exact_match"] for r in results)/len(results)}

if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
