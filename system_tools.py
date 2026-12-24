"""Read-only, allowlisted Linux diagnostics; no shell or privilege escalation."""
import platform
import subprocess
import shutil

COMMANDS = {"pci": ("lspci", "-nn"), "usb": ("lsusb",), "network": ("ip", "-brief", "link"), "memory": ("free", "-m"), "cpu": ("lscpu",)}

def collect(name):
    if name not in COMMANDS:
        raise ValueError("Unknown diagnostic")
    if platform.system() != "Linux":
        return {"status":"unsupported_platform","output":""}
    command = COMMANDS[name]
    executable = shutil.which(command[0])
    if not executable:
        return {"status":"unavailable","output":""}
    try:
        result = subprocess.run([executable, *command[1:]], capture_output=True, text=True, errors="replace", timeout=10, check=False)
        return {"status":"ok" if result.returncode == 0 else "error", "output":result.stdout[:24000], "returncode":result.returncode}
    except (OSError, subprocess.TimeoutExpired):
        return {"status":"error","output":""}

if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=COMMANDS)
    print(json.dumps(collect(parser.parse_args().name), indent=2))
