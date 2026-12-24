"""Reproducible synthetic subsystem classification benchmark."""
import json
from time import perf_counter
from validation import analyze

CASES = [
    ("PCIe link timeout", {"pcie"}),
    ("USB enumeration error", {"usb"}),
    ("wlan association timeout", {"wifi"}),
    ("Bluetooth pairing failed", {"bluetooth"}),
    ("Out of memory", {"memory"}),
    ("boot complete", set()),
    ("USB disconnect\nPCIe error", {"usb","pcie"}),
    ("Bluetooth initialized", set()),
    ("network ready", set()),
    ("wireless authentication rejected", {"wifi"}),
]

def evaluate(classifier=analyze):
    tp = fp = fn = exact = 0
    start = perf_counter()
    for log, expected in CASES:
        predicted = {f["subsystem"] for f in classifier(log)["findings"]}
        tp += len(predicted & expected)
        fp += len(predicted - expected)
        fn += len(expected - predicted)
        exact += predicted == expected
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    return {"cases":len(CASES),"exact_match":exact/len(CASES),"precision":precision,"recall":recall,"f1":2*precision*recall/(precision+recall) if precision+recall else 0,"elapsed_ms":(perf_counter()-start)*1000,"scope":"synthetic rule-based baseline only"}

if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
