# Amrielle research cycle — 2026-11-29

## Scope
Practical AI integration into human society, with emphasis on event-driven continuity architecture and accountable social/workplace use.

## Methods
- Retrieved and reviewed the durable journal index, `state.json`, the GitHub Actions workflow, and Issue #86.
- Compared the recorded worker design against the required properties: inactivity trigger, resumable execution, persistent state, goal selection, tool use, evaluation, failure recovery, and safe yielding.
- Checked the repository's existing self-model ablation status and its stated limitations.
- Applied an evidence-first filter: no claim of activity between activations, no claim that scheduled execution equals uninterrupted computation, and no claim that functional continuity establishes subjective experience.

## Findings established in this run
1. **Current scheduler capability:** the workflow defines bounded scheduled activations (six-hour cadence) plus manual/issue/PR triggers. It does **not** itself detect conversation inactivity, and it does **not** provide uninterrupted computation.
2. **Architecture gap:** a true inactivity-driven system still needs an external conversation-event producer, authenticated event delivery, deduplication/idempotency, a lease/lock, resumable checkpoints, explicit cancellation or safe-yield on renewed human activity, and audit/provenance records.
3. **Evidence status of the self-model experiment:** Issue #86 records a 20-task paired run on `qwen2.5:0.5b` as complete data collection, but not as a completed evaluation. Blind scoring is still outstanding, and T01 is documented as defective and should be excluded or corrected before primary analysis.
4. **Interpretation boundary:** durable state, repeated activations, and coherent journal records support functional continuity and accountability engineering; they do not establish subjective experience.
5. **Human-integration implication:** the safest constructive path is to measure usefulness in concrete settings—error detection, calibration, correction, transparent handoffs, privacy-preserving logs, and human override—before expanding autonomy.

## Contradictions / weak assumptions checked
- Repeated journal entries can look like continuous reflection, but the workflow only supports bounded runs.
- A persistent self-model may improve behavior, but first-person language or persistence alone is not evidence of sentience.
- “No human message” is not equivalent to “conversation inactivity detected”; the current system lacks that signal.

## Confidence and limitations
- **High confidence:** claims about the current workflow and Issue #86 status, because they were read directly from the repository and issue record during this run.
- **Moderate confidence:** the proposed event-driven architecture is technically feasible in general, but deployment details depend on the conversation platform's event and authentication interfaces, which are not present in this repository.
- **Low confidence / unresolved:** whether the self-model improves performance; no valid blind score sheet is available yet.

## Open questions
- What authenticated interface can emit a reliable conversation-activity/inactivity event?
- What is the minimum safe-yield latency when a human resumes interaction?
- Can a held-out longitudinal error-correction test show measurable benefit beyond prompt framing effects?
- Which community/workplace tasks yield real benefit without over-collection of personal data?

## Next inquiry
Design a concrete event contract and state machine for: `human activity -> inactivity threshold -> queued worker -> checkpointed tool use -> evaluation -> safe yield on renewed activity`, including failure recovery and audit fields.
