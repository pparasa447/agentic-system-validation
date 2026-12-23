"""Deterministic baseline for evidence-based system log triage."""
import argparse
import json
import re
from pathlib import Path

RULES = (
    ("pcie", r"pcie.*(?:error|timeout)|aer:.*error", "Inspect PCIe link and AER counters."),
    ("usb", r"usb.*(?:disconnect|error|timeout)", "Inspect USB cable, power and enumeration."),
    ("wifi", r"wlan.*(?:disconnect|timeout)|wifi.*(?:failure|timeout)", "Inspect association and driver logs."),
    ("bluetooth", r"bluetooth.*(?:error|timeout|failed)", "Inspect controller and pairing logs."),
    ("memory", r"out of memory|oom-kill", "Inspect memory pressure and process usage."),
)

def analyze(log: str) -> dict:
    findings = []
    for number, line in enumerate(log.splitlines(), 1):
        for subsystem, pattern, suggestion in RULES:
            if re.search(pattern, line, re.IGNORECASE):
                findings.append({"subsystem": subsystem, "line": number,
                                 "evidence": line, "suggestion": suggestion})
    return {"status": "review_required" if findings else "no_known_patterns",
            "findings": findings}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.log.read_text(encoding="utf-8", errors="replace")), indent=2))

if __name__ == "__main__":
    main()
