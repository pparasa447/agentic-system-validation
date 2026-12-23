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
python3 -m unittest discover -s tests -v
```

## Architecture

Log input → deterministic classifier → evidence-linked findings → JSON report.

## Roadmap

- [x] Baseline log triage and unit tests
- [x] GitHub Actions workflow configuration
- [ ] Local LLM analysis with structured output and evaluation
- [ ] LangGraph orchestration with bounded execution
- [ ] RAG knowledge base and MCP tools
- [ ] Dashboard and regression reporting

## Data and safety

Sample logs are synthetic. Do not submit confidential logs, credentials or proprietary test data. Future execution agents will use allowlisted commands and human approval for state-changing operations.

This is an independent personal project, not affiliated with any employer.
