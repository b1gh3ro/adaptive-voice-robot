# Adaptive Edge-Cloud Voice Robot: MVP

> 📝 **Build log:** the full story of building this, mistakes included, is in [`blog/`](blog/README.md).

Speak a command and the **scheduler** decides which tier handles it. Simple, clear commands run on the laptop (**edge**, fast, works offline). Anything unclear goes to **Gemini** (**cloud**). **"Stop" is always handled locally and never waits for the network.**

```
laptop mic / INMP441 ──audio──▶ server.py ──▶ EDGE: faster-whisper + keyword grammar
                                   │                 │
                                   │       scheduler (scheduler.py) decides
                                   │                 │ unclear / unknown words
                                   │                 ▼
                                   │          CLOUD: Gemini
                                   ▼
                     ESP32 /do ──▶ servos + OLED (shows the tier used)
```

| Tier | Where | Status |
|---|---|---|
| Device | ESP32 keyword model | **Planned.** Needs the replacement INMP441 |
| Edge | Laptop CPU, faster-whisper `base.en` + grammar | **Working** |
| Cloud | Gemini 2.5 Flash, thinking off | **Working** |

## Scheduler rules (v1)

| Rule | When | Decision |
|---|---|---|
| R1 Safety | "stop / halt / wait / freeze" heard anywhere | `stop` at the edge, immediately, even at low confidence |
| R2 No speech | Empty transcript or Whisper no-speech probability > 0.6 | Do nothing (stops the cloud hallucinating commands from noise) |
| R3 Edge | Every word understood by the grammar **and** confidence ≥ 0.55 **and** no negation | Act at the edge |
| R4 Cloud | Unknown words, negation ("don't wave"), or low confidence | Send to Gemini |
| R5 Offline | Network down and R3 did not apply | Do nothing and say so (never guess) |

The rules are in `server/scheduler.py`, and `server/test_scheduler.py` tests them: `python test_scheduler.py`.

## Run it (Windows PowerShell)

```powershell
cd server
pip install -r requirements.txt          # first time: adds faster-whisper (~1-2 min)
$env:GEMINI_API_KEY="your_key"
python -m uvicorn server:app --host 0.0.0.0 --port 8000
```
The first start downloads the Whisper model (~140 MB, once). Wait for `[edge] faster-whisper 'base.en' loaded`.
Check it at `http://192.168.1.4:8000/health`, which should show `"edge_ready": true`.

In a second terminal:
```powershell
python laptop_mic.py --esp 192.168.1.25                 # adaptive (default)
python laptop_mic.py --esp 192.168.1.25 --mode cloud    # show the old always-cloud baseline
```
The terminal and the OLED both show which tier handled each command, with its latency.

**Options:** `$env:MODE="cloud"` changes the default mode, `$env:WHISPER_MODEL="tiny.en"` makes the edge faster but less accurate, and `$env:MOCK="1"` fakes the cloud.

## Evaluation (the results table for the report)

```powershell
python record_dataset.py            # record 19 phrases x 2 takes with the laptop mic (~10 min)
python evaluate.py                  # every clip through always-cloud, always-edge and adaptive
```
This produces `results/summary.md` (accuracy, false actions on noise, stop latency, average/median/p95 latency, % cloud calls) and `results/eval_runs.csv` (every request).
The phrase categories are **simple** (the edge should handle them), **safety** (stop), **complex** (needs the cloud) and **noise** (the robot must do nothing).
Free Gemini keys are rate-limited, so the script pauses 6 s after each cloud call. If you see errors, use `--delay 10`.
**Optional offline test:** turn off the laptop's internet, keeping the router for the ESP32, and run `python evaluate.py --modes adaptive`. Simple commands and stop still work.

Every live request is also logged in `server/decision_log.csv`.

## Wiring

| From | To | Notes |
|---|---|---|
| INMP441 VDD / GND / L/R | 3V3 / GND / GND | 3.3 V only |
| INMP441 WS / SCK / SD | GPIO 25 / 26 / 33 | |
| OLED VCC / GND / SDA / SCL | 3V3 / GND / 21 / 22 | |
| Servo yellow (signal) | GPIO 18 (head pan), GPIO 19 (arm) | |
| Servo red / brown | 5 V USB charger red / black | **Not** from the ESP32 |
| Charger black (GND) | ESP32 GND | **Common ground is required** |
| 1000 µF capacitor | across 5 V and GND | stripe (−) to GND |

For the XL4015 (later, needed for more servos), set its output to 5.0 V with a multimeter **before** connecting any servo.

## Firmware

`firmware/voice_node/voice_node.ino`: copy `secrets.example.h` to `secrets.h` in the same folder and fill in the Wi-Fi name, password and `SERVER_BASE` (`secrets.h` is git-ignored). Then upload with the board set to "ESP32 Dev Module".
- **`/do?a=look_left,wave&t=<text>&k=<tier info>`** runs actions (used by laptop_mic.py, and handy for testing from a browser).
- **BOOT button** records from the INMP441 (once the replacement mic is fitted).
- **Text mode:** type a command in the Serial Monitor.

## Known limitations (say these honestly)
- The device tier is not built yet. The first INMP441 was damaged during soldering, and a replacement is ordered.
- Scheduler v1 is hand-written rules. v2 (contextual bandit) will learn the thresholds from `decision_log.csv`.
- The grammar is English-only, so Hindi or Telugu commands always go to the cloud.
