# 3. Related work and gap

| Work | What it does | Difference |
|---|---|---|
| DDNN (ICDCS 2017) | Splits a network across device, edge and cloud with early exit | Image classification, not voice-controlled robots |
| ASTA (arXiv 2512.12769) | Voice control from a Jetson; routes only the LLM step between edge and cloud based on CPU load, temperature and latency | Two tiers, decision on device health, no microcontroller, no safety rule |
| Willow | Open-source ESP32 voice assistant | User selects local or cloud manually |

**Gap:** automatic selection across three tiers, including a microcontroller, decided by the content of the command, with a safety guarantee.

**Feasibility:** a small keyword model on an ESP32 is estimated at 90–150 ms (not yet measured) against ~1,800 ms for the cloud. Whisper `base.en` runs on the laptop CPU in ~0.5 s (post 7).

**Milestones:** (1) always-cloud control, done; (2) edge tier and rule-based scheduler, done; (3) evaluation against baselines, in progress; (4) device tier, planned; (5) learned scheduler (contextual bandit), planned.

→ [Post 4: Hardware](04-koti-and-soldering-the-mic.md)
