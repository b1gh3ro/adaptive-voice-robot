# Adaptive Edge-Cloud Voice Control for Low-Cost Robots

**A scheduler that decides, for every spoken command, whether it runs on the microcontroller, a local edge server or the cloud, and guarantees that "stop" never waits for the network.**

Final-year major project, B.E. Computer Science & Engineering (Honors), University College of Engineering, Osmania University. Author: **Mohammed Saad**.

![ESP32 wired to an OLED that shows: Heard (laptop) "Dance for me"](blog/images/oled-dance-for-me.jpg)

📝 **Build log:** how this was built, including everything that broke, is in [`blog/`](blog/README.md).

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
| R1 Safety | "stop / halt / wait / freeze" anywhere | `stop` locally, immediately, even at low confidence |
| R2 No speech | Empty transcript or high no-speech probability | Do nothing (blocks hallucinated commands) |
| R3 Edge | Grammar covers every word, confidence ≥ 0.55, no negation | Act at the edge |
| R4 Cloud | Unknown words, negation, or low confidence | Escalate to the cloud |
| R5 Offline | Network down and R3 doesn't apply | Do nothing and say so. Never guess. |

**How this differs from related work:** DDNN (ICDCS 2017) does device/edge/cloud early exit for image classification. ASTA (arXiv 2512.12769) routes speech between **two** tiers. Willow leaves the local/cloud choice to the user. This project combines **automatic three-tier selection**, a **microcontroller tier** and a **safety guarantee** in the scheduling policy.

## Results so far

Live measurements from `server/decision_log.csv` (laptop i9, faster-whisper `base.en` int8):

| Command | Tier chosen | Rule | Server latency |
|---|---|---|---|
| "Stop." | Edge | R1 safety | **523 ms** |
| "Look to the left." | Edge | R3 confident | **741 ms** |
| "Dance for me" | Cloud | R4 unknown words | 7.9–10.5 s |

- **Graceful degradation:** during a cloud outage (Gemini returning 503/504), edge commands and "stop" kept working, and cloud-bound commands safely did nothing instead of guessing.
- **Safety finding:** on audio from a faulty microphone (pure noise), the cloud model "transcribed" the commands **"stop"** and **"nod"**, which nobody said. Rule R2 and output whitelisting exist because of this.
- **Naive-baseline failure:** an always-edge keyword matcher executes `look_left` for "**do not** look left". The adaptive scheduler detects the negation and escalates.

A full evaluation (accuracy per command category, false actions on noise, latency distributions) against **always-edge** and **always-cloud** baselines is in progress with `server/evaluate.py`.

## What I built

| Area | Work |
|---|---|
| **Embedded firmware** (C++, ESP32) | I2S microphone capture, HTTP client/server, servo control, OLED UI, button debouncing, GPIO0 clock-conflict fix |
| **Signal processing** | Diagnosed a failed MEMS mic from spectra (99.9% of energy at 3–10 Hz, 5,198 clipped samples); implemented a DC blocker and a 2nd-order Butterworth 120 Hz high-pass on the MCU |
| **Edge inference** | faster-whisper (CTranslate2, int8) on CPU; confidence from token log-probabilities |
| **Cloud integration** | Gemini with structured JSON output, thinking disabled (about 4× lower latency), timeouts and failure handling |
| **Scheduling policy** | Rule-based tier selection with a hard safety guarantee; pure-function design, 25 unit tests |
| **Backend** | Async FastAPI service, per-request decision logging for evaluation |
| **Hardware** | Separate servo power rail with shared ground and bulk capacitance; an ESP32 used as a short-circuit tester when no multimeter was available |

## Status and roadmap

| Tier | Implementation | Status |
|---|---|---|
| Device | ESP32 on-device keyword spotting | Planned (replacement microphone on order) |
| Edge | faster-whisper `base.en` + keyword grammar | ✅ Working |
| Cloud | Gemini via `google-genai` | ✅ Working |

**Next:** a full three-baseline evaluation; the device tier; **scheduler v2**, a contextual bandit that learns tier selection from the decision logs.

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
python laptop_mic.py --esp <esp32-ip>                 # adaptive (default)
python laptop_mic.py --esp <esp32-ip> --mode cloud    # always-cloud baseline
```

**Options:** `$env:MODE="adaptive|edge|cloud"`, `$env:GEMINI_MODEL=...`, `$env:CLOUD_TIMEOUT_S=10`, `$env:WHISPER_MODEL="tiny.en"`, `$env:MOCK="1"` (fakes the cloud, no key needed).

**Tests:** `python test_scheduler.py`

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
| Servo signal | GPIO 18 (head pan), GPIO 19 (arm) | |
| Servo + / − | separate 5 V supply | **not** from the ESP32 |
| Supply GND | ESP32 GND | common ground is required |
| 1000 µF capacitor | across servo 5 V and GND | |

**Firmware:** copy `firmware/voice_node/secrets.example.h` to `secrets.h` (git-ignored), fill in the Wi-Fi details and the server URL, then upload with the board set to "ESP32 Dev Module". Endpoint: `/do?a=look_left,wave` runs actions directly. Body build guide: [`BUILD_BODY.md`](BUILD_BODY.md).

## Known limitations
- The device tier is not implemented yet.
- Scheduler v1 thresholds are hand-tuned.
- The keyword grammar is English-only, so other languages always go to the cloud.
