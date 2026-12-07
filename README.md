# Self-Improving Low-Cost Quadruped Robot with Reinforcement-Learned Locomotion and Adaptive Edge–Cloud Voice Intelligence

A low-cost 8-DOF quadruped (ESP32, hobby servos) that walks with reinforcement-learned gaits, understands speech and improves from its own experience. **Phase 1, built and in this repository:** the voice intelligence, a scheduler that decides for every spoken command whether it runs on the microcontroller, a local edge server or the cloud, and guarantees that "stop" never waits for the network. The quadruped platform is in fabrication; locomotion, memory and self-improvement are the next phases.

Final-year major project, B.E. Computer Science & Engineering (Honors), University College of Engineering, Osmania University. Author: **Mohammed Saad**.

<p align="center">
  <img src="blog/images/robin-face-follow.gif" height="380" alt="Robin turning its head to follow a face">
  <img src="blog/images/robin-current.jpg" height="380" alt="The robot: cardboard body, head with an animated OLED face, two arms">
</p>
<p align="center"><a href="blog/videos/robin-face-follow.mp4">Full video (with sound)</a></p>

**Jump to:** 🎬 [**Demo guide**](DEMO.md) · [The problem](#the-problem) · [Results so far](#results-so-far) · [What I built](#what-i-built) · [Run it](#run-it-windows-powershell) · [Hardware](#hardware) · [**Technical write-up**](#build-log)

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

## Technical write-up

*Mohammed Saad, final-year B.E. CSE (Honors), UCE Osmania University*

Development record for **Self-Improving Low-Cost Quadruped Robot with Reinforcement-Learned Locomotion and Adaptive Edge–Cloud Voice Intelligence**. These posts cover Phase 1, the voice intelligence: a desk robot (ESP32, servos, OLED) controlled by voice, where a scheduler decides for each command whether it is handled on the device, on an edge computer or in the cloud, and "stop" is always handled locally.

**Posts**

1. [Problem and project choice](#post-1)
2. [Always-cloud baseline](#post-2)
3. [Related work and gap](#post-3)
4. [Hardware](#post-4)
5. [Microphone failure and the noise-hallucination finding](#post-5)
6. [Scheduler design](#post-6)
7. [Edge tier: first results](#post-7)
8. [Cloud failures and fallback](#post-8)
9. [Body and routines](#post-9)
10. [Listening and vision](#post-10)

---

<a id="post-1"></a>

### 1. Problem and project choice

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

→ [Post 2: Always-cloud baseline](#post-2)

[↑ Back to contents](#build-log)

---

<a id="post-2"></a>

### 2. Always-cloud baseline

**Setup.** ESP32 web server driving two servos (head pan, arm) and an OLED; a FastAPI server forwards audio to Gemini 2.5 Flash, which returns JSON (`transcript`, `actions`, `reply`). Actions are restricted to 8 names (`stop`, `center`, `look_left`, `look_right`, `raise_arm`, `lower_arm`, `wave`, `nod`); `clean()` discards anything else.

**Integration issues resolved:**
- PowerShell environment syntax (`$env:MOCK="1"`, not `MOCK=1`); environment variables are per terminal.
- The server must run in Windows, not WSL, to be reachable from the ESP32; on this laptop `127.0.0.1:8000` is answered by another service, so the LAN IP is used.
- A floating BOOT button triggered recordings in a loop (fixed later with debouncing).
- Laptop-microphone and serial text modes were added as alternative inputs.

![Silent recordings sent to the cloud in a loop](blog/images/silent-audio-loop.png)

**Latency.** First end-to-end command: ~7,000 ms. Disabling Gemini's thinking and making the server non-blocking reduced it to ~1,800 ms.

![Heard 'wave your hand', 7065 ms](blog/images/first-success-7-seconds.png)
![After the fixes: 1781 ms and 1714 ms](blog/images/after-fix-1-8-seconds.png)

**Day log (`latency_log.csv`, 240 requests):** 194 failed because the API key was not set, 3 returned 503, 2 had no network, 41 succeeded. Successful requests: median 3.4 s, worst 45.6 s.

→ [Post 3: Related work](#post-3)

[↑ Back to contents](#build-log)

---

<a id="post-3"></a>

### 3. Related work and gap

| Work | What it does | Difference |
|---|---|---|
| DDNN (ICDCS 2017) | Splits a network across device, edge and cloud with early exit | Image classification, not voice-controlled robots |
| ASTA (arXiv 2512.12769) | Voice control from a Jetson; routes only the LLM step between edge and cloud based on CPU load, temperature and latency | Two tiers, decision on device health, no microcontroller, no safety rule |
| Willow | Open-source ESP32 voice assistant | User selects local or cloud manually |

**Gap:** automatic selection across three tiers, including a microcontroller, decided by the content of the command, with a safety guarantee.

**Feasibility:** a small keyword model on an ESP32 is estimated at 90–150 ms (not yet measured) against ~1,800 ms for the cloud. Whisper `base.en` runs on the laptop CPU in ~0.5 s (post 7).

**Milestones:** (1) always-cloud control, done; (2) edge tier and rule-based scheduler, done; (3) evaluation against baselines, in progress; (4) device tier, planned; (5) learned scheduler (contextual bandit), planned.

→ [Post 4: Hardware](#post-4)

[↑ Back to contents](#build-log)

---

<a id="post-4"></a>

### 4. Hardware

**Components.** The first online order (₹3,062) covered the core parts. Missing items were bought locally at Gujarati Galli, Koti (Hyderabad).

| Component | Source | Purpose |
|---|---|---|
| ESP32 DevKit, 2× ESP32-C3 | online order | Main controller (C3 boards unused) |
| 8× MG90S servos | online order | Head and arms; legs later |
| SSD1306 OLED 128×64 | online order | Face and status display |
| 2× INMP441 microphones | online order | On-robot audio (I2S) |
| XL4015 buck converter | online order | 5 V servo supply |
| PAM8403 amplifiers | online order | Audio output (unused) |
| Soldering iron, solder, flux, heat shrink, berg strips, jumper wires | online order | Assembly |
| INMP441 microphone | Koti | Extra microphone |
| Female-to-female jumper wires | Koti | Module connections off the breadboard |
| DC adapter (unlabelled) and panel-mount DC jack | Koti | Power input for the buck converter |

Not bought: ESP32-S3 (the plain ESP32 is sufficient), a camera and a speaker (out of scope at the time).

![Online order summary](blog/images/parts-order-summary.png)

<p>
<img src="blog/images/koti-inmp441-packet.jpg" width="49%" alt="INMP441 microphone in its packet">
<img src="blog/images/koti-haul.jpg" width="49%" alt="DC adapter, INMP441 and jumper wires bought in Koti">
</p>

**Power:** adapter → XL4015 buck converter → 5 V servo rail. Servos are not powered from the ESP32, and the servo ground is shared with the ESP32 ground so the PWM signal has a common reference. The XL4015 stays unused until it can be set to 5.0 V with a multimeter; a 5 V USB charger supplies the rail meanwhile.

**Design:** a desk robot with a pan servo for the head, servo-driven arms, and an OLED face.

**Microphone:** the INMP441 header pins were soldered using a breadboard as a jig. One joint spilled solder onto the ground ring and needed rework with desoldering wick, which later damaged the microphone (post 5).

![INMP441 before and after soldering](blog/images/solder-blob.jpg)

→ [Post 5: Microphone failure](#post-5)

[↑ Back to contents](#build-log)

---

<a id="post-5"></a>

### 5. Microphone failure and the noise-hallucination finding

**Wiring:** VDD→3V3, GND→GND, L/R→GND (left channel), WS→GPIO25, SCK→GPIO26, SD→GPIO33.

**Firmware changes for voice mode:**
- 80 ms button debounce.
- `mck_io_num = I2S_PIN_NO_CHANGE`, so the I2S driver does not drive a clock on GPIO0 (the BOOT/talk button).
- A silent-microphone check, so dead audio is never sent to the server.
- Without a multimeter, `short_check.ino` uses the ESP32's internal pull-ups to test for shorts.

**Diagnosis.** Recordings sounded like static. Analysis of the WAV files:
- 99.9% of the energy was at 3–10 Hz (breath and air pressure, not sound).
- 5,198 samples were clipped.
- Speech was present at ~9× the noise in the audible band.

![Raw recording clipping; filtered recording with speech; later recording with no signal](blog/images/mic-recordings-analysis.png)

A DC blocker and a 2nd-order Butterworth 120 Hz high-pass filter were added to the firmware, which removed the clipping. Subsequent recordings had no speech energy, and a >300 Hz energy test showed no response to music or finger snaps. **Conclusion:** the MEMS element was damaged by heat or flux during rework. Replacements are on order; the laptop microphone is used meanwhile.

**Finding.** Given pure noise from the faulty microphone, Gemini returned the commands "stop" and "nod", which nobody said.

![Gemini returning transcript "stop" for static](blog/images/gemini-heard-stop.png)

This motivates rule R2 (no action without detected speech) and filtering all model output through `clean()`. A second lesson: peak level alone is misleading, because breath raises it; measure energy in the speech band.

**Servo power:** a separate rail fed by a 5 V charger with a shared ground and a 1000 µF capacitor. The arm rest angle was moved from 0° to 15° to stop the servo stalling against its end stop.

![Servo power rail](blog/images/servo-power-rail.jpg)

→ [Post 6: Scheduler design](#post-6)

[↑ Back to contents](#build-log)

---

<a id="post-6"></a>

### 6. Scheduler design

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

→ [Post 7: Edge tier results](#post-7)

[↑ Back to contents](#build-log)

---

<a id="post-7"></a>

### 7. Edge tier: first results

**Model:** Whisper `base.en` (~74 M parameters, English) via faster-whisper (CTranslate2), int8 on the laptop CPU. Load time 1.6 s.

A PyAV incompatibility in faster-whisper's WAV loader did not affect the server, which passes audio as a NumPy array.

| Command | Tier | Rule | Server time |
|---|---|---|---|
| "Look to the left." | Edge | R3 | 741 ms |
| "Dance for me" | Cloud | R4 unknown words | 10,481 ms |
| "Stop." | Edge | R1 | 523 ms |

![OLED showing Heard (laptop) "Dance for me"](blog/images/oled-dance-for-me.jpg)

**Escalation example:** "dance for me" was once transcribed as "Thanks for me." (confidence 0.54). The scheduler escalated it; the cloud receives the original audio, not the transcript, and returned `wave, nod`.

→ [Post 8: Cloud failures](#post-8)

[↑ Back to contents](#build-log)

---

<a id="post-8"></a>

### 8. Cloud failures and fallback

From `decision_log.csv`, 4 Dec, 21:36–21:44:

| Time | Model | Result |
|---|---|---|
| 21:36 | Gemini 2.5 Flash | OK (7.9 s) |
| 21:36–21:39 | same | 504 DEADLINE_EXCEEDED ×3 |
| 21:41–21:43 | Flash-Lite | 404 (retired for new users) |
| 21:44 | suggested replacement | 503, OK (5.5 s), 503 |

503 means the service is overloaded; quota exhaustion is 429. On every failure the robot took no action and displayed "Cloud failed: say it simply", while edge commands and "stop" continued to work.

**Fallback added:** `ask_cloud()` tries a second model on 503/504/429/404 and stops immediately on 400/401/403. The answering model is logged.

→ [Post 9: Body and routines](#post-9)

[↑ Back to contents](#build-log)

---

<a id="post-9"></a>

### 9. Body and routines

**Body:** 15 cardboard pieces (body 15 × 12 × 10 cm, head 7 × 5 × 4 cm), OLED mounted on the face, back panel hinged for access. Servos are centred (`/do?a=center`) before the horns are fitted.

![The cardboard robot](blog/images/robot-cardboard-body.jpg)

**Routines.** The firmware executes a comma-separated action list in order (`/do?a=look_left,wave,...`), so routines are defined in the edge grammar without firmware changes:

| Command | Sequence |
|---|---|
| "dance" | look left → wave → look right → wave → nod → centre |
| "shake your head" | left → right → left → right → centre |
| "celebrate" / "party" | arm up → nod → wave → arm down |
| "spin your arm" | alternating arm swings |

Routines run at the edge and work offline; negated forms ("don't dance") still go to the cloud. "nod" is a pan wiggle until a tilt servo is added.

→ [Post 10: Listening and vision](#post-10)

[↑ Back to contents](#build-log)

---

<a id="post-10"></a>

### 10. Listening and vision

**Wake word.** The robot was renamed Robin. Greetings before the name are skipped, and names that are not everyday words are accepted anywhere in the sentence; "robot" is accepted only at the start or end. Common mishearings ("Robbie", "Robyn") are accepted.

**Listening:**
- Audio capture runs on its own thread and never pauses.
- Replies are spoken on a separate thread; while the robot is talking only "stop" is accepted.
- Threshold max(150, 3 × background); a phrase ends after 800 ms of quiet.
- For 8 s after a reply, the name is not required.

**Vision** (laptop webcam; on-robot camera planned). Face detection uses YuNet, OpenCV's CNN face detector (230 KB model, 30+ fps on CPU), which replaced Haar cascades because they flickered on turned faces.

![Robin following a face](blog/images/robin-face-follow.gif)

| Feature | Method |
|---|---|
| Look-to-talk | Nose centred between the eyes = facing the camera; a close face (≲1.5 m) facing it during a phrase counts as addressed |
| Face following | Face position → head angle (median of 5, 4° dead zone) → ESP32 `/track`; the firmware eases the servo; paused during actions and for 5 s after "stop" |
| Imitation | Rule R4-cloud-vision sends one frame and the request to Gemini; output filtered by `clean()`; "stop" never sent to the cloud |

**Tests:** 84 scheduler tests (6 for vision), all passing.

**Limitations:** the camera is not on the robot, so following is accurate only with the laptop directly behind it; imitation uses a single frame; look-to-talk can be triggered by people looking at the robot while talking to each other.

[↑ Back to contents](#build-log)
