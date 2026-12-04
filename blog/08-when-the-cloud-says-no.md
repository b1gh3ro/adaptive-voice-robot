# 8. When the cloud says no: 504, 404, 503

*4 Dec 2026, about 9:40 pm*

Right after the edge started working, the cloud decided it had had enough. Here's the play-by-play, straight from `decision_log.csv`:

| Time | What I tried | Google said |
|---|---|---|
| 21:36 | Gemini 2.5 Flash | ✅ worked (7.9 s) |
| 21:36–21:39 | same | ❌ **504 DEADLINE_EXCEEDED**, 3 in a row |
| 21:41–21:43 | switched to a "faster" Lite model | ❌ **404**: *"no longer available to new users"* 💀 |
| 21:44 | switched to the model the error suggested | ❌ **503**: *"experiencing high demand"* |
| 21:44 | same, again | ✅ worked (5.5 s) |
| 21:44 | same, again | ❌ 503 |

## "Is it my free quota?"

That was my first thought. It isn't. Running out of quota gives a different error: **429 RESOURCE_EXHAUSTED**. I haven't had one of those. A **503** means the model is overloaded for everyone. My requests were simply among the ones getting turned away.

Lesson: **read the actual error code** before blaming yourself. (Or Google. Read it before blaming anyone.)

## The part I'm actually proud of

Every time the cloud failed, the robot **did nothing**. The OLED showed *"Cloud failed: say it simply"*, and the servos stayed put.

It didn't guess. It didn't half-do the command. And through all of it:

- "look left" kept working (edge)
- "stop" kept working (edge, R1)

In other words, the exact situation the project is about happened to me live on a Friday night. The cloud became slow and unreliable, and the parts that matter kept working because they never depended on it.

If anyone at my evaluation asks *"why not just send everything to the cloud?"*, I now have a log file to show them.

## What's next (before Monday)

- [ ] **Retry and fall back** to a second cloud model when Google says 503 or 504, and log which model answered
- [ ] Record a proper dataset (simple / safety / complex / noise phrases) and run `evaluate.py` across all three modes: always-edge, always-cloud and adaptive
- [ ] Charts: latency by mode, accuracy by category, false actions on noise, stop latency
- [ ] A demo video: one edge command, one cloud command, and "stop"
- [x] Build the cardboard body (yes, really, cardboard)

## And after Monday

- The **device tier**, once the new INMP441s arrive and I've learned to solder like a functioning adult
- **Scheduler v2**: replace the hand-written thresholds with a **contextual bandit** that learns from `decision_log.csv` which tier to pick

More soon. Probably at an unreasonable hour.

→ [Post 9: It has a body now](09-it-has-a-body.md)
