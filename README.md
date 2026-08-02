# Apply Technical Concepts

Audit existing code or implement new behavior from concepts demonstrated in technical talks, tutorials, and videos.

[![Validate](https://github.com/velimir-jankovic/apply-technical-concepts/actions/workflows/validate.yml/badge.svg)](https://github.com/velimir-jankovic/apply-technical-concepts/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

`apply-technical-concepts` is a Codex skill for moving from a demonstrated engineering concept to a real codebase. Its primary output is either an actionable repository audit or a working implementation. Timestamped transcript and frame evidence is retained only to prove that the concept was interpreted faithfully.

## Outcomes

### Audit existing code

Use one or more technical sources as context-specific reference lenses. The skill maps applicable concepts to exact code paths, tests, traces, and runtime behavior. It separates confirmed defects from risks, opportunities, aligned decisions, non-applicable advice, and unknowns.

A confirmed finding requires:

1. source proof for the concept;
2. exact evidence from the target system;
3. a safe validation result.

### Implement or adapt a concept

Translate an applicable concept into repository-native acceptance criteria, implement the smallest production-quality vertical slice, and validate it in the project's real runtime. Source architecture is adapted to the target's topology and constraints rather than copied blindly.

## How it works

```text
technical source
      ↓
applicable concept + assumptions
      ↓
target repository and acceptance criteria
      ↓
audit findings or working implementation
      ↓
tests, runtime proof, and explicit limitations
```

The supporting extractor reads accessible captions, detects scene changes, and obtains exact frames or short bursts when diagrams, code, graphs, animation, or behavior matter. Frames are interpreted with the agent's native vision; OCR is deliberately not used.

Important decisions are classified as **stated**, **shown**, **inferred**, or **adapted**. Evidence collection stays proportionate and must never replace delivering the requested review or implementation.

## Install

Ask Codex to install the skill from:

```text
https://github.com/velimir-jankovic/apply-technical-concepts/tree/main/skills/apply-technical-concepts
```

Or clone the repository and copy `skills/apply-technical-concepts` into your Codex skills directory:

```console
git clone https://github.com/velimir-jankovic/apply-technical-concepts.git
cp -R apply-technical-concepts/skills/apply-technical-concepts ~/.codex/skills/
```

Video extraction requires Python 3.10+, FFmpeg, and FFprobe. URL inputs additionally require the `yt-dlp` executable or Python module. `faster-whisper` is an optional fallback when captions are unavailable.

## Use

Audit:

```text
Use $apply-technical-concepts to review this repository against these networking talks. Treat each talk as a context-specific reference, keep the audit read-only, and require source proof, exact local evidence, and validation for confirmed findings.
```

Implementation:

```text
Use $apply-technical-concepts to study this networking talk and implement the applicable prediction and reconciliation concept in the current project. Follow repository architecture, adapt the design explicitly, and verify it under realistic bad-network conditions.
```

## Proofs of concept

The skill was forward-tested in fresh tasks that received only the skill, a source video, and a neutral outcome—not an intended solution.

### Nonlinear Transform Lab

[![Interactive nonlinear transform lab](examples/assets/nonlinear-transform-lab.png)](examples/nonlinear-transform-lab.md)

A GDC math concept became a dependency-free interactive implementation covering normalization, range mapping, smooth start/stop, a derived smoothstep, fractional-power approximation, and a composed pulse. Five deterministic tests and desktop/mobile browser verification passed. One contradictory formula was excluded rather than silently repaired.

[Read the proof of concept →](examples/nonlinear-transform-lab.md)

### Rocket Science Lab

[![Fixed-step contact comparison](examples/assets/rocket-contact-lab.png)](examples/rocket-science-lab.md)

A complex Rocket League physics concept became a deliberately small contact and reconciliation implementation. It demonstrates step-boundary sensitivity and why correction must rewind every interacting actor, with five deterministic tests and reviewed browser captures—without claiming production parity.

[Read the proof of concept →](examples/rocket-science-lab.md)

These are standalone proofs of concept because the forward-test prompts requested fresh prototypes. The same skill's implementation mode targets real repositories and explicitly forbids substituting a toy artifact unless the user asks for one.

## Repository layout

```text
skills/apply-technical-concepts/  Installable Codex skill
examples/                          Forward-tested proofs of concept
.github/workflows/                 Extractor self-test
```

Extracted source videos, transcripts, and source frames are intentionally not published. The examples contain concise paraphrases, timestamp links, generated artifact screenshots, and validation results.

## License

[MIT](LICENSE)
