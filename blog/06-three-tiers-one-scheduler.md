# 6. Scheduler design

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

The device tier is planned (it needs a working microphone).

**Rules (scheduler v1, `scheduler.py`, no I/O, unit-tested), in priority order:**

| Rule | Condition | Action |
|---|---|---|
| R1 Safety | "stop", "halt", "wait", "freeze" or "enough" anywhere | `stop` at the edge, at any confidence |
| R2 No speech | Empty transcript or high no-speech probability | Nothing |
| R3 Edge | Every word covered by the grammar, confidence ≥ 0.55, no negation | Act at the edge |
| R4 Cloud | Unknown words, negation or low confidence | Gemini |
| R5 Offline | Otherwise, with no network | Nothing; the reply says so |

**Grammar.** Each action is a regular expression, e.g. `(look|turn|face|go|head) [to] [the|your] left`. After matching, every remaining word must be a filler word ("please", "robot", "now"); otherwise the command is not understood and goes to R4.

**Naive baseline vs scheduler:**

| Command | Edge-only | Adaptive |
|---|---|---|
| "say goodbye" | nothing | cloud |
| "wave twice" | waves once | cloud |
| "look left then right" | looks left only | cloud |
| "do not look left" | **looks left** | cloud (negation) |

→ [Post 7: Edge tier results](07-the-edge-wakes-up.md)
