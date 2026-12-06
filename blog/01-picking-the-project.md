# 1. Problem and project choice

**Problem.** Cloud-based voice control adds seconds of latency and fails without a network. That is unacceptable for urgent commands such as "stop". A microcontroller alone can only recognise a few keywords.

**Rejected alternatives:** an LLM "agent OS" (the model does the work, little original CS), ESP32 predictive maintenance (threshold alerts, too simple), a walking quadruped (gait control too risky for the first phase).

**Three processing tiers:**

| Tier | Latency | Capability | Network |
|---|---|---|---|
| Device (ESP32) | lowest | ~10 keywords | not needed |
| Edge (laptop) | low | speech-to-text + command grammar | not needed |
| Cloud (Gemini) | high, variable | open-ended language | required |

**Contribution:** a scheduler that selects the tier per command from confidence, network state and urgency, with "stop" always handled locally.

**Hardware available:** 8× MG90S servos, INMP441 MEMS microphones, SSD1306 OLED, ESP32.

→ [Post 2: Always-cloud baseline](02-version-zero-always-cloud.md)
