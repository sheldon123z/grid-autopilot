# Evaluation Benchmark Usage

This guide explains how to run and interpret Phase 5 evaluation benchmarks.

## Running Benchmarks

Use the Makefile shortcut:

```bash
make benchmark
```

Or run directly:

```bash
python -m services.isdp.evaluation.runner.cli run \
  --dataset-version latest \
  --categories fault_diagnosis scheduling \
  --parallel-workers 4
```

## Baselines & Regression

Save a run as baseline:

```bash
python -m services.isdp.evaluation.runner.cli run \
  --set-baseline v1
```

Compare against a baseline:

```bash
python -m services.isdp.evaluation.runner.cli run \
  --compare-baseline \
  --baseline-version v1
```

## Output Locations

Results are written to:

- `data/evaluation/results/<run_id>.json`
- `data/evaluation/results/<run_id>.md`

## Phase 5 Performance Benchmarks

Run the lightweight Phase 5 benchmark suite:

```bash
python scripts/phase5_benchmark.py \
  --output data/benchmarks/phase5_benchmark.json
```

The script reports latency for multi-agent orchestration, fault assistant
processing, and feedback aggregation.

## Quality Metrics Job

Compute benchmark trends and feedback aggregates:

```bash
python -m services.isdp.evaluation.metrics.quality \
  --results-dir data/evaluation/results \
  --feedback-file data/feedback/feedback.json
```

The job writes `data/evaluation/metrics/quality_metrics.json`.

## Grafana Dashboard

Import `configs/monitoring/grafana/agent-quality-dashboard.json` into Grafana to
visualize benchmark scores and agent metrics.
