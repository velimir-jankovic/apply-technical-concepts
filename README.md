# Apply Technical Concepts

[![Validate](https://github.com/velimir-jankovic/apply-technical-concepts/actions/workflows/validate.yml/badge.svg)](https://github.com/velimir-jankovic/apply-technical-concepts/actions/workflows/validate.yml)
[![skills.sh](https://skills.sh/b/velimir-jankovic/apply-technical-concepts)](https://skills.sh/velimir-jankovic/apply-technical-concepts)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Conference talks are easy to nod along to and surprisingly hard to use. This
skill asks Codex to do the second part.

Give it a technical video and a repository. It reads the transcript, pulls the
few frames that matter, and then either audits the existing code or implements a
bounded slice of the idea. The end result has to survive tests in the target
project. A pile of timestamps is not a result.

## Install

```console
npx skills add velimir-jankovic/apply-technical-concepts -g -a codex
```

Or ask Codex to install the skill from this repository:

```text
https://github.com/velimir-jankovic/apply-technical-concepts/tree/main/skills/apply-technical-concepts
```

Video extraction needs Python 3.10+, FFmpeg, and FFprobe. URL inputs also need
`yt-dlp`, either as an executable or Python module. Captions are preferred;
`faster-whisper` is an optional fallback when a video has none.

## Try it

For an implementation:

```text
Use $apply-technical-concepts to study this talk and implement the applicable
prediction and reconciliation idea in this repository. Adapt it to the existing
architecture and prove it under bad-network conditions.
```

For a read-only audit:

```text
Use $apply-technical-concepts to review this repository against this talk. Keep
the audit read-only. Separate confirmed defects from risks, good existing
decisions, non-applicable advice, and things we cannot prove yet.
```

The distinction matters: asking for a review does not quietly authorize a fix.

## Did the frames actually help?

That was the first thing I wanted to know. A transcript can already carry most
of a technical talk, so frame extraction has to earn its keep.

The [World Rewind Lab](https://world-rewind-lab.velimirj1.chatgpt.site) is the
clean test. Jared Cone's Rocket League talk explains client correction in the
transcript. Around 39:45, the nearby slides show the missing dependency as a
sequence: restore every interacting actor, then run the physics scene forward.
That became a deliberately broken replay which rewinds the car but leaves the
ball in the present. The collision diverges. Rewinding both bodies matches the
server timeline exactly.

[![World Rewind Lab](examples/assets/world-rewind-lab-social.png)](https://world-rewind-lab.velimirj1.chatgpt.site)

[Open the lab](https://world-rewind-lab.velimirj1.chatgpt.site) ·
[Read its source](https://github.com/velimir-jankovic/world-rewind-lab) ·
[Read the case study](examples/world-rewind-lab.md)

The public lab is a clean-room teaching model built from the public talk. It is
not Rocket League physics and does not use code from another project.

## What the skill keeps straight

- **Stated:** the speaker says it.
- **Shown:** the diagram, code, graph, or behavior is visible.
- **Inferred:** the source leaves a gap and the implementation has to bridge it.
- **Adapted:** the target project needs a deliberate change to the original
  design.

That vocabulary prevents a useful adaptation from being passed off as a fact
from the source.

For audits, a confirmed finding needs all three: source evidence, an exact local
code path or runtime observation, and a safe validation result. Architectural
resemblance alone is not enough.

## Another forward test

The [Nonlinear Transform Lab](examples/nonlinear-transform-lab.md) started with
a math-heavy GDC talk and a neutral request for the smallest runnable artifact.
It produced six inspectable transforms and five deterministic tests. One formula
on a slide contradicted its graph, so the skill recorded the contradiction and
left that technique out instead of guessing a repair.

## Repository layout

```text
skills/apply-technical-concepts/  installable skill and extractor
examples/                         public forward-test notes
.github/workflows/                extractor and spec validation
```

Downloaded videos, full transcripts, and source frames stay out of the
repository. The examples publish short paraphrases, timestamp links, generated
artifacts, and test results.

[MIT](LICENSE)
