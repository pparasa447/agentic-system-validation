"""Explicit local, bounded capture; never uploads or clears device logs."""
import argparse
import subprocess
from pathlib import Path

COMMANDS = {
    "linux": ["journalctl", "-k", "-f", "-n", "0", "--no-pager", "-o", "short-iso-precise"],
    "android": ["adb", "logcat", "-T", "1", "-v", "epoch"],
}

def capture(source, destination, seconds=30):
    if source not in COMMANDS or not 1 <= seconds <= 300:
        raise ValueError("Invalid source or duration")
    # Exclusive creation prevents accidental overwrite. Output may contain private data.
    with Path(destination).open("xb") as output:
        with subprocess.Popen(COMMANDS[source], stdout=output, stderr=subprocess.DEVNULL) as process:
            try:
                code = process.wait(timeout=seconds)
                if code:
                    raise RuntimeError(f"Capture command exited with {code}")
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=COMMANDS)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--seconds", type=int, default=30)
    args = parser.parse_args()
    capture(args.source, args.destination, args.seconds)
