# 1. From "what even is a major project?" to an idea

Confession: when this started, my honest first question was *"what even is a major project?"* Not the topic, the *format*. How do OU major projects actually work? Team, guide, synopsis, reviews, a report, a viva at the end. Okay. Got it. Now: **what do I build?**

I wanted something with real computer-science depth. Not a website with a model glued to it, and not something that falls apart the moment someone asks *"so what did **you** do?"*

## Ideas that didn't make it

| Idea | Why it died |
|---|---|
| **AgentOS**, an "AI operating system" | The more I looked at it, the more it felt like a gimmick: a nice wrapper around Gemini, with Gemini doing all the work. |
| **ESP32 predictive maintenance** | Sensors → threshold → alert. Too simple, not enough CS. |
| **A walking quadruped** | Fun, but gait tuning is a research project of its own. Too risky with a deadline. |

## What I already had on my desk

Funny how the parts drawer decides things. I'd bought a pile of hardware for a robot build that never happened: **8 MG90S servos**, **INMP441 microphones**, an **SSD1306 OLED**, and a plain **ESP32**.

![Online order summary: berg strips, soldering iron, flux, solder, heat shrink, jumper wires, XL4015, ESP32, OLED, 8 MG90S servos, 2 ESP32-C3 boards, PAM8403 amplifiers and 2 INMP441 mics, total Rs 3,062](images/parts-order-summary.png)
*The order that started it all: ₹3,062. Eight servos for ₹980 felt like a bargain at the time. I had no plan for them yet.*

Servos + mic + screen + Wi-Fi chip… that's a robot you can *talk* to.

## The actual idea

Most "talk to your robot" demos work like this: microphone → internet → a big model in a data centre → back over the internet → robot moves. It looks magical in a video. But say **"stop"**, and your robot has to:

1. record you,
2. upload the audio,
3. wait in a queue behind everyone else on the planet,
4. get an answer back,
5. *then* stop.

If the Wi-Fi hiccups, the robot just… keeps going.

The opposite extreme isn't great either. A microcontroller can run a tiny keyword model, which is instant and offline but knows maybe ten words. Ask it to "dance for me" and you get a blank stare.

So there are three places a voice command could be handled:

| Tier | Speed | Smarts | Needs internet |
|---|---|---|---|
| **Device** (ESP32) | Instant | ~10 keywords | No |
| **Edge** (my laptop) | Fast | Real speech-to-text + a grammar | No |
| **Cloud** (Gemini) | Slow, unpredictable | Understands almost anything | Yes |

None of them is right for *every* command. So the project became:

> **A scheduler that picks the tier for each voice command, based on confidence, network and urgency. And "stop" is always handled locally. Always.**

Title: *Adaptive Edge-Cloud Processing of Voice Commands for Low-Cost Robots.* Very serious. The robot will be made of cardboard.

→ [Post 2: Version zero](02-version-zero-always-cloud.md)
