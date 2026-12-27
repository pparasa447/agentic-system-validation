"""Enforce the existing synthetic rule classifier baseline."""
import json
from benchmark import evaluate

result = evaluate()
print(json.dumps(result))
if result["cases"] != 10 or result["exact_match"] < .90 or result["f1"] < .93:
    raise SystemExit("Classifier regression")
