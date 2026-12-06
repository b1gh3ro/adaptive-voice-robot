"""
Adaptive edge-cloud server (MVP).

Every voice command goes through the scheduler (scheduler.py), which picks a tier:
    edge  : faster-whisper on this laptop + keyword grammar  (fast, offline)
    cloud : Gemini                                            (slow, flexible)
"stop" is always handled at the edge, without waiting for the network.

Modes (set MODE, or send header X-Mode per request - used by evaluate.py):
    adaptive : the scheduler decides          (default - our contribution)
    edge     : always edge   (baseline)
    cloud    : always cloud  (baseline - the old prototype)

Run (Windows PowerShell):
    pip install -r requirements.txt
    $env:GEMINI_API_KEY="your_key"
    python -m uvicorn server:app --host 0.0.0.0 --port 8000

Options:
    $env:MODE="cloud"                    # change the default mode
    $env:GEMINI_MODEL="gemini-2.5-flash" # primary cloud model
    $env:GEMINI_FALLBACK="a,b"           # models tried next if the primary is overloaded (503/504/429/404)
    $env:CLOUD_TIMEOUT_S="10"            # per-model timeout
    $env:WHISPER_MODEL="tiny.en"         # faster, less accurate (default base.en)
    $env:MOCK="1"                        # fake cloud answers, no API key needed

Every request is logged to decision_log.csv (tier, rule, latencies, confidence, cloud model).
"""

import asyncio
import csv
import json
import math
import os
import socket
import time
from datetime import datetime
from pathlib import Path

import numpy as np
from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse

from client_common import wav_bytes
from scheduler import ALLOWED_ACTIONS, TRICKS, clean, decide_after_edge, is_stop, split_wake

MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
FALLBACK = os.environ.get("GEMINI_FALLBACK", "gemini-2.5-flash,gemini-3.5-flash-lite")
CLOUD_MODELS = list(dict.fromkeys([MODEL] + [m.strip() for m in FALLBACK.split(",") if m.strip()]))
MOCK = os.environ.get("MOCK", "0") == "1"
DEFAULT_MODE = os.environ.get("MODE", "adaptive")
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "base.en")
CLOUD_TIMEOUT_S = float(os.environ.get("CLOUD_TIMEOUT_S", "10"))
MODES = ("adaptive", "edge", "cloud")

HERE = Path(__file__).parent
LOG_FILE = HERE / "decision_log.csv"
AUDIO_DIR = HERE / "recordings"

_ROUTINES = "\n".join(f"   - {name}: {actions}" for name, _, actions, _ in TRICKS)

PROMPT = f"""You are Robin, a small, friendly desk robot with a cardboard body, built as a
university engineering project. You receive voice commands and decide what your body does.

YOUR BODY
- A head that turns left and right, TWO arms, and a small screen face.
  raise_arm / lower_arm / wave move your RIGHT arm (your default arm); raise_left_arm /
  lower_left_arm move your LEFT arm; raise_arms / lower_arms / wave_both move both.
  Big happy moments suit both arms ("hooray!" -> raise_arms).
- You cannot walk, jump, grab things, see, or speak aloud. "nod" is a quick head wiggle.

ACTIONS - use ONLY these, in order, at most 8:
   {", ".join(ALLOWED_ACTIONS)}
Routines you already know (reuse them when they fit):
{_ROUTINES}

Listen to the audio clip and return:
1. "transcript": exactly what was said. Speakers may use English, Hindi, Telugu or a mix
   (Hinglish); write it in Latin letters.
2. "actions":
   - Act when someone is clearly giving YOU a command or request, or talking TO you about
     how they feel. People talking to each other, background conversation, TV, or remarks
     not meant for you -> []. If unsure -> []. Never invent actions; doing nothing is safe.
   - You have a warm personality: reciprocate feelings shared with you.
     Happy / excited / having fun -> the "share joy" routine ("Yay! Me too!");
     sad / tired / upset -> the "comfort" routine and kind words;
     bored -> dance; thanks / compliments / "I love you" -> the "say thanks" routine.
   - Any stop / halt / wait / enough / freeze, Hindi "ruko" / "bas karo", Telugu "aagu" / "aapu"
     -> ["stop"] and nothing else.
   - Negation ("don't wave") means do NOT do it: usually [].
   - Map meaning, not words: hello / bye / greet someone -> wave; yes / agree -> nod;
     no / disagree -> the "shake head (no)" routine; "what's on your left" -> look_left.
   - Things your body can't do (walk, fetch, jump) -> [] and say so kindly in the reply.
   - Only noise or silence -> transcript "" and [].
3. "reply": what your screen shows - short, friendly English, at most 40 characters.

Examples:
   "say goodbye"                                -> ["wave"], "Bye bye!"
   "haath hilao"                                -> ["wave"], "Hello!"
   "ruko!"                                      -> ["stop"], "Stopped."
   "can you walk to the door?"                  -> [], "I can't walk yet!"
   "aaj main bahut khush hoon" (I'm very happy) -> ["wave", "nod", "raise_arm", "lower_arm"], "Yay! Me too!"
   "this exam is stressing me out"              -> ["nod", "center"], "You've got this!"
   "happy monday, did you finish the report?"   -> [], ""   (people chatting)

Answer with JSON only, in this exact shape:
{{"transcript": "...", "actions": ["..."], "reply": "..."}}"""

# Edge hint: biases Whisper toward the robot's vocabulary. Tested on real recordings:
# "Use your arm" -> "Raise your arm", "Live" -> "Wave", "Don't" -> "Dance"; silence stays silent.
WHISPER_HINT = os.environ.get("WHISPER_HINT", "Robin, look left. Look right. Wave your hand. Nod. "
                              "Raise your arm. Lower your arm. Stop. Dance for me. Shake your head.")

app = FastAPI(title="Voice robot - adaptive edge/cloud")

# ---------------------------------------------------------------- edge tier
_whisper = None
_whisper_error = ""


def load_whisper():
    global _whisper, _whisper_error
    if _whisper is not None or _whisper_error:
        return _whisper
    try:
        from faster_whisper import WhisperModel
        t0 = time.perf_counter()
        _whisper = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
        print(f"[edge] faster-whisper '{WHISPER_MODEL}' loaded in {time.perf_counter() - t0:.1f} s")
    except Exception as e:
        _whisper_error = f"{type(e).__name__}: {e}"
        print("[edge] faster-whisper NOT available - edge tier disabled:", _whisper_error)
    return _whisper


def edge_transcribe(pcm: bytes, sample_rate: int):
    """Returns (transcript, confidence 0-1, no_speech_prob 0-1)."""
    model = load_whisper()
    if model is None:
        raise RuntimeError("edge tier unavailable: " + _whisper_error)
    audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    if sample_rate != 16000:   # simple resample; the ESP32 and laptop both send 16 kHz
        n = int(len(audio) * 16000 / sample_rate)
        audio = np.interp(np.linspace(0, len(audio), n, endpoint=False),
                          np.arange(len(audio)), audio).astype(np.float32)
    segments, _info = model.transcribe(
        audio, language="en", beam_size=1, without_timestamps=True,
        condition_on_previous_text=False, initial_prompt=WHISPER_HINT or None,
    )
    segments = list(segments)
    if not segments:
        return "", 0.0, 1.0
    text = " ".join(s.text.strip() for s in segments).strip()
    conf = math.exp(sum(s.avg_logprob for s in segments) / len(segments))
    no_speech = sum(s.no_speech_prob for s in segments) / len(segments)
    return text, conf, no_speech


# --------------------------------------------------------------- cloud tier
_client = None
_net = {"up": True, "checked": 0.0}


def get_client():
    global _client
    if _client is None:
        from google import genai  # imported lazily so MOCK mode needs no key
        from google.genai import types
        _client = genai.Client(http_options=types.HttpOptions(timeout=int(CLOUD_TIMEOUT_S * 1000)))
    return _client


def network_up() -> bool:
    """Cheap check (cached 10 s): can we reach Google's API host?"""
    if MOCK:
        return True
    if time.time() - _net["checked"] < 10:
        return _net["up"]
    try:
        socket.create_connection(("generativelanguage.googleapis.com", 443), timeout=1.0).close()
        _net["up"] = True
    except OSError:
        _net["up"] = False
    _net["checked"] = time.time()
    return _net["up"]


def gen_config(model: str):
    from google.genai import types
    cfg = dict(response_mime_type="application/json", temperature=0)
    if "2.5" in model:   # thinking off: ~2-5x faster for this short task
        cfg["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
    return types.GenerateContentConfig(**cfg)


def _worth_trying_next_model(e: Exception) -> bool:
    """Overloaded (503), timed out (504), rate-limited (429) or retired (404) -> try the next model.
    Bad request or bad key (400/401/403) would fail the same way on every model."""
    return getattr(e, "code", None) not in (400, 401, 403)


def ask_cloud(contents) -> tuple:
    """Try each model in CLOUD_MODELS in order. Returns (parsed JSON, model that answered)."""
    errors = []
    for model in CLOUD_MODELS:
        try:
            response = get_client().models.generate_content(model=model, contents=contents,
                                                            config=gen_config(model))
            return json.loads(response.text), model
        except Exception as e:
            errors.append(f"{model}: {type(e).__name__}: {e}"[:160])
            print("[cloud]", errors[-1])
            if not _worth_trying_next_model(e):
                break
    raise RuntimeError(" | ".join(errors))


VISION_PROMPT = PROMPT.replace("grab things, see, or speak", "grab things, or speak").replace(
    "Listen to the audio clip and return:",
    """You can SEE: the image is what your camera sees right now; the person in it is facing you.
The command they said is given below the image (already transcribed).

IMITATION ("imitate me", "copy me", "mirror me", "do what I do"): copy their pose like a mirror.
Your camera image is not flipped, so things on the IMAGE's LEFT side are on YOUR left:
   - an arm raised on the image's LEFT side   -> raise_left_arm
   - an arm raised on the image's RIGHT side  -> raise_arm
   - both arms up                             -> raise_arms
   - arms down                                -> lower_arms
   - waving hand: wave (image right) or wave_both
   - head turned towards the image's LEFT     -> look_left; towards the RIGHT -> look_right;
     facing you -> center
   - Copy only what you clearly see. Unclear pose -> [] and reply "Strike a pose!"
OTHER QUESTIONS ("what am I holding?", "what do you see?"): answer in the reply (max 40
characters), with a fitting action if one suits (e.g. nod).

Return:""")


def cloud_vision(jpeg: bytes, text: str) -> tuple:
    """A camera frame + the spoken request -> (result dict, model name)."""
    if MOCK:
        time.sleep(1.5)
        return {"transcript": text, "actions": ["raise_arm"], "reply": "(mock) Like this?"}, "mock"
    from google.genai import types
    return ask_cloud([VISION_PROMPT, types.Part.from_bytes(data=jpeg, mime_type="image/jpeg"),
                      f"Command: {text}"])


def cloud(*, text=None, wav=None) -> tuple:
    """Typed text or a WAV clip -> (result dict, model name)."""
    if MOCK:
        time.sleep(1.0 if text is not None else 1.5)
        return {"transcript": text or "(mock) please wave", "actions": ["wave"], "reply": "Hello!"}, "mock"
    if text is not None:
        prompt = PROMPT.replace("Listen to the audio clip", "Read the typed command below")
        return ask_cloud([prompt + f"\n\nCommand: {text}"])
    from google.genai import types
    return ask_cloud([PROMPT, types.Part.from_bytes(data=wav, mime_type="audio/wav")])


# ------------------------------------------------------------------ logging
LOG_FIELDS = ["timestamp", "mode", "tier", "rule", "edge_ms", "cloud_ms", "cloud_model", "server_ms",
              "confidence", "no_speech", "edge_transcript", "transcript", "actions",
              "audio_file", "error"]
_log_checked = False


def log_request(row: dict) -> None:
    global _log_checked
    if not _log_checked and LOG_FILE.exists():   # columns changed? keep the old file, start a new one
        with LOG_FILE.open(encoding="utf-8") as f:
            old_header = f.readline().strip().split(",")
        if old_header != LOG_FIELDS:
            LOG_FILE.rename(LOG_FILE.with_name(f"decision_log_{datetime.now():%Y%m%d_%H%M%S}.csv"))
    _log_checked = True
    new_file = not LOG_FILE.exists()
    with LOG_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in LOG_FIELDS})


def pick_mode(header_value):
    m = (header_value or DEFAULT_MODE).strip().lower()
    return m if m in MODES else DEFAULT_MODE


@app.on_event("startup")
async def warm_up():
    if DEFAULT_MODE != "cloud":
        await asyncio.to_thread(load_whisper)


@app.get("/health")
def health():
    return {"ok": True, "default_mode": DEFAULT_MODE, "cloud_models": CLOUD_MODELS, "mock": MOCK,
            "edge_model": WHISPER_MODEL, "edge_ready": _whisper is not None,
            "edge_error": _whisper_error, "network_up": network_up()}


# ------------------------------------------------------------- the pipeline
async def run_pipeline(mode, *, pcm=None, sample_rate=16000, wav=None, text=None, wake=None, armed=False,
                       camera=False):
    """Shared by /infer (audio) and /infer_text. Returns the response dict.

    wake:  robot names for hands-free mode. Then only commands addressed by name are run
           (rule R0), except "stop", which never needs the name. armed=True means the name
           was just said on its own, so this utterance is the command.
    camera: the client can send a camera frame. Vision requests ("imitate me") then come back
            with need_image=True, and the client sends the frame to /see.
    """
    t_start = time.perf_counter()
    out = {"mode": mode, "tier": "", "rule": "", "edge_ms": 0, "cloud_ms": 0, "cloud_model": "",
           "confidence": "", "no_speech": "", "edge_transcript": "", "error": ""}

    def done(result):
        out["server_ms"] = round((time.perf_counter() - t_start) * 1000)
        return {**result, **out}

    async def transcribe():
        """Edge tier: (transcript, confidence, no_speech_prob), or None if unavailable."""
        t0 = time.perf_counter()
        try:
            heard = (text, 1.0, 0.0) if text is not None else \
                await asyncio.to_thread(edge_transcribe, pcm, sample_rate)
        except Exception as e:
            heard = None
            out["error"] = f"edge: {type(e).__name__}: {e}"[:200]
        out["edge_ms"] = round((time.perf_counter() - t0) * 1000)
        if heard:
            out["edge_transcript"], out["confidence"], out["no_speech"] = \
                heard[0], round(heard[1], 3), round(heard[2], 3)
        return heard

    async def call_cloud():
        t0 = time.perf_counter()
        budget = CLOUD_TIMEOUT_S * len(CLOUD_MODELS) + 2     # every model gets its own timeout
        try:
            r, out["cloud_model"] = await asyncio.wait_for(
                asyncio.to_thread(cloud, text=text, wav=wav), budget)
            return clean(r), ""
        except Exception as e:
            return None, f"{type(e).__name__}: {e}"[:300]
        finally:
            out["cloud_ms"] = round((time.perf_counter() - t0) * 1000)

    # ---- R0 (hands-free mode only): was the robot addressed by name?
    heard = None
    addressed = bool(wake) and armed          # name said just before: this phrase is the command
    if wake and not armed:
        heard = await transcribe()
        if heard is None:
            out.update(tier="edge-reject", rule="R0-edge-unavailable")
            return done({"transcript": "", "actions": [], "reply": "Can't listen: edge is down"})
        addressed, rest = split_wake(heard[0], wake)
        if not addressed and not is_stop(heard[0]):          # stop never needs the name
            out.update(tier="edge-reject", rule="R0-not-addressed")
            return done({"transcript": heard[0], "actions": [], "reply": ""})
        if addressed and not rest:                           # just the name: wait for the command
            out.update(tier="edge", rule="R0-wake-only")
            return done({"transcript": heard[0], "actions": [], "reply": "Yes?"})
        if addressed:
            heard = (rest, heard[1], heard[2])
            if text is not None:
                text = rest
        # (if not addressed, it was a stop word, which R1 handles below)

    if mode == "cloud":
        out["tier"], out["rule"] = "cloud", "cloud-only"
        r, err = await call_cloud()
        if r is None:
            out["error"] = err
            return done({"transcript": text or "", "actions": [], "reply": "Cloud error"})
        return done(r)

    # ---- edge tier first
    if heard is None:
        heard = await transcribe()
    if heard is None:
        # edge tier missing (faster-whisper not installed): degrade to cloud
        tr = ""
        decision = {"route": "cloud", "actions": [], "rule": "edge-unavailable", "reply": ""}
    else:
        tr, conf, nsp = heard
        net = await asyncio.to_thread(network_up) if mode == "adaptive" else False
        decision = decide_after_edge(tr, conf, nsp, mode, net, addressed=addressed)
    out["rule"] = decision["rule"]

    if decision["route"] != "cloud":
        out["tier"] = "edge" if decision["route"] == "edge" else "edge-reject"
        return done({"transcript": tr, "actions": decision["actions"], "reply": decision["reply"]})

    if decision["rule"] == "R4-cloud-vision" and camera:
        out["tier"] = "cloud"
        return done({"transcript": tr, "actions": [], "reply": decision["reply"], "need_image": True})

    out["tier"] = "cloud"
    r, err = await call_cloud()
    if r is None:
        # cloud failed or timed out - never guess, do nothing
        out["tier"], out["rule"] = "edge", decision["rule"] + "+cloud-failed"
        out["error"] = (out["error"] + " | " if out["error"] else "") + err
        return done({"transcript": tr, "actions": [], "reply": "Cloud failed: say it simply"})
    return done(r)


def finish(resp: dict, source: str, audio_file: str = "") -> dict:
    """Log one request to decision_log.csv and the console."""
    log_request({**resp, "timestamp": datetime.now().isoformat(timespec="seconds"),
                 "actions": " ".join(resp["actions"]), "audio_file": audio_file})
    via = f" via {resp['cloud_model']}" if resp.get("cloud_model") else ""
    print(f"[{resp['mode']:8}] {resp['tier']:11} {resp['rule']:28} "
          f"{resp['server_ms']:5d} ms  {source} -> {resp['actions']}{via}")
    return resp


def wake_args(x_wake, x_wake_armed, x_camera=None) -> dict:
    """Headers X-Wake: "robin,robot" (hands-free mode), X-Wake-Armed: "1", X-Camera: "1"."""
    names = [n.strip() for n in (x_wake or "").split(",") if n.strip()]
    return {"wake": names or None, "armed": x_wake_armed == "1", "camera": x_camera == "1"}


@app.post("/infer")
async def infer(request: Request, x_sample_rate: int = Header(16000), x_mode: str = Header(None),
                x_wake: str = Header(None), x_wake_armed: str = Header(None), x_camera: str = Header(None)):
    pcm = await request.body()
    if len(pcm) < 1000:
        return JSONResponse({"error": "audio too short"}, status_code=400)
    wav = wav_bytes(pcm, x_sample_rate)
    resp = await run_pipeline(pick_mode(x_mode), pcm=pcm, sample_rate=x_sample_rate, wav=wav,
                              **wake_args(x_wake, x_wake_armed, x_camera))
    name = ""
    if resp["rule"] != "R0-not-addressed":     # don't keep recordings of talk that wasn't a command
        AUDIO_DIR.mkdir(exist_ok=True)
        name = f"{datetime.now():%Y%m%d_%H%M%S_%f}.wav"
        (AUDIO_DIR / name).write_bytes(wav)
    return finish(resp, f"heard {resp['transcript']!r}", name)


@app.post("/infer_text")
async def infer_text(request: Request, x_mode: str = Header(None),
                     x_wake: str = Header(None), x_wake_armed: str = Header(None)):
    """Typed command (Serial Monitor text mode or laptop_mic --type) - same scheduler, no audio."""
    text = (await request.body()).decode("utf-8", errors="ignore").strip()[:200]
    resp = await run_pipeline(pick_mode(x_mode), text=text, **wake_args(x_wake, x_wake_armed))
    return finish(resp, f"typed {text!r}")


@app.post("/see")
async def see(request: Request, q: str = ""):
    """Vision: a JPEG camera frame + the request already heard ("imitate me") -> Gemini -> clean().
    Called by the client after /infer answered need_image=True."""
    t0 = time.perf_counter()
    jpeg = await request.body()
    q = q.strip()[:200]
    out = {"mode": "adaptive", "tier": "cloud", "rule": "R4-cloud-vision", "edge_ms": 0, "cloud_ms": 0,
           "cloud_model": "", "confidence": "", "no_speech": "", "edge_transcript": q, "error": ""}
    if is_stop(q):                                   # never send a stop to the cloud
        r = {"transcript": q, "actions": ["stop"], "reply": "Stopped."}
    else:
        try:
            raw, out["cloud_model"] = await asyncio.wait_for(asyncio.to_thread(cloud_vision, jpeg, q),
                                                             CLOUD_TIMEOUT_S * len(CLOUD_MODELS) + 2)
            r = clean(raw)
            r["transcript"] = q
        except Exception as e:
            out["error"] = f"{type(e).__name__}: {e}"[:300]
            r = {"transcript": q, "actions": [], "reply": "I couldn't see that"}
    out["cloud_ms"] = out["server_ms"] = round((time.perf_counter() - t0) * 1000)
    return finish({**r, **out}, f"saw a frame for {q!r}")
