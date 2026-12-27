"""Render a Kubernetes Job as JSON using only the Python standard library."""
import json
import re
import sys
from pathlib import Path


def render(image):
    if not re.fullmatch(r"[a-z0-9][a-z0-9./:_-]*(?:@sha256:[0-9a-f]{64})?", image):
        raise ValueError("Invalid image reference")
    job = json.loads(Path(__file__).with_name("job.json").read_text())
    job["spec"]["template"]["spec"]["containers"][0]["image"] = image
    return job


if __name__ == "__main__":
    print(json.dumps(render(sys.argv[1]), indent=2))
