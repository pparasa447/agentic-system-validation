# Agentic System Validation

[![Python CI](https://github.com/pparasa447/agentic-system-validation/actions/workflows/ci.yml/badge.svg)](https://github.com/pparasa447/agentic-system-validation/actions/workflows/ci.yml)

An open-source system validation project exploring evidence-grounded AI agents for regression testing and failure triage.

## Current implementation

Phase 1: deterministic Python log classification for PCIe, USB, Wi-Fi, Bluetooth and memory. Findings include original evidence, line numbers and suggested diagnostic checks. These are hypotheses, not confirmed root causes. No known patterns does not mean a system passed validation.

## Quick start

Python 3.11+; no external dependencies.

```bash
git clone https://github.com/pparasa447/agentic-system-validation.git
cd agentic-system-validation
python3 validation.py sample_logs/system.log
python3 -m unittest discover -s tests -p 'test_validation.py' -v
```

## Local AI analysis (Phase 2)

Install Ollama from https://ollama.com and start its local service. Then:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-ai.txt
ollama pull qwen2.5:3b
python ai_validation.py sample_logs/system.log
python -m unittest discover -s tests -v
```

LangGraph runs a bounded classify → propose → report workflow. The local model proposes hypotheses; the verifier checks line references and attaches original evidence. It does not establish that the hypothesis is true. No commands are executed. CI uses a mock inference function, so real model quality and availability require separate local testing. Inputs are limited to 24,000 characters. The rule-only CLI still needs no dependencies.

## Phase 3: Retrieval and MCP

After installing requirements-ai.txt and starting Ollama:

```bash
python agents.py sample_logs/system.log
python mcp_server.py
```

The MCP server uses stdio; configure an MCP client to launch the Python interpreter in your virtual environment with the absolute path to mcp_server.py. Tools classify_log and search_knowledge accept text only. They do not execute commands or access arbitrary files.

The retrieval baseline ranks five original diagnostic notes by token overlap and injects selected notes into the LLM context. This is lexical RAG, not embedding-based retrieval. The planner, retrieval, analyst and reporter are bounded graph nodes, with one LLM call; no autonomous hardware execution or independent multi-LLM agents yet. Tests mock inference and call tool functions directly; protocol and real-model testing remain outstanding.

## Architecture

Log input → deterministic classifier → evidence-linked findings → JSON report.

## Roadmap

- [x] Baseline log triage and unit tests
- [x] GitHub Actions workflow configuration
- [x] Local LLM integration and structured output
- [ ] Real-model quality evaluation
- [x] LangGraph orchestration with bounded execution
- [x] Lexical RAG knowledge base and read-only MCP tools
- [ ] Dashboard and regression reporting

## Data and safety

Sample logs are synthetic. Do not submit confidential logs, credentials or proprietary test data. Future execution agents will use allowlisted commands and human approval for state-changing operations.

This is an independent personal project, not affiliated with any employer.
