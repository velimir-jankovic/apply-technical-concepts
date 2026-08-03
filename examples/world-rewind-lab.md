# World Rewind Lab

[Open the lab](https://world-rewind-lab.velimirj1.chatgpt.site) ·
[Read the source](https://github.com/velimir-jankovic/world-rewind-lab) ·
[Watch the talk](https://www.youtube.com/watch?v=ueEmiDM94IE&t=2276s)

![World Rewind Lab](assets/world-rewind-lab-social.png)

I built this because I was not sure the skill's frame extraction was pulling its
weight. The source was Jared Cone's GDC talk, *It IS Rocket Science! The Physics
of Rocket League Detailed*. The task was neutral: find a reusable concept and
make the smallest runnable proof that could falsify a bad implementation.

## Where the frames changed the work

The transcript describes the usual correction loop: keep input and state
history, compare an authoritative snapshot, restore history, and replay. That is
enough for a summary.

The slide sequence around 39:45 is more specific. It first restores the car,
then restores all physics actors to the same historical frame, then catches the
whole scene up. Looking at the nearby frames made the interaction boundary
obvious. The proof therefore needed two bodies and a collision; a single moving
dot would have missed the point.

## The experiment

The browser lab uses one deterministic step function for three timelines:

1. the server timeline;
2. a broken replay that restores the car but leaves the ball in the client's
   present;
3. a full replay that restores both bodies to the server snapshot.

At the default 200 ms and 120 Hz, the correction runs 24 fixed steps. The broken
path leaves the ball 1.223 m from the server result in this toy world. The
full-world path ends with 0.000 m of combined car and ball error.

The tick-rate panel uses a second small contact experiment. A 60 Hz run shows a
phase-shift spread of 0.0184; at 120 Hz the same model produces 0.0042. Those are
measurements from this repository, not claims about Rocket League.

## Proof

- Four deterministic simulation tests pass.
- The full-world replay matches the server state exactly.
- The deliberately broken restore changes both the final state and collision.
- The page server-renders and contains no starter content.
- Desktop and mobile layouts were reviewed at 1600×900 and 390×844.
- The replay button was exercised mid-run; the counter and rail advanced
  together.
- A clean dependency audit reports no known vulnerabilities.

## Boundaries

This is a one-dimensional teaching model. It has no rigid-body solver, packet
transport, smoothing, cheating defenses, platform determinism work, or
production car behavior. It does not contain a transcript, source frame, or any
game code.

That small scope is intentional. The lab is meant to make one failure mode easy
to inspect, test, and argue about.
