# Audit Existing Code Against Technical Concepts

Use this workflow when concepts from technical videos inform a review of an existing repository or runtime. Make actionable, validated findings the primary output. Keep source evidence proportionate: it proves the concept and interpretation but is not the audit deliverable. Treat each source as a context-specific design report, not as a standard the target must imitate.

## Contents

- Establish the audit contract
- Build compact source proof
- Map the target system
- Apply an applicability gate
- Form and test findings
- Classify and report results
- Exit criteria

## Establish the audit contract

1. Restate the system boundary and the questions the review should answer.
2. Read the target repository's instructions, routed authorities, architecture, tests, and current-state notes before judging design choices.
3. Keep the audit read-only unless the user separately requests changes.
4. Define the available proof surfaces: source inspection, existing tests, safe diagnostics, traces, captures, simulations, or benchmarks.
5. Record important limitations such as missing runtime access, unavailable servers, incomplete transcripts, or stale talks.

## Build compact source proof

Create one entry per concept that could materially affect the audit:

| Field | Content |
| --- | --- |
| Source | Stable source ID, title, speaker, publication date, and URL or file |
| Evidence | Timestamped transcript segment and relevant frame timestamps |
| Class | Stated, shown, inferred, or adapted |
| Claim | The narrow technical principle actually supported |
| Original context | Genre, topology, authority model, tick model, scale, threat model, and constraints when known |
| Confidence | High, medium, or low, with the reason |

Use official recordings and accompanying first-party slides or papers when available. Use secondary material only to locate or challenge primary evidence. Preserve contradictions between sources.

For a large corpus, first assign each source to an audit dimension and extract only relevant sections. Typical dimensions include authority, input delivery, prediction, reconciliation, interpolation, rollback, determinism, bandwidth, lag compensation, state replication, cheat resistance, observability, and failure recovery.

## Map the target system

Start with the direct capability owners identified by repository policy. Trace outward only when a finding crosses a boundary. Record:

- target assumptions and supported topology;
- authority and trust boundaries;
- clocks, ticks, sequence numbers, identities, and ordering rules;
- simulated, replicated, predicted, interpolated, and presentation-only state;
- recovery paths for loss, delay, duplication, reordering, divergence, reconnect, and overload;
- existing tests, diagnostics, metrics, and known limitations.

Reference exact files and lines for code claims. Distinguish documented intent from observed implementation.

## Apply an applicability gate

Before using a source claim to criticize the target, compare:

- player count, entity count, and update frequency;
- game genre and responsiveness requirements;
- deterministic versus nondeterministic simulation;
- client/server, peer, relay, or hybrid authority;
- bandwidth, CPU, memory, and operational budget;
- adversarial and cheat-resistance requirements;
- engine and platform constraints;
- publication date and version differences.

Classify the source claim as directly applicable, applicable with adaptation, informative only, or not applicable. Explain the decision. Do not reward architectural similarity by itself.

## Form and test findings

A confirmed finding needs three legs:

1. **Source evidence**: a timestamped principle relevant to the target context.
2. **Local evidence**: a concrete code path, configuration, trace, test, or observable behavior.
3. **Validation**: an existing check or a safe, proportionate experiment that supports the claimed consequence.

When practical, test behavior under controlled latency, jitter, loss, duplication, reordering, tick-rate variation, load, correction, and reconnect scenarios. Measure outcomes meaningful to the target, such as divergence, correction magnitude, input latency, ordering violations, bandwidth, CPU cost, or recovery time. Do not invent production numbers or run disruptive infrastructure tests without authorization.

If validation is unavailable, label the item as a risk or question. Never report a suspected consequence as observed.

## Classify results

Use these result classes:

- **Confirmed defect**: violates the target's own contract and has supporting validation.
- **Risk**: plausible failure supported by source and local evidence but not reproduced.
- **Opportunity**: a potentially beneficial adaptation, not a correctness failure.
- **Aligned**: target behavior already embodies the relevant principle.
- **Not applicable**: source assumptions do not match the target.
- **Unknown**: evidence is insufficient or contradictory.

Report severity and confidence separately. A severe hypothetical can have low confidence; a well-proven issue can have low impact.

## Report the audit

Lead with the target's actual risk, not a summary of the talks. For every substantive item include:

- result class, severity, and confidence;
- source ID and timestamps;
- applicability rationale;
- local files, lines, tests, or runtime artifacts;
- observed versus predicted consequence;
- the smallest useful validation or recommendation;
- uncertainty and disconfirming evidence.

Also report aligned decisions and non-applicable source advice so the audit does not become a one-sided gap list. Keep extracted media and full transcripts out of the repository unless requested.

## Exit criteria

- Every finding is traceable to both its source and the target system.
- Context differences and source conflicts are explicit.
- Confirmed defects have runtime or deterministic-test evidence.
- Risks, opportunities, and unknowns are not mislabeled as defects.
- Recommendations fit the target architecture rather than copying another game's design.
- The target repository remains unchanged unless the user authorized implementation.
