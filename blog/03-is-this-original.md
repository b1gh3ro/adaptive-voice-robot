# 3. Is my final-year project even original?

Every student gets this afternoon at some point. Mine went like this.

## Doubt 1: "Has this been done already?"

Kind of, which was both reassuring and annoying to find out.

- **DDNN** (Harvard, ICDCS 2017) splits a neural network across device, edge and cloud, and exits early when it's confident. Very close in spirit, but it's about image classification, not voice-controlled robots.
- **ASTA** (2025, arXiv 2512.12769) controls IoT devices by voice from a Jetson board. Speech recognition always runs locally; only the LLM step is routed between edge and cloud, and the decision is based on **device health** (CPU load, temperature, network latency), not on what was said. **Two** paths, no microcontroller, no safety rule.
- **Willow**, an open-source ESP32 voice assistant, lets *you* pick local or cloud mode. **Manually.**

So the pieces exist. What I couldn't find was this combination: **automatic** choice across **three** tiers, **including a microcontroller**, with a **safety guarantee** in the scheduler. That's my gap, and now I can say so with references instead of vibes.

## Doubt 2: "If it made sense, someone would've done it"

This one is sneaky, because it sounds like humility. But by that logic nobody would ever build anything. Most useful work is a new *combination* of known pieces, applied to a specific setting with specific constraints. Mine: cheap hardware, unreliable networks, and a command ("stop") that can't wait. Done.

## Doubt 3: "Can an ESP32 really beat the cloud?"

For simple keyword spotting, yes, by a lot. My **estimate** for a small keyword model on a plain ESP32 is roughly **90–150 ms**, against the ~1,800 ms I'd measured for the cloud on a *good* day. I haven't measured the device tier myself yet (see post 5 for why), so that stays an estimate until I do.

## Doubt 4: "Is my laptop too slow for the edge tier?"

It's an i9. Small Whisper models run fine on a CPU. (Spoiler from post 7: ~0.5 s per command.)

## Doubt 5: "Isn't this ECE, not CS?"

The hardware is the **testbed**. The contribution is the **scheduling policy**: deciding, under uncertainty, where computation should happen. Then evaluating it fairly against baselines. That's distributed systems, ML and software engineering. The servos are just how you *see* the decision.

## What I did about the risk

I set up a **risk ladder**: a list of milestones where each step is already a passable project, so nothing later can sink the whole thing.

1. Always-cloud voice control works ✅
2. Edge tier + rule-based scheduler works ✅
3. Evaluation against three baselines (in progress)
4. Device tier on the ESP32 (planned)
5. A learning scheduler, a contextual bandit (after the first evaluation)

→ [Post 4: Shopping in Koti and soldering the mic](04-koti-and-soldering-the-mic.md)
