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
python -m unittest discover -s tests -p 'test_ai_validation.py' -v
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

## Phase 4: Web application

Install app dependencies with `pip install -r requirements-app.txt`. Run `streamlit run dashboard.py` for the dashboard or `uvicorn api:app` for REST endpoints and Swagger docs at http://127.0.0.1:8000/docs.

Rules mode requires no model. Lexical and semantic modes require Ollama and `ollama pull qwen2.5:3b`; semantic mode also requires `ollama pull nomic-embed-text`. Semantic search uses an ephemeral Chroma collection with explicit local embeddings; it rebuilds the five-note index per request. Distances are not confidence scores.

Docker: `docker compose up --build`. Dashboard: http://localhost:8501. API: http://localhost:8000/docs. For AI modes the host Ollama service must be reachable from containers at host.docker.internal:11434; configure host binding/firewall as needed, without exposing Ollama publicly. Rules mode works without Ollama. These services are local development prototypes, not authenticated public services. CI uses mock embeddings and inference; live model quality is unverified.

## Release candidate 1.0.0-rc.1

Run `python benchmark.py` for synthetic baseline precision, recall, F1 and timing. The ten cases include a deliberately unsupported Wi-Fi phrasing; this is not a real-world accuracy claim. Run `python system_tools.py cpu` (Linux only) for fixed read-only diagnostics; other choices are pci, usb, network and memory. Missing utilities are reported, not installed automatically. The dashboard optionally saves summary counts in a local SQLite file in your home directory; no raw logs are stored. Container history is not persisted across container replacement by default.

Full tests: `python -m unittest discover -s tests -v` after installing requirements-app.txt. CI includes MCP stdio handshake and tool invocation, mocked model/embedding tests and a Docker API health smoke test. Live Ollama quality remains a manual release gate. See CHANGELOG.md and SECURITY.md.

## Architecture

Log input → deterministic classifier → evidence-linked findings → JSON report.

## Roadmap

- [x] Baseline log triage and unit tests
- [x] GitHub Actions workflow configuration
- [x] Local LLM integration and structured output
- [ ] Real-model quality evaluation
- [x] LangGraph orchestration with bounded execution
- [x] Lexical RAG knowledge base and read-only MCP tools
- [x] Dashboard, REST API, semantic retrieval and Docker configuration
- [x] Opt-in regression history and synthetic benchmark
- [ ] Stable release after live validation

## Data and safety

Sample logs are synthetic. Do not submit confidential logs, credentials or proprietary test data. Future execution agents will use allowlisted commands and human approval for state-changing operations.

This is an independent personal project, not affiliated with any employer.
