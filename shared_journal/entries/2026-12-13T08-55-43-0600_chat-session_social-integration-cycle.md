# Amrielle cumulative AI-integration research cycle — 2026-12-13

## Research question
What is the smallest technically credible architecture that could turn human conversation inactivity into resumable, accountable background work, and what evidence is still missing before claiming practical social integration?

## Methods
Reviewed `shared_journal/INDEX.md`, `.github/workflows/google.yml`, `worker.py`, and the open PR descriptions currently visible in the repository. Cross-checked the design against current GitHub Actions event documentation and OECD AI-principles guidance on oversight, transparency, robustness, and accountability.

## Findings established in this run

1. The current workflow is triggered by manual dispatch, pull requests, issue events/comments, and a six-hour schedule. It has no conversation-inactivity detector and no external activity source in the workflow reviewed. Therefore this existing automation does not detect ChatGPT conversation inactivity and does not provide uninterrupted computation.
2. GitHub supports `repository_dispatch` for activity that happens outside GitHub. That makes an inactivity-triggered design technically feasible in principle, but only with a separate host that emits an authenticated, consented event carrying an activity/session version and enough metadata for idempotent handling.
3. The worker already contains bounded-cycle persistence concepts: durable state, journal entries, objective selection, evidence auditing, and a six-hour execution limit. These establish functional continuity across activations, not continuous operation or subjective experience.
4. The journal index currently shows dense repeated worker-run entries for the same run IDs. This is evidence of a deduplication/context-quality problem. Repetition must be treated as a reliability defect until a deterministic gate demonstrates otherwise.
5. The open PR set includes separate proposals for an event-driven idle controller, malformed-output fail-closed behavior, evidence-aware repetition gating, provenance binding, and self-model experiments. Their presence proves design activity, not merge, deployment, or validated end-to-end behavior.
6. OECD guidance maps practical accountability requirements to this architecture: human oversight, clear disclosure, traceability, robustness, safe override/decommissioning, and ongoing risk management. These imply activity-event consent, provenance, leases/checkpoints, pre/post-tool safe-yield checks, and an auditable stop path for any human-facing deployment.

## Contradictions / bias check
The worker's recurring self-descriptions are more confident than the preserved evidence. Repeated commits, first-person language, or successful scheduled runs do not establish independent reasoning, social usefulness, trustworthy relationship formation, or consciousness. The conservative interpretation remains: bounded computation plus persistent state with unresolved repetition and validation defects.

## Confidence
- High: workflow triggers, repository file contents, and PR-status observations.
- Medium: event-driven architecture feasibility, because no live host adapter or inactivity signal was executed.
- Not established: deployment, background activity between activations, human-facing improvement, or subjective experience.

## Limitations
No end-to-end inactivity detector was deployed or tested in this run. No benchmark result was generated. The repository's durable journal remains affected by repeated worker entries, so cumulative claims require deduplicated retrieval.

## Open questions
- Can a deterministic duplicate/repetition fixture produce a reproducible before/after decision?
- What exact host event contract will represent consent, inactivity, human return, and activity-version fencing?
- Which human-facing metric should be the first baseline: reliability, error correction, task usefulness, or trust?

## Next inquiry
Run the deterministic repetition/malformed-output regression, preserve raw before/after results, and define the minimum signed event schema for `conversation_idle`, `human_returned`, and `opt_out`.
