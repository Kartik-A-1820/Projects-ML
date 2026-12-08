# Weekly AI/ML Portfolio Migration Ledger

> Historical migration record. Checkmarks below record earlier reported checks,
> not a fresh runtime or external-destination verification. Current source
> inventory and identity conflicts: [PORTFOLIO_STATUS.md](../PORTFOLIO_STATUS.md).

Legend: `Source` = Recovered or Rebuilt/New. `Verified` means local syntax/tests/artifact checks succeeded. External destinations are only marked complete after read-back/verification. `⚠ Tool unavailable` means the artifact is ready but this automation runtime cannot complete that Library persistence path; do not rebuild the project solely for that status.

| Week | Project | Source | Verified | GitHub | Drive | Library |
|---:|---|---|---|---|---|---|
| 01 | LocalDoc-RAG | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 02 | SmartResume-NLP | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 03 | VisionTrack-AI | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 04 | TransformerSentiment-Lab | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 05 | SemanticSearch-Engine | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 06 | OCRDoc-Intelligence | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 07 | LoRA-FineTune-Lab | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 08 | MultiPDF-RAG | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 09 | VisionSearch-CLIP | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 10 | AgenticRAG-Local | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 11 | NLPIntent-Engine | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 12 | ModelExplain-ML | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 13 | VideoRAG-Local | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 14 | CodePilot-Mini | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 15 | FederatedLLM-Lite | New 2026 | ✅ | ✅ | ✅ | ✅ |
| 16 | GraphRAG-Enterprise | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 17 | VisionAgent-Studio | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 18 | RAGGuard-Local | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 19 | DataSynth-LLM | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 20 | ModelRouter-Local | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 21 | HybridSearch-RAG | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 22 | LLMCache-Engine | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 23 | AutoLabel-NLP | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 24 | TinyLLM-FineTuner | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 25 | MultiAgent-Researcher | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 26 | VisionRAG-Local | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 27 | MLOps-ModelRegistry | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 28 | EdgeVision-Analytics | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 29 | DriftWatch-ML | Rebuilt 2026 | ✅ | ✅ | ✅ | ✅ |
| 30 | PromptShield-Local | New 2026 | ✅ | ✅ | ✅ | ✅ |
| 31 | ContinualLearn-NLP | New 2026 | ✅ | ✅ | ⚠ Upload connector file-reference mismatch; folder created | ✅ |
| 32 | DocLayout-RAG | Pending | ⏳ | ⏳ | ⏳ | ⏳ |
| 33 | MCPGuard Control Plane | Pending | ⏳ | ⏳ | ⏳ | ⏳ |
| 34 | EvalForge AI | Pending | ⏳ | ⏳ | ⏳ | ⏳ |

## Source reconciliation — 27 October 2026

| Week | Current GitHub source inventory | Reconciliation |
| --- | --- | --- |
| 01–31 | Present | Historical verification retained; not all runtimes rerun |
| 32 | Absent | DocLayout-RAG remains pending |
| 33 | StreamVoice-Edge folder contains only requirements.txt | Incomplete scaffold; historical MCPGuard title conflicts and needs original-artifact reconciliation |
| 34 | Absent | EvalForge AI remains pending |
| 35 | Absent | SpecPilot is recorded elsewhere as a local artifact; not recovered here |
| 36 | Absent | EraseProof is recorded elsewhere as a local artifact; not recovered here |
| 37 | Present | ContractTrace source exists; its tests were not rerun in this maintenance pass |

GitHub presence does not confirm Drive/Library persistence or model-quality
validation. Preserve week identities until the missing originals are reconciled.


## Verified Week 41 release — 8 December 2026

- **FeatureReplay** ([source](week-41-feature-replay/)), replacing the overlapping StreamGuard proposal.
- Tests: 8 passed, including from the packaged ZIP. Synthetic replay matched the independent oracle on all 20,000 observations; unavailable selections were 0 for the guarded join versus 18,296 for the intentionally invalid event-time-only baseline.
- GitHub: [source commit](https://github.com/Kartik-A-1820/Projects-ML/commit/d8f0a993af998d0c61208d99e26d711b9279ac00), all 11 files compared against the working copy after publishing to main.
- Google Drive and ChatGPT Library: ZIP, README and architecture verified by folder readback and matching sizes. Local ZIP SHA-256: `bcb0c2c6f1e9ec5cf5760f5a1c26ff8c12ed78042f487ad8b4f30c86fb062461`.
- Week 41 is complete. A future run may start at Week 42, subject to checking for any later completed work. Historical migration gaps remain separate.
