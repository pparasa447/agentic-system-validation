"""Replay a saved log at a configurable rate; not live hardware capture."""
import argparse
import time
from pathlib import Path
from validation import analyze
import json

def replay(lines, delay=0.1, emit=print, sleep=time.sleep):
    if delay < 0:
        raise ValueError("Delay must be nonnegative")
    for number, line in enumerate(lines, 1):
        emit(line.rstrip("\n"))
        for finding in analyze(line)["findings"]:
            emit(json.dumps({"event":"finding", **finding, "line":number}))
        if delay:
            sleep(delay)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--delay", type=float, default=0.1)
    args = parser.parse_args()
    with args.file.open(encoding="utf-8", errors="replace") as stream:
        replay(stream, args.delay, emit=lambda text: print(text, flush=True))
