# DeadlineBench — Week 43, corrected candidate

CPU-only deterministic token-tick simulator for single-engine LLM inference scheduling. Python 3.11+, standard library only (Linux for RSS measurement). No model, GPU, paid API or service required.

```bash
python -m unittest -v
python simulator.py --n 10000 > benchmark.json
python simulator.py --sample sample.json
```

Compare FCFS, EDF and slack-aware scheduling under burst arrivals, mixed lengths, bounded waiting queue, public maximum output limits, finite KV reservation, chunked prefill, decode ticks, cancellation, aging and prediction error. Goodput is SLO passes divided by **all offered requests**, including rejected and cancelled. TTFT, ITL and completion latency include completed requests only; report ITL sample and eligible-request counts. Simulated ticks are not measured GPU latency.

**Correction:** the original partial archive used unknown actual output length for admission/reservation and slack priority, leaking future data. The corrected candidate separates public offer/estimate/cap from latent length. The latter is consulted by the environment only on a decode step to emit completion. The public cap is a configured maximum, not the latent actual length. Paired-trace prefix tests verify identical decisions before an observed differing completion. This is a conservative full-reservation simulator, not rolling production KV allocation. Aging prevents continuous new admissions ahead of an aged request that does not fit; it prioritizes old unserved active requests, not a guaranteed tenant SLO.

Original results are retained in benchmark_original_partial.json as invalid for online-policy comparison; do not pool them with corrected results. New metrics and prediction-error sweep in benchmark.json. See architecture.md for model assumptions, tests, scaling and production limitations. Experience as of December 2026: 45 months since March 2023.

Resume: Built and corrected a reproducible CPU inference-scheduling simulator with explicit public/latent information separation, token/KV invariants, counterfactual leakage tests and offered-load, per-tenant and ITL reporting across 10,000-request scenarios.

## Measured synthetic results (10,000 offered per policy per scenario)

| Prediction MAE (tokens) | FCFS SLO passes | EDF SLO passes | Slack SLO passes |
|---:|---:|---:|---:|
| 0.000 | 936 | 807 | 689 |
| 3.029 | 936 | 807 | 668 |
| 5.564 | 936 | 807 | 669 |

At MAE 3.029, completed/rejected were 3,732/6,268 (FCFS), 3,652/6,348 (EDF), 3,541/6,459 (slack). ITL p50/p95/p99 were 1/1/1, 1/1/2 and 1/1/3 simulated ticks over 48,413, 47,412 and 46,144 token gaps. FCFS led on this trace; no universal ranking. Individual simulated policies ran in under one second here with cumulative process high-water RSS 27,516 KiB, not target-host or GPU results. See JSON for precise wall time, latency and per-tenant counts.

Run `python fairness_probe.py` to reproduce the same-arrival ID reversal / aging ablation. At middle error, the highest-minus-lowest tenant SLO share gap was 8.64, 8.16 and 6.32 percentage points (FCFS/EDF/slack). Reversing IDs within each arrival batch changed outcomes and gaps, so stable ID tie-break plus aging does not establish tenant fairness. Disabling aging changed SLO passes to 985, 278, 179; lower gap can merely mean uniformly worse performance. Keep absolute outcomes and gaps together; no claim that aging universally improves fairness or throughput.
