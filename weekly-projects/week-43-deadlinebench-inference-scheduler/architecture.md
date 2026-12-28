# Architecture and ADRs — corrected candidate

## Model boundary

```text
Fixed latent workload -> public Offer (prompt, estimate, maximum, deadline, tenant)
                      -> waiting queue -> capacity reservation -> policy ordering
                      -> bounded token ticks (prefill chunks, decode one per job)
                      -> environment observes private actual length at decode completion
                      -> capacity release / terminal status / metrics
```

Public Offer contains no actual length or future cancellation. Request wraps the environment-only length/cancellation event. Policies receive only Offer and observed prefilled/decoded counts, time and last-service time. Full public maximum output plus prompt is reserved at admission, released at cancellation/completion. This does not approximate rolling paged KV capacity or simultaneous GPU kernel performance. No arbitrary scheduler shortcut may consult actual length to decide admission, reservation or priority. The synthetic prediction generator intentionally derives estimates with bounded signed multiplicative noise from known latent traces; that is an experiment design, not an online predictor model. Factor 0 is a perfect-prediction reference, not an assumption for production.

## ADRs

1. Standard library, immutable Offer/Request, deterministic integer ticks and ID tie-break; no model artifact or API.
2. Capacity reservation uses public configured max_output, not actual output. A request larger than capacity is rejected using only public metadata. All latent lengths must obey the declared generation cap, invalid trace rejected before simulation. Full reservation wastes space; future model could represent incremental block allocation and safe preemption.
3. FCFS arrival order; EDF absolute deadline; slack = deadline - time - (remaining prefill + max(1, estimated output minus observed decode)). Use observed service age as first tier after configurable aging limit. On aged waiting head unable to fit, block further admissions that tick to drain active work. On active selection, prioritize oldest service gap. This prevents the specific head-of-line bypass pattern when active work drains; no hard fairness/latency guarantee under overload, finite capacity, cancellation and queue rejects. Stable ID tie-break can bias same-tick workload assignments; tenant ID is not policy input. Report tenant group outcomes, do not claim equal treatment from relabel invariance.
4. Count all offers in SLO denominator. Terminal statuses exactly once; no work before arrival; budget and reservation assertions every tick. TTFT first token minus arrival; completion time end of last decode tick; ITL observed intervals between successive emitted tokens from completed work only, p50/95/99 using rank floor. Denominators provided. Simulation ticks not wall time; process cumulative peak Linux RSS measured separately.
5. Evaluation uses identical latent trace and predictions across policies per factor. Factors 0/0.5/1.0 share seeded latent trace and deterministic error noise. Compare measured estimate MAE and policy metrics, not assert universal ranking. Cancellation and active-release exercise in fixtures; generated overload trace has none. Original benchmark preserved for provenance but online-policy figures invalid because future actual lengths were exposed.
6. Paired counterfactual regression changes only latent length with same Offer and compares audited event prefix before the earlier observed differing completion, including admission and service. For admission at public cap, both short and long outcomes must initially agree. Independent manual timeline verifies small prefill/decode case. Additional tests cover cancellation, terminal and per-tenant accounting, capacity, aging, determinism, estimate changes, insertion-order and tenant relabel, invalid duplicate/bound.

## Production scaling (design only)

Collect de-identified arrival, prompt lengths, generation limits, prediction metadata and per-token timestamps; separately observe actual output after completion. Fit hardware-specific cost and memory curves with independent held-out traces. Model batched prefill/decode, paged KVs, preemption/recompute, real cancellations and failures; validate no hidden information and monotonic capacity accounting. Separate policy interface from environment. Keep per-engine bounded queue, tenant quotas/weights, dynamic admission thresholds; track service starvation, offered/admitted/completed/rejected/SLO by tenant, per-request and token-weighted latency. Evaluate sensitivity to prediction error and offered mix; a fair label permutation doesn't establish fairness against different demand loads. Use shadow replay before deployment, canary rollback on safety/SLO regressions. Scale workers per independent engine/model/trace shard, store run config/seed/simulator and trace hashes and versioned benchmark JSON. Do not store prompt contents. Live serving integration and actual hardware fidelity remain unverified.

## Release gate

Extract final ZIP in a fresh directory and run all tests, then compare every GitHub source file and Drive/Library ZIP/README/architecture hashes to manifest before advancing. A created folder, listing or old restored build is not a new release. No source overwrites of original historical ZIP; revised build separately labeled.
