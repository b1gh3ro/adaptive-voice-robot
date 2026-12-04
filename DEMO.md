# Demo guide: the 10-minute live demo

How to set up, run and talk through the live demo of the adaptive edge-cloud voice robot.
The talk follows one argument, and each demo step is evidence for the next sentence:

1. **The problem:** always-cloud is slow and fragile.
2. **The fix:** the edge handles what it understands, in about half a second.
3. **It knows its limits:** what the edge doesn't understand goes to the cloud.
4. **Why rules matter:** a naive edge does the *opposite* of "don't look left".
5. **Safety:** "stop" is local; silence does nothing.
6. **Proof:** pull the internet and the robot keeps working.
7. **Honesty:** results, limitations, what's next.

---

## 1. The night before

- [ ] **Network plan: use your phone's hotspot.** The ESP32 only joins the Wi-Fi saved in `firmware/voice_node/secrets.h`. Set the phone hotspot's **name and password to exactly match that Wi-Fi**, and the robot joins it anywhere, with no reflashing. The hotspot also lets you **switch the internet off live** (mobile data off, hotspot on) for step 6.
- [ ] **Rehearse once at home on the hotspot**, not the home router. IP addresses change on the hotspot:
  - ESP32 IP: shown on the OLED at boot (`IP: ...`)
  - Laptop IP: `ipconfig` → *Wireless LAN adapter Wi-Fi* → *IPv4 Address*
- [ ] **Servo power:** a 5 V phone charger needs a wall socket. Bring an extension cord, or a **5 V power bank** (same USB cable, no socket needed).
- [ ] **Gemini quota:** don't run `evaluate.py` on demo morning. Free keys have daily limits.
- [ ] Laptop charged, mic not muted, terminal font large (`Ctrl` + scroll).

## 2. Setup at the venue (5 minutes, before you're called)

Connect the laptop to the phone hotspot (mobile data **on**). Power the robot and read its IP off the OLED.

Open **four** PowerShell windows in the `server` folder.

**Window 1: SERVER** (start it while the internet is on)
```powershell
$host.UI.RawUI.WindowTitle = "SERVER"
$env:GEMINI_API_KEY = "your_key"
python -m uvicorn server:app --host 0.0.0.0 --port 8000
```
Wait for `faster-whisper 'base.en' loaded`.

**Windows 2–4: the three modes**, side by side so you never restart anything mid-demo:
```powershell
# in each of the three windows:
$env:ROBOT_SERVER = "http://<laptop-ip>:8000"
$ESP = "<esp32-ip>"

# window 2
$host.UI.RawUI.WindowTitle = "CLOUD (baseline)";  python laptop_mic.py --esp $ESP --mode cloud
# window 3
$host.UI.RawUI.WindowTitle = "EDGE (baseline)";   python laptop_mic.py --esp $ESP --mode edge
# window 4
$host.UI.RawUI.WindowTitle = "ADAPTIVE (ours)";   python laptop_mic.py --esp $ESP
```

**Smoke test:** in ADAPTIVE, press Enter and say "look to the left". The robot turns, and the OLED shows `edge ...ms`. Then say "look straight ahead".

**How every command works:** click the window → press **Enter** → speak within **2.5 seconds** → watch the robot, the OLED and the terminal line `Tier: ... rule: ... total ... ms`.

---

## 3. Run order (quick reference)

| # | Window | Say | Expected | Proves |
|---|---|---|---|---|
| 1 | CLOUD | "wave your hand" | waves after **~2–10 s**, `CLOUD` | always-cloud is slow |
| 2 | CLOUD | "stop" | stops, but just as slowly | slow even for safety |
| 3 | ADAPTIVE | "wave your hand" | waves in **~0.5–1 s**, `EDGE R3` | the edge is fast |
| 4 | ADAPTIVE | "look to the left" | `EDGE R3` | ... for anything it fully understands |
| 5 | ADAPTIVE | "dance for me" | dance routine, OLED *Let's dance!* | tricks run at the edge, no firmware change |
| 6 | ADAPTIVE | "say goodbye" | `CLOUD R4 unknown-words`, waves | the edge knows what it doesn't know |
| 7 | EDGE | "don't look left" | **looks left** ❌ | the naive edge is dangerous |
| 8 | ADAPTIVE | "don't look left" | `CLOUD R4 negation`, does **not** look left | the scheduler catches it |
| 9 | ADAPTIVE | "look left… no, wait, stop" | `EDGE R1 safety`, stops | stop wins, anywhere in the sentence |
| 10 | ADAPTIVE | *(press Enter, stay silent)* | no action, `R2` | silence never moves the robot |
| 11 | — | turn **mobile data OFF**, wait ~10 s | — | — |
| 12 | ADAPTIVE | "look to the right" | `EDGE R3`, works offline | the edge doesn't need the internet |
| 13 | ADAPTIVE | "say goodbye" | no action, OLED *Offline: say it simply* (`R5`) | never guesses when offline |
| 14 | ADAPTIVE | "stop" | `EDGE R1` | safety works offline |
| 15 | — | turn **mobile data ON** | — | — |
| 16 | ADAPTIVE | "celebrate" | celebration routine | the ending |

---

## 4. The 10-minute talk script

*Speak naturally; this is a guide, not a recital. **Bold lines in brackets** are actions.*

### 0:00–1:00 · The problem

> Good morning. This is my final-year project: *Adaptive Edge-Cloud Processing of Voice Commands for Low-Cost Robots.*
>
> Most voice-controlled robots today work the same way: you speak, the audio goes to a big AI model in the cloud, and the answer comes back. It's very smart. But it's slow, it's unpredictable, and if the internet drops, the robot stops listening.
>
> That's fine for "tell me a joke". It's not fine for **"stop"**. A robot should never have to ask a data centre for permission to stop.

### 1:00–2:30 · The idea

> So I built three places where a command can be processed. **The device**: the microcontroller on the robot, instant but it only knows a few keywords. **The edge**: my laptop, running Whisper, a speech-recognition model, plus a keyword grammar. Fast, and it works offline. **The cloud**: Gemini, which understands almost anything, but it's slow.
>
> No single tier is right for every command. So the core of the project is a **scheduler** that picks the tier for each command, based on how confident the edge is, whether the network is up, and how urgent the command is.
>
> It follows five rules, in priority order. **One**: any stop word, anywhere, stops at the edge, immediately. **Two**: if nobody actually spoke, do nothing. **Three**: if the edge understood every word and is confident, act at the edge. **Four**: unknown words, negation or low confidence go to the cloud. **Five**: if the network is down, don't guess, say so.
>
> The robot is cardboard on purpose. The point is the decision-making, and it has to work on hardware anyone can afford.

### 2:30–3:30 · Always-cloud baseline *(steps 1–2)*

> First, the way most systems work: everything to the cloud.

**[CLOUD window → "wave your hand"]**

> Watch the terminal… there. That took **[read the number]** seconds, just to wave.

**[CLOUD window → "stop"]**

> And "stop" takes just as long, because the cloud treats it like any other sentence.

### 3:30–5:00 · Adaptive: the edge *(steps 3–5)*

> Now the same thing with my scheduler.

**[ADAPTIVE → "wave your hand"]**

> **[read the number]** milliseconds, handled at the **edge**. The OLED says so too. The audio never left this laptop.

**[ADAPTIVE → "look to the left"]**

> The scheduler checks that every word is covered by the grammar and that Whisper's confidence is above a threshold. Both are true, so it acts locally.

**[ADAPTIVE → "dance for me"]**

> The robot's firmware can run a *sequence* of basic moves. So new behaviours like this dance are just a row in the edge grammar, with no reflashing. Still local, still instant.

### 5:00–6:00 · The edge knows its limits *(step 6)*

**[ADAPTIVE → "say goodbye"]**

> "Goodbye" isn't in my grammar. The edge doesn't guess: it sees an unknown word and escalates. The terminal says `CLOUD`, rule `R4 unknown words`, and Gemini works out that goodbye means a wave. Slower, but right. **Simple commands go fast, hard commands go smart.**

### 6:00–7:00 · Why rules matter: the trap *(steps 7–8)*

> Here's why you can't just run everything on the edge.

**[EDGE window → "don't look left"]**

> A plain keyword matcher sees "look left", ignores the "don't", and does **the exact opposite** of what I said.

**[ADAPTIVE → "don't look left"]**

> My scheduler detects the negation, doesn't trust the edge, and sends it to the cloud, and the robot stays still. That's rule four.

### 7:00–8:00 · Safety *(steps 9–10)*

**[ADAPTIVE → "look left… no, wait, stop"]**

> One sentence with a command *and* a stop in it. Stop wins. Rule one: any stop word, anywhere, handled locally, regardless of confidence.

**[ADAPTIVE → press Enter, say nothing]**

> And silence does nothing. This rule has a story. Early on, my microphone was damaged, and it recorded pure noise. I sent that noise to Gemini, and Gemini confidently "heard" **"stop"** and **"nod"**. Nobody had said anything. A cloud model will hallucinate commands if you ask it to find commands. So the scheduler checks that someone actually spoke before acting, and every model output is filtered against the robot's allowed actions.

### 8:00–9:00 · Pull the internet *(steps 11–15)*

> Last test. I'm turning off the internet.

**[Phone: mobile data OFF. Fill the ~10 s pause:]** *"The scheduler re-checks the network every ten seconds."*

**[ADAPTIVE → "look to the right"]**

> Still works: it's handled at the edge.

**[ADAPTIVE → "say goodbye"]**

> This one needs the cloud. Instead of guessing, the robot does nothing and says it's offline. Rule five.

**[ADAPTIVE → "stop"]**

> And stop works with no internet at all.

**[Phone: mobile data ON]**

### 9:00–10:00 · Results, honesty, what's next

> In measurements so far, edge commands take around half a second to a second. The cloud took anywhere from 2 to 10 seconds, and during my testing Gemini was sometimes overloaded and refused requests entirely. When that happened, the edge commands and stop kept working. Exactly the scenario this design is for. **[If `results/summary.md` exists, show its table here.]**
>
> To be clear about what's not done: the **device tier**, keyword spotting on the microcontroller itself, is designed but not built yet, because I damaged the microphone while soldering it. Replacements are on the way. The thresholds are hand-tuned for now, and the next version replaces the rules with a **contextual bandit** that learns from the decision logs I'm already collecting.
>
> To finish:

**[ADAPTIVE → "celebrate"]**

> Thank you. Happy to take questions.

---

## 5. If something goes wrong

| Problem | What to do | What to say |
|---|---|---|
| Cloud error / "Cloud failed" | Carry on. The server already tried a second model. | *"Google's overloaded right now, and notice the robot did nothing instead of guessing. That's exactly why stop and simple commands don't depend on it."* Then do an edge command. |
| Whisper mishears (shows `R4 ... cloud`) | It still works via the cloud, just slower. Say full phrases ("wave your **hand**", not "wave"). | *"The edge wasn't confident, so it escalated. That's the design working."* |
| Noisy room, the mic keeps failing | Open a 5th window: `python laptop_mic.py --esp $ESP --type` and **type** the same commands. Same scheduler, no Whisper. | *"The room's loud, so I'll type the commands. They go through exactly the same scheduler."* |
| Terminal says *Could not reach the ESP32* | Check the OLED's IP matches `$ESP`, and the laptop is on the hotspot. | — |
| Robot doesn't move but the OLED updates | Servo power: charger or power bank on, ground wire to ESP32 GND. | — |
| Only typing works, no voice | Check the mic isn't muted and the peak level is in the thousands. | — |
| No internet at all at the venue | Skip steps 1–2, 6 and 8. Run steps 11–14 as the main point: *"No internet here, which is the best demonstration of the edge."* Last resort: restart the server with `$env:MOCK="1"` **and say out loud that the cloud is simulated.** | — |

## 6. Likely questions, short answers

- **Why not always use the cloud?** Latency (2–10 s here, up to 45 s worst case), cost, and it fails without internet. Stop can't wait for any of that.
- **Why not always use the edge?** It only understands its grammar, and a naive keyword matcher gets negation wrong ("don't look left" → looks left).
- **Where's the device tier?** Designed but not built. The microphone was damaged during soldering and replacements arrive after this evaluation. Everything shown is edge and cloud, and I've labelled it that way.
- **How did you choose the thresholds (0.55 confidence, 0.6 no-speech)?** Hand-tuned on my own recordings. Learning them is scheduler v2 (a contextual bandit over the decision logs).
- **What if Whisper mishears "stop"?** Rule one fires on several stop words (stop, halt, wait, freeze, enough) at any confidence. If Whisper misses all of them, nothing happens, which is why the on-device keyword tier is the real long-term safety net.
- **Can it stop in the middle of a dance?** Not yet. A sequence runs to completion before the next command. Making sequences interruptible is on the roadmap.
- **How is this different from existing work?** DDNN does device/edge/cloud early exit for images. ASTA does edge/cloud routing for speech with two tiers. Willow makes the user choose local or cloud. This combines automatic three-tier selection, a microcontroller tier and a safety guarantee.
- **How do you know the cloud's answer is safe?** Every model output is filtered against the 8 allowed actions, and "stop" overrides everything else.
