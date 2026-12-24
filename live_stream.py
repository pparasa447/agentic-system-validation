"""Bounded local subprocess stream; no shell, no arbitrary commands."""
import asyncio
from capture_logs import COMMANDS

async def stream_lines(source, seconds=15, max_lines=1000):
    if source not in COMMANDS or not 1<=seconds<=60 or not 1<=max_lines<=1000:
        raise ValueError("Invalid stream limits")
    process=await asyncio.create_subprocess_exec(*COMMANDS[source],stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL,limit=65536)
    deadline=asyncio.get_running_loop().time()+seconds
    try:
        for _ in range(max_lines):
            remaining=deadline-asyncio.get_running_loop().time()
            if remaining<=0:
                break
            try:
                line=await asyncio.wait_for(process.stdout.readline(),remaining)
            except asyncio.TimeoutError:
                break
            if not line:
                break
            yield line.decode("utf-8",errors="replace").rstrip()
    finally:
        if process.returncode is None:
            try:
                process.terminate()
            except ProcessLookupError:
                pass
            try:
                await asyncio.wait_for(process.wait(),3)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
