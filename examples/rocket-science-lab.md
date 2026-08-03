# Proof of concept: Rocket Science Lab

> A newer version of this experiment now has runnable source and a live build:
> [World Rewind Lab](world-rewind-lab.md).

This independent forward test asked the skill to implement a proportionate concept from a complex production talk instead of attempting a superficial Rocket League clone.

## Input

- **Source:** [It IS Rocket Science! The Physics of Rocket League Detailed](https://www.youtube.com/watch?v=ueEmiDM94IE)
- **Task:** Build the smallest runnable artifact that faithfully demonstrates the talk's most reusable core techniques and choose a proof strategy suited to the complexity.
- **Context supplied:** The skill, the video URL, and the neutral task above.

## Concept-to-implementation trace

| Class | Video evidence | Resulting decision |
| --- | --- | --- |
| Stated | [04:45–08:21](https://www.youtube.com/watch?v=ueEmiDM94IE&t=285s): fixed 120 Hz stepping reduces penetration variation compared with larger discrete steps, at greater simulation cost. | Compare two nearby starts at 60 Hz and 120 Hz in an inspectable contact model. |
| Shown | [06:39–07:33](https://www.youtube.com/watch?v=ueEmiDM94IE&t=399s): the animated explanation links step phase, penetration, sampled normal, and trajectory. | Preserve that causal chain in the smallest circle-contact world. |
| Stated + shown | [37:42–40:15](https://www.youtube.com/watch?v=ueEmiDM94IE&t=2262s): compare tagged history, restore the historical world, revert all physics actors, and replay to the present. | Build local-actor-only and whole-scene replay lanes from one deterministic step function. |
| Stated + shown | [42:25–43:18](https://www.youtube.com/watch?v=ueEmiDM94IE&t=2545s): 200 ms at 120 Hz requires 24 correction frames. | Use a bounded 24-frame replay and expose the count in both UI and tests. |
| Adapted | [47:43–48:08](https://www.youtube.com/watch?v=ueEmiDM94IE&t=2863s): the speaker would investigate penetration depth before simply choosing 120 Hz. | Add swept time-of-impact as an explicitly adapted comparison, not as claimed Rocket League code. |

## Generated proof of concept

### Contact phase

![Fixed-step contact comparison](assets/rocket-contact-lab.png)

The selected scenario produced `0.468 m` trajectory spread at 60 Hz, `0.072 m` at 120 Hz, and `0.000 m` with the adapted swept-contact comparison.

### Whole-scene reconciliation

![Whole-scene reconciliation](assets/rocket-reconciliation.png)

At the correction frame, replaying only the local car left `0.700 m` of ball error and later predicted the hit 21 frames early. Replacing the complete historical world and replaying all 24 inputs restored exact agreement in the deterministic model.

## Proof

- Five deterministic tests passed.
- Identical simulation inputs produced identical outputs.
- The 120 Hz trajectory spread was substantially lower than at 60 Hz.
- Whole-scene replay matched authority and the collision frame; local-actor-only replay did not.
- Live pause/resume and timeline replay controls passed.
- Desktop layout and both comparison panels passed visual review without horizontal overflow.
- Browser console review found no warnings or errors.

## Boundary

This is not Bullet, Unreal Engine, or Rocket League physics. It omits a rigid-body solver, production car behavior, packet transport, server input buffering, smoothing, cheating defenses, and cross-platform floating-point concerns. The 1D network world and circle-contact model preserve specific causal relationships for inspection; they do not claim production parity. No transcript or source frame is included in this repository.
