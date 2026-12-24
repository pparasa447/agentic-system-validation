import argparse,json
from pathlib import Path
from system_validation.orchestrator import run
from ai_validation import ollama
def main():
    p=argparse.ArgumentParser()
    p.add_argument("input",type=Path)
    p.add_argument("--ai",action="store_true")
    a=p.parse_args()
    if a.input.stat().st_size>16_000_000: p.error("Input too large")
    infer=(lambda log,ctx:ollama(log,ctx,"qwen2.5:3b")) if a.ai else None
    print(json.dumps(run(json.loads(a.input.read_text()),infer),indent=2))
if __name__=="__main__": main()
