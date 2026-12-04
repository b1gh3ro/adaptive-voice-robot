# 6. Three tiers, one scheduler, and why "don't look left" is a trap

*4 Dec 2026*

Time for the actual idea. Here's the pipeline:

```
mic ──audio──▶ EDGE (laptop): faster-whisper → text → keyword grammar
                         │
                   SCHEDULER decides
              ┌──────────┼──────────────┐
          act here    ask the cloud   do nothing
              │          │
              │     CLOUD: Gemini
              ▼          ▼
         ESP32 /do ──▶ servos + OLED (shows which tier answered)
```

The device tier (keyword spotting on the ESP32 itself) is **planned, not built**. It needs a working microphone, see the previous post. I'd rather tell you that than pretend.

## The rules (scheduler v1)

I kept the scheduler as plain hand-written rules in `scheduler.py`, with no network code, no model code and no I/O. That means I can unit-test it and put it on a slide. In priority order:

| Rule | When | What happens |
|---|---|---|
| **R1 Safety** | "stop", "halt", "wait", "freeze" or "enough" appears **anywhere** | `stop`, right now, at the edge. Even at low confidence. |
| **R2 No speech** | Empty transcript, or Whisper thinks nobody spoke | Do nothing. (Hello, Gemini-hearing-"stop"-in-noise.) |
| **R3 Edge** | The grammar understands **every** word, confidence ≥ 0.55, and there's no negation | Act at the edge. Fast. |
| **R4 Cloud** | Unknown words, negation, or low confidence | Ask Gemini |
| **R5 Offline** | None of the above, and no internet | Do nothing, and say so. Never guess. |

25 unit tests, all passing. I'm smugger about that than I should be.

## How does "look to the left" become `look_left`?

The edge doesn't store fixed sentences. It has a small **keyword grammar**, a list of regular expressions. The `look_left` one is roughly:

```
(look | turn | face | go | head) + [to] + [the | your] + left
```

So "look left", "turn left", "look to the left" and "face your left" all match. Then comes the important bit: after removing the matched words, **every leftover word must be filler** ("please", "robot", "hey", "now"…).

- "please look left, robot" → leftovers are all filler → **understood**, the edge acts
- "look left quickly three times" → "three" and "times" aren't filler → **not understood**, so it goes to the cloud

That second check is what makes the scheduler work.

## The trap

I ran some phrases through the grammar in two modes: **edge-only** (a naive baseline that runs whatever the grammar finds) and **adaptive** (my scheduler).

| You say | Edge-only does | Adaptive does |
|---|---|---|
| "say goodbye" | nothing | → cloud |
| "glance left" | nothing | → cloud |
| "wave twice" | waves **once** | → cloud |
| "look left then right" | looks left **only** | → cloud |
| **"do not look left"** | **looks left** 🙃 | → cloud (negation detected) |

Read that last row again. A naive keyword matcher sees "look left", ignores the "do not", and does **the exact opposite** of what you asked.

That's the whole argument for a scheduler in one example. The edge is fast but literal. The cloud is smart but slow. You need something that knows **when the edge is out of its depth**.

→ [Post 7: The edge wakes up](07-the-edge-wakes-up.md)
