# Adaptive Edge-Cloud Voice Control for Low-Cost Robots

**A scheduler that decides, for every spoken command, whether it runs on the microcontroller, a local edge server or the cloud, and guarantees that "stop" never waits for the network.**

Final-year major project, B.E. Computer Science & Engineering (Honors), University College of Engineering, Osmania University. Author: **Mohammed Saad**.

<p align="center">
  <img src="blog/images/robot-moves.gif" height="380" alt="The cardboard robot turning its head on a voice command">
  <img src="blog/images/robot-cardboard-body.jpg" height="380" alt="The cardboard desk robot: box body, small box head with an OLED face showing what it heard">
</p>

**Jump to:** 🎬 [**Demo guide**](DEMO.md) · [The problem](#the-problem) · [Results so far](#results-so-far) · [What I built](#what-i-built) · [Run it](#run-it-windows-powershell) · [Hardware](#hardware) · 📝 [**Build log**: how this was built, including everything that broke](#build-log)

---

## The problem

Voice-controlled robots usually send every command to a cloud model. That's flexible, but slow and unpredictable, and it fails completely when the network does. On my always-cloud prototype, the median command took **3.4 s**, and the worst took **45.6 s**. That's unacceptable for a command like "stop".

Running everything on-device is fast but understands only a handful of keywords. **No single tier is right for every command.**

## The approach

Three processing tiers, and a scheduler that picks one per command:

```
mic ──audio──▶ EDGE (laptop CPU): faster-whisper → transcript → keyword grammar
                          │
                    SCHEDULER (rules v1)
           ┌──────────────┼───────────────┐
       act at edge    escalate to cloud   do nothing
           │              │
           │        CLOUD: Gemini (structured JSON output)
           ▼              ▼
      ESP32 ──▶ servos + OLED (shows which tier answered, and its latency)
```

| Rule | Condition | Decision |
|---|---|---|
| R0 Addressed? | *Hands-free mode only:* the robot's name isn't said (and it isn't a stop word) | Ignore it: no action, no cloud call, audio not kept |
| R1 Safety | "stop / halt / wait / freeze" (also Hindi *ruko*, Telugu *aagu*) anywhere, no name needed | `stop` locally, immediately, even at low confidence |
| R2 No speech | Empty transcript or high no-speech probability | Do nothing (blocks hallucinated commands) |
| R3 Edge | Grammar covers every word, confidence ≥ 0.55, no negation | Act at the edge |
| R4 Cloud | Unknown words, negation, or low confidence | Escalate to the cloud, **which is treated as expensive**: longer phrases with no command words and not addressed to the robot are dropped (in testing the cloud invented actions for chatter, e.g. "Happy Monday!" → raise arm) |
| R5 Offline | Network down and R3 doesn't apply | Do nothing and say so. Never guess. |

**How this differs from related work:** DDNN (ICDCS 2017) does device/edge/cloud early exit for image classification. ASTA (arXiv 2512.12769) keeps speech recognition on a Jetson and routes only the LLM step between edge and cloud, based on **device health** (CPU load, temperature, network latency). Willow leaves the local/cloud choice to the user. This project routes on **the command itself** (grammar coverage, ASR confidence, negation, urgency) and combines **automatic three-tier selection**, a **microcontroller tier** and a **safety guarantee** in the scheduling policy.

## Results so far

Live measurements from `server/decision_log.csv` (laptop i9, faster-whisper `base.en` int8):

| Command | Tier chosen | Rule | Server latency |
|---|---|---|---|
| "Stop." | Edge | R1 safety | **523 ms** |
| "Look to the left." | Edge | R3 confident | **741 ms** |
| "Dance for me" (before it became an edge trick) | Cloud | R4 unknown words | 7.9–10.5 s |

- **Graceful degradation:** during a cloud outage (Gemini returning 503/504), edge commands and "stop" kept working, and cloud-bound commands safely did nothing instead of guessing.
- **Safety finding:** on audio from a faulty microphone (pure noise), the cloud model "transcribed" the commands **"stop"** and **"nod"**, which nobody said. Rule R2 and output whitelisting exist because of this.
- **Naive-baseline failure:** an always-edge keyword matcher executes `look_left` for "**do not** look left". The adaptive scheduler detects the negation and escalates.

Across 330 logged commands (4–5 Dec): median server latency **1.0 s** at the edge (64 commands), **4.1 s** through the cloud (114), and **0.48 s** for "stop" (8). 11 cloud calls failed; in each case the robot did nothing.

A full evaluation (accuracy per command category, false actions on noise, latency distributions) against **always-edge** and **always-cloud** baselines is in progress with `server/evaluate.py`.

## What I built

| Area | Work |
|---|---|
| **Embedded firmware** (C++, ESP32) | I2S microphone capture, HTTP client/server, servo control, OLED UI, button debouncing, GPIO0 clock-conflict fix |
| **Signal processing** | Diagnosed a failed MEMS mic from spectra (99.9% of energy at 3–10 Hz, 5,198 clipped samples); implemented a DC blocker and a 2nd-order Butterworth 120 Hz high-pass on the MCU |
| **Edge inference** | faster-whisper (CTranslate2, int8) on CPU; confidence from token log-probabilities; a vocabulary hint that fixed real mishearings ("Use your arm" → "Raise your arm", "Live" → "Wave") |
| **Cloud integration** | Gemini with a full robot briefing (body limits, routines, chatter rules, Hindi/Telugu), structured JSON output, thinking disabled (about 4× lower latency), per-model timeouts, automatic fallback to a second model on 503/504/429/404 |
| **Scheduling policy** | Rule-based tier selection with a hard safety guarantee; pure-function design, unit-tested (rules, tricks and cloud fallback) |
| **Backend** | Async FastAPI service, per-request decision logging for evaluation |
| **Hands-free client** | Energy-based voice activity detection on a capture thread that never pauses; replies spoken on a separate thread; only "stop" accepted while the robot talks; wake word "Robin" with greetings and common mishearings; 8 s follow-up without the name |
| **Vision** | YuNet face detection on the laptop webcam: look-to-talk (head angle from eye and nose positions), face following (ESP32 `/track`, servo eased on the board), "imitate me" via one camera frame to Gemini (rule R4-cloud-vision) |
| **Hardware** | Separate servo power rail with shared ground and bulk capacitance; an ESP32 used as a short-circuit tester when no multimeter was available |

## Tricks (edge tier, offline, no firmware change)

The firmware executes a list of primitive moves in order (`/do?a=look_left,wave,...`), so new behaviours are composed in the edge grammar, not flashed to the robot:

| Say | Sequence |
|---|---|
| "dance" | look left → wave → look right → two-handed wave → nod → centre |
| "shake your head" | left → right → left → right → centre |
| "celebrate" | both arms up → nod → two-handed wave → arms down |
| "spin your arm" | windmill: right and left arms take turns |

Negation still escalates ("**don't** dance" goes to the cloud), and "stop" is still always decided at the edge. The robot keeps listening **while it moves**: "stop" freezes it instantly, even mid-dance, and any new command replaces the routine in progress.

## Status and roadmap

| Tier | Implementation | Status |
|---|---|---|
| Device | ESP32 on-device keyword spotting | Planned (replacement microphone on order) |
| Edge | faster-whisper `base.en` + keyword grammar | ✅ Working |
| Cloud | Gemini via `google-genai` | ✅ Working |
| Vision | YuNet on the laptop webcam: look-to-talk, face following, single-frame imitation | ✅ Working (on-robot camera planned) |

**Next:** a full three-baseline evaluation; the device tier; continuous pose imitation; **scheduler v2**, a contextual bandit that learns tier selection from the decision logs.

---

## Run it (Windows PowerShell)

```powershell
cd server
pip install -r requirements.txt
$env:GEMINI_API_KEY="your_key"
python -m uvicorn server:app --host 0.0.0.0 --port 8000
```
The first start downloads the Whisper model (~140 MB, once). Check `http://<laptop-ip>:8000/health`, which should show `"edge_ready": true`.
Use the laptop's LAN IP: on some Windows machines, `127.0.0.1:8000` is taken by WSL.

In a second terminal:
```powershell
$env:ROBOT_SERVER="http://<laptop-ip>:8000"            # once per terminal
python laptop_mic.py --esp <esp32-ip>                 # adaptive (default)
python laptop_mic.py --esp <esp32-ip> --mode edge     # always-edge baseline
python laptop_mic.py --esp <esp32-ip> --mode cloud    # always-cloud baseline
python laptop_mic.py --esp <esp32-ip> --type          # type commands instead of speaking
python laptop_mic.py --esp <esp32-ip> --listen        # hands-free: "Robin, look left" (no key press)
python laptop_mic.py --esp <esp32-ip> --listen --look # + webcam: follows your face, look-to-talk, "imitate me"
```
Robin **speaks its replies** through the laptop speakers (Windows' built-in voice, offline; `--mute` to silence it). In hands-free mode the microphone keeps listening while Robin talks, but only "stop" can interrupt it, so it never reacts to its own voice. After it answers, a follow-up within 8 s doesn't need the name.

**Vision (`--look`, `gaze.py`):** the laptop webcam runs YuNet, OpenCV's neural face detector (model in `server/models/`). Looking at the robot while you speak counts as addressing it; the head follows the nearest face (ESP32 `/track`, eased on the board; commands and stop always win); "imitate me" / "what am I holding?" send one frame to Gemini (rule R4-cloud-vision, same action whitelist). Test the camera with `python gaze.py`.

<img src="blog/images/robin-face-follow.gif" alt="Robin turning its head to follow a face" width="280">
```powershell
```
The live-demo guide is in [`DEMO.md`](DEMO.md): a 10-minute evaluation talk and a 1-hour showcase.

**Server options:** `$env:MODE="adaptive|edge|cloud"`, `$env:GEMINI_MODEL=...` (primary), `$env:GEMINI_FALLBACK="model-a,model-b"` (tried on 503/504/429/404), `$env:CLOUD_TIMEOUT_S=10` (per model), `$env:WHISPER_MODEL="tiny.en"`, `$env:MOCK="1"` (fakes the cloud, no key needed).

**Tests:** `python test_scheduler.py` and `python test_cloud_fallback.py` (no network, no hardware).

**Code layout:** `scheduler.py` (pure rules + grammar + tricks, no I/O) · `server.py` (FastAPI pipeline: edge → scheduler → cloud) · `client_common.py` (shared audio/HTTP helpers for every client script) · `laptop_mic.py`, `record_dataset.py`, `evaluate.py`, `test_client.py` (clients).

### Evaluation
```powershell
python record_dataset.py   # record labelled clips: simple, safety, complex, noise
python evaluate.py         # every clip through always-edge, always-cloud and adaptive
```
This writes `results/summary.md` and `results/eval_runs.csv`. Free Gemini keys are rate-limited, so the script pauses between cloud calls (`--delay`).

## Hardware

ESP32 (38-pin), INMP441 I2S microphone, SSD1306 OLED, MG90S servos, a 5 V supply for the servos.

| From | To | Notes |
|---|---|---|
| INMP441 VDD / GND / L/R | 3V3 / GND / GND | 3.3 V only |
| INMP441 WS / SCK / SD | GPIO 25 / 26 / 33 | |
| OLED VCC / GND / SDA / SCL | 3V3 / GND / 21 / 22 | |
| Servo signal | GPIO 18 (head pan), GPIO 19 (right arm), GPIO 23 (left arm) | |
| Servo + / − | separate 5 V supply | **not** from the ESP32 |
| Supply GND | ESP32 GND | common ground is required |
| 1000 µF capacitor | across servo 5 V and GND | |

**Firmware:** copy `firmware/voice_node/secrets.example.h` to `secrets.h` (git-ignored), fill in the Wi-Fi details and the server URL, then upload with the board set to "ESP32 Dev Module". Endpoint: `/do?a=look_left,wave` runs actions directly. Body build guide: [`BUILD_BODY.md`](BUILD_BODY.md).

## Known limitations
- The device tier is not implemented yet.
- Scheduler v1 thresholds are hand-tuned.
- The keyword grammar is English-only, so other languages always go to the cloud.
- The camera is the laptop webcam, so face following is only accurate with the laptop directly behind the robot. Imitation uses a single frame.
- Very short single-word commands ("wave") are sometimes misheard by Whisper `base.en`; the scheduler then escalates to the cloud, which is correct but slower.

---

<!-- BUILD LOG START -->
<!-- Everything below is generated by blog/build_onepage.py from blog/*.md. Edit those, then rebuild. -->

<a id="build-log"></a>

## Build log: teaching a cardboard robot when to ask the cloud

*by Mohammed Saad, final-year B.E. CSE (Honors), UCE Osmania University*

This is the messy, honest diary of my final-year major project:
**Adaptive Edge-Cloud Processing of Voice Commands for Low-Cost Robots.**

The short version: I'm building a small desk robot (an ESP32, a couple of servos and an OLED face) that you talk to. Every voice command can be handled in one of three places: on the robot, on my laptop, or in the cloud. A scheduler decides which one, command by command. And no matter what, **"stop" never waits for the internet.**

The long version is below, including the parts where things caught fire. Figuratively. Mostly.

![The OLED in voice mode: Listening, Sending audio to server, Sorry, try again](blog/images/oled-voice-mode.gif)

**Posts**

1. [From "what even is a major project?" to an idea](#post-1)
2. [Version zero: send everything to the cloud and hope](#post-2)
3. [Is my final-year project even original?](#post-3)
4. [Shopping in Koti, and soldering the mic](#post-4)
5. [RIP INMP441: the microphone that heard nothing (and the AI that heard "stop" anyway)](#post-5)
6. [Three tiers, one scheduler, and why "don't look left" is a trap](#post-6)
7. [The edge wakes up: 0.5 seconds vs 10](#post-7)
8. [When the cloud says no: 504, 404, 503](#post-8)
9. [It has a body now (and it knows tricks)](#post-9)
10. [Better listening, and a camera](#post-10)

---

<a id="post-1"></a>

### 1. From "what even is a major project?" to an idea

Confession: when this started, my honest first question was *"what even is a major project?"* Not the topic, the *format*. How do OU major projects actually work? Team, guide, synopsis, reviews, a report, a viva at the end. Okay. Got it. Now: **what do I build?**

I wanted something with real computer-science depth. Not a website with a model glued to it, and not something that falls apart the moment someone asks *"so what did **you** do?"*

#### Ideas that didn't make it

| Idea | Why it died |
|---|---|
| **AgentOS**, an "AI operating system" | The more I looked at it, the more it felt like a gimmick: a nice wrapper around Gemini, with Gemini doing all the work. |
| **ESP32 predictive maintenance** | Sensors → threshold → alert. Too simple, not enough CS. |
| **A walking quadruped** | Fun, but gait tuning is a research project of its own. Too risky with a deadline. |

#### What I already had on my desk

Funny how the parts drawer decides things. I'd bought a pile of hardware for a robot build that never happened: **8 MG90S servos**, **INMP441 microphones**, an **SSD1306 OLED**, and a plain **ESP32**.

![Online order summary: berg strips, soldering iron, flux, solder, heat shrink, jumper wires, XL4015, ESP32, OLED, 8 MG90S servos, 2 ESP32-C3 boards, PAM8403 amplifiers and 2 INMP441 mics, total Rs 3,062](blog/images/parts-order-summary.png)
*The order that started it all: ₹3,062. Eight servos for ₹980, bought for a robot that never got built.*

Servos + mic + screen + Wi-Fi chip… that's a robot you can *talk* to.

#### The actual idea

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

→ [Post 2: Version zero](#post-2)

[↑ Back to build log contents](#build-log)

---

<a id="post-2"></a>

### 2. Version zero: send everything to the cloud and hope

Before building anything clever, I built the "everyone else does it this way" version. Partly as a baseline to beat, partly because I wanted *something* moving on my desk.

#### The setup

- **ESP32** running a small web server
- **MG90S servos**: one turns the head, one swings an arm
- **SSD1306 OLED** showing what the robot heard
- A **FastAPI** server on my laptop that forwards the audio to **Gemini 2.5 Flash** and asks for JSON back: a transcript, a list of actions, and a short reply

The robot knows exactly 8 actions: `stop`, `center`, `look_left`, `look_right`, `raise_arm`, `lower_arm`, `wave`, `nod`. Gemini has to pick from that list, and a `clean()` function throws away anything else. **Never trust model output.** That rule pays for itself in post 5.

#### Every mistake I made getting it running

Debugging stories are the most honest part of any project, so here's my full list:

- **`MOCK=1` doesn't work in PowerShell.** That's bash syntax. PowerShell wants `$env:MOCK="1"`.

![PowerShell: MOCK=1 is not recognized as the name of a cmdlet, function, script file or operable program](blog/images/powershell-mock-error.png)
*Mistake number one.*

- **I ran the server in WSL by accident.** WSL has its own network, so the ESP32 couldn't reach it. Moved it to plain PowerShell.
- **`ip a` in WSL gave me the wrong IP.** The real one comes from `ipconfig` on Windows.
- **The ArduinoJson library wasn't installed.** Compile error; installed it from the Library Manager.

- **The BOOT button kept pressing itself.** The ESP32 sent silent audio to the server in an endless loop: `peak level 0`, send it anyway, get "Sorry, try again" back, repeat. (I fixed it properly later; see post 5.)

![Serial Monitor: Recorded 32000 samples, peak level 0, HTTP 200, transcript empty, Sorry try again, then Listening again on its own](blog/images/silent-audio-loop.png)
*Nobody pressed anything. Nobody said anything. The ESP32 recorded silence and sent it to the cloud anyway, over and over.*

- **Old logs from a previous robot sketch** were still printing in the Serial Monitor and confused me for a good while.

![Serial Monitor: Running in AP-only mode, AP Created IP 192.168.4.1, mDNS responder started http://sesame-robot.local, then Wi-Fi failed](blog/images/old-sketch-logs.png)
*"sesame-robot.local"? That's not my code. These lines were left over from the robot sketch that used to live on the board.*
- **My mic was with my brother.** So I added a **laptop-mic mode** (the laptop records, the ESP32 just moves) and a **text mode** (type commands in the Serial Monitor). Both turned out to be really useful later.
- **A mysterious 404:** on my laptop, `127.0.0.1:8000` is answered by *something else* (probably WSL). Using the laptop's Wi-Fi IP fixed it.

And then: **"wave your hand"** → Gemini → `['wave']` → ESP32 → the arm waved. First success. 🎉

#### The first real number: 7 seconds

Each command took **about 7,000 ms**. Seven seconds to wave.

![Terminal: Laptop-mic mode, peak level 22245, Heard 'wave your hand' -> actions ['wave'] (7065 ms), Sent to ESP32, Total 7243 ms](blog/images/first-success-7-seconds.png)
*The first time it worked end to end. Note the timing: 7,065 ms for Gemini alone. (The 404 traceback above it is the mystery from post 5.)*

Two changes brought it down:

1. **Turning off Gemini's "thinking".** For a task like *pick one of 8 actions*, the model doesn't need to reason through it.
2. **Making the server handle requests concurrently**, instead of blocking.

The result was **about 1,800 ms, roughly 4× faster.** Nice! And still way too slow for "stop".

![Terminal: Heard 'Look left.' -> actions ['look_left'] (1781 ms), Total 1883 ms; Heard 'Look right' -> actions ['look_right'] (1714 ms), Total 1798 ms](blog/images/after-fix-1-8-seconds.png)
*After the two fixes: 1,781 ms and 1,714 ms. Better. Still nearly two seconds for a robot to look sideways.*

That's the moment the project stopped being a vague idea and became a real argument.

#### What the log says over the whole day

The server logged every cloud request to `latency_log.csv`: **240 rows**.

| What happened | Count |
|---|---|
| ❌ Failed because **I hadn't set the API key** | **194** |
| ❌ Google said 503 (overloaded) | 3 |
| ❌ No internet (DNS failed) | 2 |
| ✅ Actually worked | 41 |

Yes, 194. PowerShell environment variables only live as long as that terminal window, and I kept opening new ones.

Of the 41 that worked, the median was **3.4 s** and the worst was **45.6 s**. On a good run the cloud does ~1.8 s. On a bad one, the robot could finish its shift and go home before it stops.

→ [Post 3: Is this even original?](#post-3)

[↑ Back to build log contents](#build-log)

---

<a id="post-3"></a>

### 3. Is my final-year project even original?

Every student gets this afternoon at some point. Mine went like this.

#### Doubt 1: "Has this been done already?"

Kind of, which was both reassuring and annoying to find out.

- **DDNN** (Harvard, ICDCS 2017) splits a neural network across device, edge and cloud, and exits early when it's confident. Very close in spirit, but it's about image classification, not voice-controlled robots.
- **ASTA** (2025, arXiv 2512.12769) controls IoT devices by voice from a Jetson board. Speech recognition always runs locally; only the LLM step is routed between edge and cloud, and the decision is based on **device health** (CPU load, temperature, network latency), not on what was said. **Two** paths, no microcontroller, no safety rule.
- **Willow**, an open-source ESP32 voice assistant, lets *you* pick local or cloud mode. **Manually.**

So the pieces exist. What I couldn't find was this combination: **automatic** choice across **three** tiers, **including a microcontroller**, with a **safety guarantee** in the scheduler. That's my gap, and now I can say so with references instead of vibes.

#### Doubt 2: "If it made sense, someone would've done it"

This one is sneaky, because it sounds like humility. But by that logic nobody would ever build anything. Most useful work is a new *combination* of known pieces, applied to a specific setting with specific constraints. Mine: cheap hardware, unreliable networks, and a command ("stop") that can't wait. Done.

#### Doubt 3: "Can an ESP32 really beat the cloud?"

For simple keyword spotting, yes, by a lot. My **estimate** for a small keyword model on a plain ESP32 is roughly **90–150 ms**, against the ~1,800 ms I'd measured for the cloud on a *good* day. I haven't measured the device tier myself yet (see post 5 for why), so that stays an estimate until I do.

#### Doubt 4: "Is my laptop too slow for the edge tier?"

It's an i9. Small Whisper models run fine on a CPU. (Spoiler from post 7: ~0.5 s per command.)

#### Doubt 5: "Isn't this ECE, not CS?"

The hardware is the **testbed**. The contribution is the **scheduling policy**: deciding, under uncertainty, where computation should happen. Then evaluating it fairly against baselines. That's distributed systems, ML and software engineering. The servos are just how you *see* the decision.

#### What I did about the risk

I set up a **risk ladder**: a list of milestones where each step is already a passable project, so nothing later can sink the whole thing.

1. Always-cloud voice control works ✅
2. Edge tier + rule-based scheduler works ✅
3. Evaluation against three baselines (in progress)
4. Device tier on the ESP32 (planned)
5. A learning scheduler, a contextual bandit (after the first evaluation)

→ [Post 4: Shopping in Koti and soldering the mic](#post-4)

[↑ Back to build log contents](#build-log)

---

<a id="post-4"></a>

### 4. Shopping in Koti, and soldering the mic

#### Gujarati Galli

If you're in Hyderabad and need electronic components, go to **Gujarati Galli in Koti**. Not CTC in Secunderabad, which is mostly computer parts.

**Bought:**
- INMP441 microphone
- Female-to-female jumper wires
- A DC adapter (unlabelled) and a DC jack

<p>
<img src="blog/images/koti-inmp441-packet.jpg" width="49%" alt="An INMP441 microphone in an anti-static packet with yellow header pins, held over a shop counter, with rainbow jumper wires beside it">
<img src="blog/images/koti-haul.jpg" width="49%" alt="On a glass shop counter: a black DC adapter with a barrel plug, the INMP441 packet and a bundle of female-to-female jumper wires">
</p>

*Left: the INMP441, about the size of a coin, with its header pins in the bag. Right: the haul, on the counter.*

The DC jack turned out to be a panel-mount one with solder tabs, not the screw-terminal kind, so it needs soldering too.

<img src="blog/images/dc-jack.jpg" width="360" alt="A panel-mount DC barrel jack with two solder tabs held in fingers, next to the adapter cable">

**Didn't buy, on purpose:**
- **ESP32-S3**: nicer for ML, but more expensive, and the plain ESP32 does the job
- **Camera**: out of scope. This is a *voice* project. Stay focused.
- **Speaker**: none available. The robot will express itself through servo moves and an OLED face for now

#### Things I actually understood for the first time

- **The power chain:** adapter → **XL4015 buck converter** (steps the voltage down) → 5 V → servos. The servos should never run off the ESP32's own pin.
- **Why grounds must be shared:** a signal is a voltage *relative to ground*. If the servo's ground and the ESP32's ground aren't connected, "high" and "low" mean nothing to the servo.
- **How a DC jack works**, which sounds trivial until you have to wire one.

(The adapter is still unlabelled and unmeasured, so the XL4015 stays in its bag until I have a multimeter and can set it to exactly 5.0 V. A servo-frying incident is not on the risk ladder.)

#### The robot design

A **desk robot**, no legs, because see post 1 for my opinion on gait tuning.

```
        ┌───────────┐
        │  ◉     ◉  │  ← OLED face (animated eyes, planned)
        └─────┬─────┘
              │  ← pan servo: head turns left/right
   ┌──────────┴──────────┐
   │                     │══════  ← arm: ice-cream stick on a servo horn
   │      body box       │
   └─────────────────────┘
```

The body is cardboard for now.

#### Soldering the mic

Night time. Soldering header pins onto the INMP441, using a breadboard to hold the pins straight (a good trick: push the long ends of the pins into the breadboard, drop the board on top, and everything stays square while you solder).

<p>
<img src="blog/images/breadboard-solder-trick.jpg" width="49%" alt="The INMP441 sitting on yellow header pins pushed into a breadboard, pins poking through its holes, not yet soldered">
<img src="blog/images/solder-blob.jpg" width="49%" alt="The same INMP441 after soldering: three neat joints on top, and on the bottom row a large blob spilling onto the silver outer ring plus a trail of solder along the right edge">
</p>

*Before and after. Left: pins in the breadboard, board on top, ready. Right: the top three joints are fine. The bottom row is where it went wrong.*

Most joints: fine.

One joint: **a solder blob spilled onto the board's outer ring**, which is ground. A little trail of solder ran along the edge too. You can see both in the right-hand photo: bottom left, and up the right side.

![Holding the INMP441 between two fingers after rework, with the ESP32 and OLED wired up in the background](blog/images/inmp441-solder-joints.jpg)
*Later, after a round with the desoldering wick (that's the green spool in the background). It's about the size of a fingernail. The tiny silver box in the middle is the actual microphone.*

I didn't know it yet, but that blob was the start of the longest debugging session of the project.

→ [Post 5: RIP INMP441](#post-5)

[↑ Back to build log contents](#build-log)

---

<a id="post-5"></a>

### 5. RIP INMP441: the microphone that heard nothing (and the AI that heard "stop" anyway)

This is my favourite post, because it starts as a soldering mistake and ends as the strongest argument for my whole project.

```
INMP441   ESP32
VDD   →   3V3
GND   →   GND
L/R   →   GND   (left channel)
WS    →   GPIO 25
SCK   →   GPIO 26
SD    →   GPIO 33
```

![Close-up of the ESP32's pin header with jumper wires plugged into G25, G26 and G33](blog/images/esp32-mic-pins.jpg)
*The microphone's three signal wires on G25, G26 and G33. The pin labels are tiny; I checked them about five times.*

#### Step 1: cleaning up the joints, with no multimeter

From a close-up photo, one joint was covered in strands of desoldering wick, and there was a smeared ring of solder near another pin. Shorts were very possible.

![Close-up of the INMP441 after rework: six solder joints, one fuzzy with wick strands, and solder smeared around the outer ground ring](blog/images/inmp441-joints-closeup.jpg)
*The patient. Top right: a joint wearing a fuzzy coat of desoldering wick. Bottom left and right: solder smeared along the outer ring, which is ground.*

I didn't have a multimeter. So I wrote **`short_check.ino`**: it uses the ESP32's own pins with their **internal pull-up resistors** to check whether two lines are connected to each other or to ground.

Confession: I was confident in my joints, so I skipped running it and went straight to testing the mic. (Spoiler: in the end, the problem wasn't a short.)

**Lesson:** a microcontroller can stand in as a basic short-circuit tester. Not as good as a multimeter, but miles better than squinting.

#### Step 2: turning voice mode back on

Voice mode (press BOOT, talk) had been switched off with the very professional `if (false && ...)`. Now I turned it back on properly:

- an **80 ms debounce** on the button, so electrical noise can't count as a press
- `mck_io_num = I2S_PIN_NO_CHANGE`, so the microphone driver can't output a clock signal on **GPIO0**, which *is* the BOOT pin. That's a trap worth avoiding when the same pin is your talk button.
- a **silent-mic check**, so dead audio never gets sent to the cloud

![The OLED showing Ready! Press BOOT and speak](blog/images/oled-ready.jpg)
*Ready and waiting. (The photo was taken upside down; the OLED really is the right way up.)*

![The OLED cycling through Listening, Sending audio to server, and Sorry, try again (cloud)](blog/images/oled-voice-mode.gif)
*Voice mode working end to end: press BOOT → "Listening… Speak now" → "Sending audio to server" → "Sorry, try again". The pipeline was fine. The mic wasn't.*

#### Step 3: the static mystery

Every recording sounded like static. And yet, when I sent those recordings to Gemini…

**Gemini "heard" "stop" and "nod".** Nobody had said either.

![Serial Monitor: peak level 32767, then Gemini returns transcript stop, actions stop, reply Stopping now!](blog/images/gemini-heard-stop.png)
*The receipts. The recording is pure static (peak level maxed out at 32,767), and Gemini confidently replies `"transcript":"stop"`, `"Stopping now!"`. I said neither "stop" nor "nod".*

I tried the obvious things first: swapped the I2S channel, and took the mic **off the breadboard** onto its own jumper wires (breadboard strips can short a module's pin rows). Still static.

![The INMP441 held between fingers with female jumper wires pushed straight onto its pins; the labels SD, VDD and GND are visible](blog/images/mic-on-jumpers.jpg)
*Off the breadboard, jumpers straight onto the pins. You can read SD, VDD and GND on the board. Ruling things out one at a time.*

So I stopped guessing and **analysed the WAV in Python**:

- **99.9% of the energy was between 3 and 10 Hz.** That's far below hearing: breath and air-pressure changes, not sound.
- **5,198 samples were clipped**, maxed out by that rumble.
- My voice *was* there, about **9× above the noise** in the audible band, but buried under the low-frequency junk.

![Three waveform plots: the raw recording slamming into the clipping limit; the same clip with sub-120 Hz removed showing small speech bursts; a later recording that is completely flat](blog/images/mic-recordings-analysis.png)
*The whole story in three plots, made from the actual WAV files. Top: slow swings hit the clipping limit. Middle: filter them out and there's my voice, small but present. Bottom: a recording after the fix, from about 20 cm away, with nothing in it at all.*

#### Step 4: filtering it

I added a **DC blocker** and a **120 Hz Butterworth high-pass filter** to the ESP32 firmware, and verified the filter in simulation first. The clipping disappeared. 🎉

Then the next recordings came out completely flat: a noise floor, and **no speech energy at all**.

To be sure, I wrote a test sketch that measures only energy **above 300 Hz**, where speech lives. I played music at it and snapped my fingers next to it. Nothing.

#### Verdict

The mic was damaged by heat or flux during all that rework. It still reacted to **air pressure** (breath), but not to **sound**.

Ordered two replacements and a multimeter: **₹728**. With shipping, they'll arrive *after* my evaluation. Classic. Until then, the laptop mic stands in, and the firmware is ready for the new mic with the filter and silent-mic check already in.

#### Two lessons worth the ₹728

**1. A "peak level" number can fool you.** My first test showed a nice big peak when I talked… because **breath moves the number too**. Measure the frequency band you actually care about.

![Serial Monitor printing peak values: 127833 and 113122 when making noise, settling to about 4000 to 5000 in silence](blog/images/peak-test-fooled-me.png)
*"It works!", I said, looking at this. 127,833 when I made noise, about 4,000 in silence. It was mostly measuring my breath.*

**2. A cloud model will confidently hallucinate commands from noise.**

That second one matters. I asked Gemini to find robot commands in some audio, and it *really* wanted to help, so it found some. In silence. Imagine noise turning into "raise arm" while there's a coffee mug next to the robot.

So the scheduler got a rule whose only job is to **check that someone actually spoke before doing anything** (R2), and `clean()` filters everything any model says. A dead mic gave me the best evidence for why those rules exist.

#### Meanwhile: servos, and a 404

Same night, smaller wins:

- Built a little **power rail** (V, G, signal), fed by a **5 V USB phone charger** instead of the ESP32
- **Buzzing servos fixed**, with two fixes at once: the charger's ground is now tied to the ESP32's ground (without a shared ground the signal means nothing to the servo), and the arm rests at 15° instead of 0°, where it was pushing against its own end stop. Peace restored.
- Tested every movement straight from a browser: `http://<esp32-ip>/do?a=wave`

![A small perfboard power rail with header pins, servo wires plugged in, next to a tin of soldering flux](blog/images/servo-power-rail.jpg)
*The servo power rail: perfboard, header pins, and a USB cable sacrificed for the cause. The flux tin is a cameo.*

Under the hood, that URL goes `web.on("/do")` → `handleDo()` → `doAction("wave")`. The action names have to match **exactly** on the server and in the firmware, or nothing happens. (Ask me how I know.)

One more mini-mystery: `laptop_mic.py` kept getting **HTTP 404**, even though the ESP32 talked to the same server just fine.

![Terminal: laptop_mic.py prints good peak levels, then Server problem: HTTP Error 404: Not Found, four times](blog/images/laptop-mic-404.png)
*The mic was fine (peaks around 18,000). The audio just never reached my server.*

The script was sending to `127.0.0.1:8000`, and on my laptop something else (most likely WSL) was answering on that address. My real server was listening on the laptop's network IP, which is what the ESP32 used all along. Pointing the script at `192.168.1.4:8000` fixed it instantly.

→ [Post 6: Three tiers, one scheduler](#post-6)

[↑ Back to build log contents](#build-log)

---

<a id="post-6"></a>

### 6. Three tiers, one scheduler, and why "don't look left" is a trap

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

#### The rules (scheduler v1)

I kept the scheduler as plain hand-written rules in `scheduler.py`, with no network code, no model code and no I/O. That means I can unit-test it and put it on a slide. In priority order:

| Rule | When | What happens |
|---|---|---|
| **R1 Safety** | "stop", "halt", "wait", "freeze" or "enough" appears **anywhere** | `stop`, right now, at the edge. Even at low confidence. |
| **R2 No speech** | Empty transcript, or Whisper thinks nobody spoke | Do nothing. (Hello, Gemini-hearing-"stop"-in-noise.) |
| **R3 Edge** | The grammar understands **every** word, confidence ≥ 0.55, and there's no negation | Act at the edge. Fast. |
| **R4 Cloud** | Unknown words, negation, or low confidence | Ask Gemini |
| **R5 Offline** | None of the above, and no internet | Do nothing, and say so. Never guess. |

25 unit tests, all passing. I'm smugger about that than I should be.

#### How does "look to the left" become `look_left`?

The edge doesn't store fixed sentences. It has a small **keyword grammar**, a list of regular expressions. The `look_left` one is roughly:

```
(look | turn | face | go | head) + [to] + [the | your] + left
```

So "look left", "turn left", "look to the left" and "face your left" all match. Then comes the important bit: after removing the matched words, **every leftover word must be filler** ("please", "robot", "hey", "now"…).

- "please look left, robot" → leftovers are all filler → **understood**, the edge acts
- "look left quickly three times" → "three" and "times" aren't filler → **not understood**, so it goes to the cloud

That second check is what makes the scheduler work.

#### The trap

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

→ [Post 7: The edge wakes up](#post-7)

[↑ Back to build log contents](#build-log)

---

<a id="post-7"></a>

### 7. The edge wakes up: 0.5 seconds vs 10

*4 Dec 2026, evening*

Until tonight, the edge tier was code plus unit tests, but it had never run with the real model. Tonight it did.

#### What's Whisper, quickly

**Whisper** is OpenAI's speech-to-text model. It's **not** an LLM in the chatbot sense: it does exactly one job, turning audio into text. I'm running:

- `base.en`: about **74 million parameters**, English only (Gemini is in the hundreds of billions)
- through **faster-whisper**, a quicker engine for the same model
- in **int8**, with the weights squeezed to 8-bit so it's fast on a laptop CPU

So the edge tier is Whisper doing the listening plus my grammar doing the understanding.

#### Installing it (a tiny war)

`pip install faster-whisper` went fine. Then my first test crashed:

```
TypeError: open() got an unexpected keyword argument 'metadata_errors'
```

It turned out the newest version of the audio library (PyAV) doesn't get along with faster-whisper's WAV loader. Before panicking, I checked how my server feeds it audio: as a **numpy array**, not a file. That path never touches PyAV. Crisis cancelled. Sometimes the best fix is noticing you don't need one.

#### First real run

Server up, model loaded in 1.6 s, and `/health` finally said `"edge_ready": true`. Then I spoke to it:

| I said | Tier | Rule | Server time |
|---|---|---|---|
| "Look to the left." | **EDGE** | R3 confident | **741 ms** |
| "Dance for me" | **CLOUD** | R4 unknown words | 10,481 ms |
| "Stop." | **EDGE** | R1 safety | **523 ms** |

![ESP32 in hand, wired to an OLED that reads: Heard (laptop) "Dance for me"](blog/images/oled-dance-for-me.jpg)
*The OLED showing what it heard, and from where: `Heard (laptop) "Dance for me"`.*

The servo turned. The OLED showed which tier answered. I may have said "LET'S GO" out loud to an empty room.

**About half a second at the edge, ten seconds in the cloud.** And "stop" never left my laptop.

(The cloud *did* get "dance for me" right, though: it picked `wave`, which is the closest thing my robot has to dance moves.)

#### A nice accident

On one take, Whisper misheard "dance for me" as **"Thanks for me."** with low confidence (0.54). The scheduler saw both the low confidence and the unknown words, and sent it to the cloud. The cloud gets the **original audio**, not Whisper's transcript, so it heard me properly and came back with `wave, nod`.

That's the design working as intended: when the edge isn't sure, it doesn't guess, it escalates.

→ [Post 8: When the cloud says no](#post-8)

[↑ Back to build log contents](#build-log)

---

<a id="post-8"></a>

### 8. When the cloud says no: 504, 404, 503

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

#### "Is it my free quota?"

That was my first thought. It isn't. Running out of quota gives a different error: **429 RESOURCE_EXHAUSTED**. I haven't had one of those. A **503** means the model is overloaded for everyone. My requests were simply among the ones getting turned away.

Lesson: **read the actual error code** before blaming yourself. (Or Google. Read it before blaming anyone.)

#### The part I'm actually proud of

Every time the cloud failed, the robot **did nothing**. The OLED showed *"Cloud failed: say it simply"*, and the servos stayed put.

It didn't guess. It didn't half-do the command. And through all of it:

- "look left" kept working (edge)
- "stop" kept working (edge, R1)

In other words, the exact situation the project is about happened to me live on a Friday night. The cloud became slow and unreliable, and the parts that matter kept working because they never depended on it.

If anyone at my evaluation asks *"why not just send everything to the cloud?"*, I now have a log file to show them.

#### What's next (before Monday)

- [ ] **Retry and fall back** to a second cloud model when Google says 503 or 504, and log which model answered
- [ ] Record a proper dataset (simple / safety / complex / noise phrases) and run `evaluate.py` across all three modes: always-edge, always-cloud and adaptive
- [ ] Charts: latency by mode, accuracy by category, false actions on noise, stop latency
- [ ] A demo video: one edge command, one cloud command, and "stop"
- [x] Build the cardboard body (yes, really, cardboard)

#### And after Monday

- The **device tier**, once the new INMP441s arrive and I've learned to solder like a functioning adult
- **Scheduler v2**: replace the hand-written thresholds with a **contextual bandit** that learns from `decision_log.csv` which tier to pick

More soon. Probably at an unreasonable hour.

→ [Post 9: It has a body now](#post-9)

[↑ Back to build log contents](#build-log)

---

<a id="post-9"></a>

### 9. It has a body now (and it knows tricks)

*5 Dec 2026, well past midnight*

Until tonight, my "robot" was an ESP32, a breadboard and two servos lying on a desk. It worked, but nobody looks at a breadboard and says *aww*.

So: cardboard.

![The finished cardboard robot: a box body with a smaller box head on top, the OLED face showing what it heard](blog/images/robot-cardboard-body.jpg)

#### The raw material
One big shipping box. The face I used was **85 × 50 cm**, which is enough for about four robots. I drew everything with a pencil and a ruler, then cut out **15 pieces**:

| Part | Pieces | Size (cm) |
|---|---|---|
| Body top and bottom | 2 | 15 × 12 |
| Body front and back | 2 | 15 × 10 |
| Body sides | 2 | 11 × 10 |
| Head front, back, top, bottom | 4 | 7 × 5 |
| Head sides | 2 | 4 × 5 |
| Arm strips (glued double) | 2 | 7 × 1.5 |

#### Things I got wrong, in order
1. **Used the lid as the front.** Both are 15 cm wide, but the lid is 12 tall and the front is 10. Nothing lined up. Swapped them; everything lined up.
2. **"Why are the sides 11 and not 12?"** Because the box is 12 deep, but the front and back each eat about 0.5 cm of cardboard thickness. 0.5 + 11 + 0.5 = 12. Cardboard has thickness. Who knew. (Everyone. Everyone knew.)
3. **The arm was too long.** At 9 cm it would've hit the table every time it hung down. Trimmed it to 7.

#### Things that went right
- **Tracing beats measuring.** For the servo holes, I stood the servo on the cardboard and traced around its bottom. A perfect fit, first try. The only rule: the servo's shaft is at one *end*, not the middle, so the **shaft** goes over the centre mark, not the servo.
- **The face.** I'd planned a neat window cut out for the OLED glass. Instead I poked the header pins through a hole and mounted the screen on the *outside*, blue board and all. It looks like a little screen bolted onto a face, which honestly suits it.
- **Centre first, then horns.** Before fitting the horns, I sent `/do?a=center` so both servos sat at their middle positions, then pushed the horns on: forward for the head, down for the arm. That's the difference between "look left" looking left and looking at the ceiling.
- **A back door.** The back panel is taped on one side only, so it swings open like a door, with a notch at the bottom for the cables. Demo-day repairs take seconds, not surgery.

#### Then I taught it tricks
Here's my favourite design decision so far. The firmware already runs a **list** of actions in order:

```
/do?a=look_left,wave,look_right,wave,nod,center
```

So a "trick" doesn't need new firmware. It's just a sequence of moves the robot already knows, added to the **edge grammar**:

| Say | It does | Face says |
|---|---|---|
| "dance" | look left → wave → look right → wave → nod → centre | *Let's dance!* |
| "shake your head" | left → right → left → right → centre | *Nope!* |
| "celebrate" / "party" | arm up → nod → wave → arm down | *Woohoo!* |
| "spin your arm" / "do the windmill" | full arm swings ×3 | *Wheee!* |

Because they're in the grammar, the tricks run **at the edge**: instant, and they work with the Wi-Fi off. And because of rule R4, "**don't** dance" still goes to the cloud instead of making it dance. The negation check doesn't care how fun the command is.

One honest footnote: "nod" is currently a quick left-right wiggle of the head, because there's no tilt servo yet. A real nod needs a third servo on GPIO 27, which is already on the list.

Next: the boring-but-important part. A proper dataset and an evaluation of all three modes before Monday.

→ [Post 10: Better listening, and a camera](#post-10)

[↑ Back to build log contents](#build-log)

---

<a id="post-10"></a>

### 10. Better listening, and a camera

*6–7 Dec 2026*

This post covers the changes made the day before the review: the robot was renamed, hands-free listening was rebuilt, and the laptop webcam was added for face following, look-to-talk and imitation.

![Robin turning its head to follow a face](blog/images/robin-face-follow.gif)

#### Renamed to Robin
"Hello, Robo, dance." was ignored, because the name was only accepted at the start or end of a sentence, and "Hello" came first. Two changes:
- Greetings before the name ("hello", "hey", "okay") are skipped.
- A name that isn't an everyday word is accepted anywhere in the sentence. "Robot" is still only accepted at the start or end, so "the robot is cool" is not treated as a command.

The robot was then renamed **Robin**. Whisper heard it as "Robbie", "Robyn" and "robbing", so those are accepted as well.

#### Listening
Problems found while testing:
- Anything said while the server was working or the robot was talking was lost, because the microphone was paused.
- Quiet speech did not start a recording.
- A short pause split "Robin… dance" into two phrases.

Changes:
- The microphone runs on its own thread and never stops.
- Replies are spoken on a separate thread, so the robot listens while it talks. Anything heard while it is talking is ignored unless it is "stop", so it can be interrupted but does not react to its own voice.
- The speech threshold went from 250 to 150, and a phrase now ends after 800 ms of quiet instead of 600 ms.
- After the robot answers, the next phrase within 8 seconds does not need the name.

#### Vision
The laptop webcam stands in for an on-robot camera, the same way the laptop microphone stands in for the broken INMP441.

The first version used OpenCV's Haar cascades (Viola–Jones). Detection flickered and lost faces that were slightly turned. It was replaced with **YuNet**, a small neural face detector included with OpenCV (a 230 KB model, 30+ frames per second on the CPU). YuNet also returns the positions of the eyes and nose.

Three features use it:

| Feature | How it works |
|---|---|
| Look-to-talk | If the nose is centred between the eyes, the person is facing the camera. If a close face (within about 1.5 m) was facing it while a phrase was spoken, the phrase counts as addressed, without the name. |
| Face following | The nearest face's horizontal position is converted to a head angle and sent to a new ESP32 endpoint, `/track`. The laptop filters it (median of 5, 4° dead zone); the ESP32 moves the servo towards it in small steps so it glides. Tracking pauses during actions and for 5 s after "stop". |
| "Imitate me" | Copying a pose needs more than face detection, so a new scheduler rule, R4-cloud-vision, sends one camera frame and the request to Gemini. The answer goes through the same action whitelist as every other cloud answer, and "stop" is never sent to the cloud. |

The YuNet model file is in `server/models/`, and `python gaze.py` opens a camera test window.

#### Tests
84 scheduler tests now pass, including 6 for the vision rule. The cloud fallback tests are unchanged.

#### Limitations
- The camera is on the laptop, not the robot, so face following is only accurate when the laptop sits directly behind the robot.
- Imitation is from a single frame, not continuous. Continuous imitation needs a pose-keypoint model (MediaPipe or YOLO-pose) and is planned.
- Look-to-talk can be triggered by people who look at the robot while talking to each other.

[↑ Back to build log contents](#build-log)
