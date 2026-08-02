# Forward test: Nonlinear Transform Lab

This independent task tested whether the skill could turn a math-heavy conference talk into a faithful, useful artifact without being given an expected implementation.

## Input

- **Source:** [Math for Game Programmers: Fast and Funky 1D Nonlinear Transformations](https://www.youtube.com/watch?v=mr5xkf6zSzk)
- **Task:** Build the smallest runnable interactive prototype demonstrating the talk's most reusable techniques, based on the video itself.
- **Context supplied:** The skill, the video URL, and the neutral task above.

## Evidence-to-implementation chain

| Class | Video evidence | Resulting decision |
| --- | --- | --- |
| Stated | [07:59–08:50](https://www.youtube.com/watch?v=mr5xkf6zSzk&t=479s): shape normalized `[0,1]` functions while preserving their endpoints. | Make normalized input and shaped output the lab's central pipeline. |
| Shown | [12:44](https://www.youtube.com/watch?v=mr5xkf6zSzk&t=764s): visible range-map code normalizes, applies an easing function, then expands into the output range. | Display the entire range-map pipeline and its live numeric output. |
| Stated + shown | [20:56–23:24](https://www.youtube.com/watch?v=mr5xkf6zSzk&t=1256s): blend adjacent powers and derive smoothstep by mixing smooth start and stop using `t`. | Implement both techniques with exact-reference overlays and tests. |
| Adapted | [23:32–24:45](https://www.youtube.com/watch?v=mr5xkf6zSzk&t=1412s): compose an arch from `t(1-t)`. | Scale it to `4t(1-t)` so the visualization has a normalized peak of `1`; label the change explicitly. |

## Generated artifact

![Interactive nonlinear transform lab](assets/nonlinear-transform-lab.png)

The browser lab synchronizes a curve, formula, raw/shaped tracks, playback, and a concrete strength-to-damage range mapping. Users can switch among six transforms and inspect the same normalized scalar across every representation.

## Proof

- Five deterministic tests passed.
- Tests covered normalization/range mapping, endpoint preservation, monotonicity, the derived cubic smoothstep identity, sampled fractional-power error, and adapted pulse behavior.
- Desktop and mobile browser layouts passed visual review without horizontal clipping.
- Interactive mode changes, parameter changes, and play/stop behavior were exercised.
- Browser console review found no warnings or errors.

## Important judgment call

The talk's displayed `BellCurve6` expression did not reconcile with the visible symmetric graph under the functions previously defined in the talk. The agent recorded the contradiction and excluded that technique instead of guessing a repair. This is the behavior the evidence model is intended to encourage.

## Boundary

The interface and explanatory overlays are adaptations. Platform-specific performance claims were not repeated because the artifact did not benchmark them. No transcript or source frame is included in this repository.
