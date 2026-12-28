# Agentic System Validation

[![Python CI](https://github.com/pparasa447/agentic-system-validation/actions/workflows/ci.yml/badge.svg)](https://github.com/pparasa447/agentic-system-validation/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

**Evidence-grounded system log triage using local LLMs, LangGraph, RAG and MCP.**

An independent engineering portfolio project by Pratap Parasa. Release candidate 1.0.0-rc.1 (source preparation; not a published stable release).

## Features

- Deterministic PCIe, USB, WLAN, Bluetooth and memory log classification.
- Local Ollama inference with original log line references and unverified diagnostic hypotheses.
- Lexical and ChromaDB semantic retrieval over five original diagnostic notes.
- Streamlit dashboard, FastAPI REST service, JSON reports and opt-in SQLite summary history.
- Read-only MCP tools and separate allowlisted Linux diagnostics.
- Docker Compose and automated Python, API, MCP and container checks.

## Architecture

```mermaid
flowchart TD
  UI[Streamlit dashboard] --> S[Shared service]
  API[FastAPI] --> S
  S --> R[Rule classifier]
  S --> P[LangGraph planner]
  P --> K[Lexical or semantic retrieval]
  K --> A[Ollama analysis]
  A --> V[Line reference verification]
  V --> J[JSON report]
  R --> J
  K --> C[(ChromaDB / local notes)]
  MCP[MCP stdio server] --> R
  MCP --> L[Lexical retrieval]
```

The graph is bounded and uses one LLM call, not independent autonomous agents. Linux diagnostics are separate CLI tools.

## Quick start

Python 3.11 or 3.12. Rule-only analysis needs no third-party dependencies.

```bash
git clone https://github.com/pparasa447/agentic-system-validation.git
cd agentic-system-validation
python3 validation.py sample_logs/system.log
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-app.txt
python -m unittest discover -s tests -v
streamlit run dashboard.py
```

Open http://localhost:8501. Choose rules mode for offline analysis. Install and start [Ollama](https://ollama.com) for AI modes:

```bash
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
python agents.py sample_logs/system.log
```

The agents CLI uses lexical retrieval. Choose semantic mode in the dashboard or API for vector retrieval. The semantic index is ephemeral and rebuilt per request.

## Realistic scenario library

Five timestamped synthetic traces model dock resume/AER and USB recovery, WLAN roaming, Android memory pressure, Bluetooth/WLAN coexistence, and a healthy suspend/resume control. They include routine background events and cross-subsystem sequences. No logs are captured from Intel or other real devices; identifiers and measurements are illustrative. The manifest records scenario-level expected subsystem labels and injected event line numbers, not verified root causes.

```bash
python scenario_benchmark.py
python agents.py sample_logs/complex/thunderbolt_resume.log
python replay_logs.py sample_logs/complex/wifi_roaming.log --delay 0.1
```

Replay emits incremental rule findings with original line numbers. It simulates streaming, not live capture or streaming LLM inference. To analyze your own Linux logs, export a bounded, sanitized journal excerpt locally (for example, journalctl -k -n 100 --no-pager), review it for sensitive identifiers, and upload it to the dashboard. Keep input within 24,000 characters.

## Advanced multi-source diagnostics

Capture locally with explicit user action (requires journal permissions or an authorized ADB device). Capture is duration-bounded, not byte-bounded; use a short duration on noisy devices. Review and sanitize output before analysis or sharing. Never commit captures.

```bash
mkdir -p captures
python capture_logs.py linux captures/kernel.log --seconds 30
python capture_logs.py android captures/android.log --seconds 30
python advanced.py sample_logs/performance/kernel.log sample_logs/performance/android.log
python advanced.py sample_logs/performance/kernel.log sample_logs/performance/android.log --ai
```

The two performance fixtures are synthetic synchronized traces of thermal throttling, RAPL constraints, GPU timeout and frame deadline misses. The advanced CLI accepts up to 8 MB of files, chunks by complete lines (12,000 characters), preserves source and line references, and correlates timezone-aware ISO or epoch timestamps within ten seconds. Synchronize device clocks first. Correlation is bounded to 64 subsequent events and 1,000 links; it does not prove causation. AI is optional and processes at most eight finding-containing chunks by default; priority is a transparent 0–2 evidence heuristic, not calibrated confidence. The advanced CLI is separate from the dashboard and existing RAG pipeline. Capture does not perform simultaneous analysis; run analysis after capture. Real hardware and live model testing remain manual.

## API and Docker

```bash
uvicorn api:app --host 127.0.0.1 --port 8000
# In another terminal:
curl -X POST http://localhost:8000/analyze -H 'Content-Type: application/json' -d '{"log":"USB disconnect","mode":"rules"}'
```

Swagger: http://localhost:8000/docs. Modes: rules, lexical, semantic. Maximum input: 24,000 characters.

```bash
docker compose up --build
```

Dashboard: localhost:8501; API: localhost:8000. For AI modes, containers must reach host Ollama via host.docker.internal:11434. Configure binding and firewall locally; do not expose Ollama publicly. OLLAMA_URL overrides the trusted operator-configured endpoint. Container history is not persisted across replacement by default.

## MCP and Linux tools

Configure an MCP client to launch the virtual environment Python executable with the absolute path to mcp_server.py using stdio. Available tools: classify_log and search_knowledge. Neither executes commands.

```bash
python system_tools.py cpu
python system_tools.py pci
python system_tools.py usb
```

Linux only; also supports network and memory. Missing utilities are reported. No sudo or shell execution.

## Evaluation and quality

```bash
python benchmark.py
python -m unittest discover -s tests -v
```

The ten-case synthetic baseline is designed to yield 90% exact match, 100% precision, 87.5% recall and 93.3% F1; run the benchmark to reproduce. These are not LLM accuracy or real-world compliance metrics. CI tests mocked inference and embeddings, API requests, MCP stdio and Docker API health. Consult the CI badge for current results.

## Repository map

| File | Responsibility |
| --- | --- |
| validation.py | Rule classifier |
| ai_validation.py / agents.py | Local inference and orchestration |
| knowledge.py / semantic.py | Retrieval |
| mcp_server.py | MCP tools |
| api.py / dashboard.py / service.py | Application interfaces |
| system_tools.py / history.py / benchmark.py | Diagnostics, history, evaluation |
| tests/ | Automated checks |

## Release gates and safety

- Verify latest CI, live Ollama inference, semantic retrieval, dashboard and real Linux diagnostics before stable release.
- Model suggestions are hypotheses; line verification does not establish causal truth. No known patterns does not mean a system passed validation.
- Use synthetic or sanitized logs only. Do not expose unauthenticated services publicly.
- Dependencies use version ranges, not a reproducible lockfile. See [SECURITY.md](SECURITY.md) and [CHANGELOG.md](CHANGELOG.md).

MIT licensed. Independent personal project; not affiliated with any employer.

## Observability interfaces

The dashboard now includes multi-file analysis, regression comparison, telemetry sampling, live capture and escaped standalone HTML reports. Advanced lexical/semantic modes use a bounded LangGraph retrieval/analysis graph per selected chunk.

API: POST /advanced (sources mapping and mode), POST /compare (baseline and candidate mappings), POST /report/html (same body as /advanced), GET /telemetry, GET /stream/linux or /stream/android (SSE). Example:

```bash
curl -X POST http://localhost:8000/advanced -H 'Content-Type: application/json' -d '{"sources":{"kernel":"USB error"},"mode":"rules"}'
ENABLE_LIVE_CAPTURE=1 streamlit run dashboard.py
```

Live streaming is opt-in, limited to 15 seconds or 1,000 lines per request, and displays raw logs; it does not run continuous AI inference. Enable only on trusted local hosts with journalctl or authorized adb access. Docker does not automatically expose host hardware or device logs. RAPL energy and supported GPU sysfs counters are read-only and may be unavailable; power estimates assume at most one counter wrap and no reset. Regression comparison counts detected events, not normalized rates or compliance outcomes. API is unauthenticated and intended for localhost only; use an external request-size limit if deploying behind a proxy. HTML reports contain supplied log evidence; review before sharing.

## Perfetto and turbostat performance analysis

Use dedicated numeric parsers instead of regex error classification. Turbostat supports whitespace-delimited aggregate rows (CPU/Core/Package identifiers absent or '-') with repeated headers. Capture summary-only output on a supported Linux host, e.g. `turbostat --Summary --interval 1 --num_iterations 10` (permissions and options depend on installed version). Do not commit real captures.

Perfetto accepts normalized CSV exports with columns metric,value, not raw binary traces. Open a trace in Perfetto UI or local Trace Processor and run the fixed SQL examples in perfetto_sql/; export results as CSV. FrameTimeline and cpufreq tracks must exist. Other accepted metrics (cpu_busy_pct, jank_pct, idle_residency_pct) require separately computed exports. Frequency samples and frame durations are unweighted; no scheduler residency or jank classification is inferred automatically.

```bash
python trace_metrics.py turbostat sample_logs/traces/turbostat_candidate.txt --baseline sample_logs/traces/turbostat_baseline.txt
python trace_metrics.py perfetto sample_logs/traces/perfetto_candidate.csv --baseline sample_logs/traces/perfetto_baseline.csv
```

Dashboard: Perfetto and turbostat analysis section. API: POST /trace/metrics with kind, text and optional baseline. Reports include mean/min/max, sample counts, units, source line references and baseline deltas. Compare like-for-like workloads and sample intervals. All bundled traces are synthetic. Raw trace processing, automatic time alignment, AI interpretation of numeric summaries and actual hardware validation remain future work.

## Native Perfetto and per-CPU analysis

Optional local dependency: `pip install -r requirements-trace.txt`. The official Perfetto Python Trace Processor may download its native binary on first use. Analyze only trusted local traces; native processing is CLI-only and not exposed as a remote file-reading tool.

```bash
python native_trace.py perfetto captures/workload.perfetto-trace
python native_trace.py turbostat sample_logs/traces/turbostat_per_cpu.txt
python native_trace.py turbostat sample_logs/traces/turbostat_per_cpu.txt --ai
```

Fixed SQL covers scheduler runtime by CPU/UTID, runnable-state duration (a wakeup-to-run proxy, not exact wakeup latency), Android frame duration/jank labels, GPU slices, CPU frequency samples and idle-state transition counts. Missing tables/tracks are reported; idle transition counts are not time-weighted C-state residency. Per-CPU turbostat includes reported residency percentages. Query results are bounded and may omit events. Clock alignment helper accepts explicit per-source offsets in seconds; callers must convert Perfetto nanoseconds to seconds and establish clock anchors. It does not automatically synchronize captures. Optional LangGraph lexical RAG uses truncated metric evidence and returns unverified hypotheses. MCP accepts supplied text and event objects only, not raw paths or arbitrary SQL. Native binary execution and real trace schema compatibility require local validation; unit tests use a fake query adapter.

## Android graphics frame analysis

Collect on an authorized Android device (replace package and layer with actual values):

```bash
adb shell dumpsys gfxinfo com.example.app framestats > captures/gfxinfo.txt
adb shell dumpsys SurfaceFlinger --list
adb shell 'dumpsys SurfaceFlinger --latency "EXACT_LAYER_NAME"' > captures/surface_latency.txt
python graphics.py captures/gfxinfo.txt captures/surface_latency.txt
python graphics.py sample_logs/graphics/gfxinfo.txt sample_logs/graphics/surface_latency.txt
```

Supports app intended/actual VSYNC, CPU phase proxies, submit-to-GPU-completion interval, app deadline misses, layer presentation intervals and observed FPS. Missing/sentinel timestamps are not treated as valid. SurfaceFlinger latency availability and format vary by Android version. Full dumpsys output is not a latency export. Native Perfetto adds bounded frame-token and graphics slice queries for investigation; exact app-to-SF token joins, SF VSYNC attribution, GPU execution duration and physical scanout latency are not yet reconstructed. App and layer samples are independent. All examples are synthetic. API POST /graphics, Streamlit graphics section and MCP analyze_graphics accept supplied exports.

## Frame lifecycle investigation

Run `python frame_lifecycle.py sample_logs/graphics/lifecycle.json` or `python frame_lifecycle.py captures/workload.perfetto-trace --native`. The native path joins actual surface and display timeline rows by display frame token, and expected rows by surface token/layer. Missing or ambiguous matches are reported. Native SQL is bounded and schema-dependent; physical display IDs and explicitly attributed stages must be supplied in normalized JSON when available. The synthetic fixture demonstrates all eight stages; native extraction does not yet attribute VSYNC, RenderThread, GPU or fence slices to tokens automatically. No inferred stage timing is fabricated. Percentiles use nearest rank; jank labels are preserved from the trace. Dashboard supports interactive waterfall for explicit stage rows; POST /graphics/lifecycle accepts normalized JSON. Optional CLI --ai --turbostat FILE --rapl FILE passes capture-level summaries to LangGraph (RAPL JSON is a pair of telemetry snapshots); no synchronized per-frame power attribution. Actual trace validation remains necessary.

## Modular supervisor architecture

The new `system_validation` package provides a shared evidence model and conditional LangGraph routing. Existing root-level modules remain the compatibility implementation layer; this is an incremental refactor, not a wholesale relocation.

```mermaid
flowchart TD
 S[Supervisor] --> R[Conditional sequential routing]
 R --> C[Connectivity specialist]
 R --> P[Power specialist]
 R --> G[Graphics specialist]
 R --> F[Performance specialist]
 C --> E[Correlation and evidence collection]
 P --> E
 G --> E
 F --> E
 E --> A[Optional lexical RAG and RCA]
 A --> O[Report]
```

```bash
python -m system_validation sample_logs/supervisor.json
python -m system_validation sample_logs/supervisor.json --ai
```

POST /investigate accepts the same JSON bundle in rules mode; Streamlit supports optional local AI. Specialists are deterministic nodes, not independent LLMs. The supervisor routes sequentially, then aggregates evidence and optionally invokes one model call. Existing CLI/API/MCP interfaces are unchanged. Correlation uses existing timestamp links for logs; other evidence is capture-level. The model receives at most 12 truncated evidence records, with line references to those summaries, not original trace rows. Native trace extraction remains a separate CLI. Full migration of collectors and analyzers into packages, installed wheel packaging, live hardware and model validation remain future work.

## Docker, Kubernetes and AWS

Run the ten-case classification benchmark as a non-root batch job. [Run locally or deploy to Amazon EKS through ECR](deploy/README.md). The GitHub workflow builds and tests the container without cloud credentials. AWS execution is opt-in.

## Machine learning extension

Train unsupervised Isolation Forest and optional PyTorch reconstruction models on grouped, normalized performance telemetry; export anomaly scores and trend graphs. See [ML guide](ML_GUIDE.md) for reproduction, data contracts and limitations.
