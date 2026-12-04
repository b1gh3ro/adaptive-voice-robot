# Build log: teaching a cardboard robot when to ask the cloud

*by Mohammed Saad, final-year B.E. CSE (Honors), UCE Osmania University*

This is the messy, honest diary of my final-year major project:
**Adaptive Edge-Cloud Processing of Voice Commands for Low-Cost Robots.**

The short version: I'm building a small desk robot (an ESP32, a couple of servos and an OLED face) that you talk to. Every voice command can be handled in one of three places: on the robot, on my laptop, or in the cloud. A scheduler decides which one, command by command. And no matter what, **"stop" never waits for the internet.**

The long version is below, including the parts where things caught fire. Figuratively. Mostly.

![The OLED in voice mode: Listening, Sending audio to server, Sorry, try again](images/oled-voice-mode.gif)

## Posts

1. [From "what even is a major project?" to an idea](01-picking-the-project.md)
2. [Version zero: send everything to the cloud and hope](02-version-zero-always-cloud.md)
3. [Is my final-year project even original?](03-is-this-original.md)
4. [Shopping in Koti, and my first solder joint](04-koti-and-first-solder.md)
5. [RIP INMP441: the microphone that heard nothing (and the AI that heard "stop" anyway)](05-rip-inmp441.md)
6. [Three tiers, one scheduler, and why "don't look left" is a trap](06-three-tiers-one-scheduler.md)
7. [The edge wakes up: 0.5 seconds vs 10](07-the-edge-wakes-up.md)
8. [When the cloud says no: 504, 404, 503](08-when-the-cloud-says-no.md)

## Status as of 4 Dec 2026

| Tier | What | Status |
|---|---|---|
| Device | ESP32 keyword spotting | Planned (waiting on a new mic) |
| Edge | Laptop, faster-whisper + keyword grammar | Working |
| Cloud | Gemini, via the `google-genai` SDK | Working, when Google lets it |

Evaluation is on Monday, 7 Dec. Wish me luck.
