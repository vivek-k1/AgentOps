# AgentOps — Benchmarks

**Status:** Methodology defined. Numbers below are only those actually measured.

## Conditions (required in every report)

- Hardware:
- Compose / Python versions:
- N and concurrency:
- Workflow version and graph hash:
- Model: `test / deterministic` unless a live appendix is attached
- Dataset size:

## TestProvider sequential flagship runs

Not yet measured in CI. Run:

```bash
AGENTOPS_SYNC_WORKER=1 PYTHONPATH=src python scripts/benchmark_support.py
```

Record p50/p95 wall time, queue wait (0 in sync mode), and terminal status mix (expect `awaiting_approval` for the refund happy path).

## Live LLM appendix

Not run. Do not copy vendor latency claims. When run, include provider, model id, date, and token totals from `model_usage_records`.

## Limitations

Single machine, synthetic SANDBOX data, hashed embeddings (not a production embedding model), TestProvider does not represent production token latency.
