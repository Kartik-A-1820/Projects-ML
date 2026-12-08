# Week 41 | FeatureReplay

**Can you reproduce what your model could have known when it made a decision?** FeatureReplay shows why joining an invoice feature on event time can quietly leak corrections that arrived after the decision. It produces a point-in-time feature file with both timestamps, revision, traceable source IDs, and a reproducibility manifest.

## Run locally

Python 3.10+ with its standard SQLite module. No packages, model downloads, paid APIs, cloud service, or GPU needed.

```sh
python -m unittest -v
python feature_replay.py build sample out
python feature_replay.py benchmark
# Optional: generate a fresh synthetic input fixture
python feature_replay.py generate demo --vendors 3 --days 10 --seed 41
```

Read `out/features.csv` and `out/manifest.json`. Predicted outcomes are not included among input features. Inputs are entirely synthetic. See [architecture.md](architecture.md) for clock semantics, scaling, operations, and limitations.

## Measured benchmark

Seed 41; 500 synthetic vendors; 40 decisions each. 20,000 observations, 36,026 feature versions; eight unit tests passed on Python 3.12.16. An independent list-search oracle agreed on all 20,000 selections.

| Check | Availability-aware | Deliberately invalid event-time-only |
|---|---:|---:|
| Versions not yet observable at the decision | 0 | 18,296 |
| Chronological holdout accuracy | 69.47% | 96.92% |
| Holdout log loss | 0.5721 | 0.1204 |
| SQLite selection time, one run | 0.134 s | 0.106 s |

The retrospective generator intentionally makes later corrections predictive of the outcome. The unsafe accuracy is a demonstration of leakage, not model performance. The safe classifier barely differs from the majority class by accuracy (69.48%), although it improves log loss compared with the class prior (0.6152). Feature correctness, not improving predictive accuracy, is the success criterion. Timing excludes data load and oracle verification and is a single cloud CPU observation, not a hardware guarantee. See `benchmark.json` for the actual measurement.

## Portfolio differentiation

This project validates feature availability and label maturity before training. It is distinct from DriftWatch-ML (post-deployment monitoring), the model registry (artifact lifecycle), the Saturday air-quality lab (chronological forecasting and interval calibration), and AgentLedger (durable agent execution). The active series folders, source inventory, migration ledger, and nearby project titles were checked; missing historical source and identity disagreements prevent a universal no-overlap claim.

**Resume bullet:** Built a bitemporal SQLite training-data replay CLI with provenance, revision and deletion semantics; verified 20,000 as-of joins against an independent oracle and prevented 18,296 future-version selections in a synthetic stress test.
