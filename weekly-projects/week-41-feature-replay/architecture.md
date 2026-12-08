# FeatureReplay architecture

A vendor's feature may describe Monday but only reach the scoring system on Wednesday. A backdated adjustment visible in today's database is not automatically eligible for a Tuesday decision. An observation has a decision cutoff; an append-only feature record has separate effective and available clocks. An outcome has its own label-availability clock.

```text
events.csv -> validated append-only SQLite index -> as-of selection -> features.csv + manifest
                                                       ^
                                             observation cutoffs
observed features + mature labels -> chronological split -> classifier and invalid comparator
```

## Correctness contract

- Input timestamps share a UTC integer tick domain. The demo uses synthetic ticks, not calendar days in the CSV. In production set availability to when the serving path could read the record, not a partner's event timestamp or a subsequent batch's wall time.
- Join one vendor at a time. Filter effective time to inclusive [cutoff - TTL, cutoff] and require availability <= cutoff. Select newest effective time, then newest availability, then largest revision. A structural-key collision or a changed payload for an existing event_id aborts the whole insert transaction. Identical resends are idempotent.
- A selected deletion emits a missing value with deletion provenance. It does not fall back to an older event. A true miss has no source. Hard privacy erasure is a different contract and must not be implemented as a tombstone.
- Build uses a database read transaction, stable observation order, source IDs and input/output SHA-256s. A mature-label cutoff prevents labels discovered after the training freeze from entering training. Holdout labels are for retrospective scoring only.
- The event-time-only comparator deliberately omits the availability predicate. It is never an operational feature mode and is not available via the build CLI.

## From a laptop to production

SQLite is intentionally single-node. For hundreds of millions of versions, store immutable feature changes in date partitions and cluster by vendor and effective time. Pin an input snapshot ID plus a label snapshot and policy/config hash for each materialized dataset. Process bounded observation partitions; include a TTL-sized halo and fetch prior revisions up to the observation bound. Compare any SQL warehouse implementation to the independent oracle on sampled vendors before migration. Track candidate fanout and skew per vendor before moving to distributed range joins.

A streaming source should emit knowledge timestamps when data first becomes usable. Record source watermark, duplicate/conflict counts and lateness; do not replace availability with the watermark. Reconcile snapshot builds against periodic live feature logs and page on any selected record later than cutoff, a conflicting event ID, or missing output partition. Measure match, deletion and missing separately by vendor. Write output under a run ID, validate immutability and atomically promote a manifest pointer; the demo assumes a single writer and a fresh output directory. Roll back by repointing to a known good manifest. Dual run a policy change and compare seasonal or vendor-held-out cohorts before trading correctness for performance.

A service such as Feast documents the as-of and TTL model; Azure ML documents how source delay can leak data. FeatureReplay instead records per-version availability where it is known, and does not require any service, GPU or paid API.

- [Feast point-in-time joins](https://docs.feast.dev/getting-started/concepts/point-in-time-joins)
- [Azure ML point-in-time joins and source delay](https://learn.microsoft.com/en-us/azure/machine-learning/offline-retrieval-point-in-time-join-concepts?view=azureml-api-2)
