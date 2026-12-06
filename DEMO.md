# Demo guide

How to set up, run and talk through the live demo of the adaptive edge-cloud voice robot.
There are two formats:

- **[The 10-minute demo](#4-the-10-minute-talk-script)**: an evaluation slot. One argument, one demo step per point.
- **[The 1-hour showcase](#5-the-1-hour-showcase)**: everything the system can do, including hands-free mode, vision (it follows your face, look-to-talk, "imitate me"), resilience, a look under the hood, and time for the audience to try it.
- **[For a non-technical panel](#0-for-a-non-technical-panel)**: the same robot, explained in everyday language. Read this first if your judges aren't engineers.

Both use the same setup (sections 1–2). The 10-minute talk follows one argument, and each demo step is evidence for the next sentence:

1. **The problem:** always-cloud is slow and fragile.
2. **The fix:** the edge handles what it understands, in about half a second.
3. **It knows its limits:** what the edge doesn't understand goes to the cloud.
4. **Why rules matter:** a naive edge does the *opposite* of "don't look left".
5. **Safety:** "stop" is local; silence does nothing.
6. **Proof:** pull the internet and the robot keeps working.
7. **Honesty:** results, limitations, what's next.

---

## 0. For a non-technical panel

Non-technical judges score **what it does, why it matters, and whether you can explain it simply**. Show first, explain second, and never say a word you'd have to define.

### Swap the jargon
| Don't say | Say |
|---|---|
| edge tier / faster-whisper | "the robot's own quick brain, on the laptop" |
| cloud tier / Gemini / LLM | "the expert brain on the internet" |
| device tier / microcontroller | "a reflex, built into the robot itself" (planned) |
| scheduler / routing policy | "the decision-maker" |
| latency / milliseconds | "how long it takes", in seconds: "half a second", "up to ten seconds" |
| hallucination | "it heard things that weren't said" |
| R0–R5, grammar, confidence, logs, tests | leave them out (save them for questions) |

### The one big idea (practise saying this in 20 seconds)
> *"Robin has three brains. A **reflex**, like pulling your hand off a hot stove. A **quick brain** that understands simple instructions instantly, even without internet. And an **expert on the internet** that understands almost anything, but is slow, costs money and needs Wi-Fi. My project is the **decision-maker** that picks the right brain for every sentence. And one rule is never broken: **'stop' always works instantly**, because you wouldn't want your car's brakes to wait for an internet connection."*

### Order: wow first, explanation second (about 10 minutes)
1. **Open with a moment, not a slide.** Hands-free: *"Robin, dance for me."* It dances. *"Hi, I'm [name], and this is Robin."*
2. **Show it has a personality.** *"I'm so happy today!"*: it celebrates with both arms and says *Yay! Me too!* Then *"I'm feeling tired"*: it comforts you.
3. **The one big idea** (above). Point at the robot while you say "three brains".
4. **Fast vs slow:** say *"wave your hand"* in the CLOUD window, then in ADAPTIVE. *"Same request. The internet way took several seconds; Robin's own brain took half a second."*
5. **It knows when to ask the expert:** *"say goodbye"*. *"It didn't know that one, so it asked the expert, and worked out that goodbye means a wave."*
6. **The safety moment:** *"raise both arms"*, then **"Stop!"**. *"Stop never waits for anyone."*
7. **Pull the plug:** turn the phone's mobile data off. *"look to the right"* still works, *"stop"* still works, and *"say goodbye"* politely says it's offline instead of guessing. *"No internet, still safe."*
8. **The surprising discovery** (judges love a story): *"When my microphone broke, it only recorded static. I sent that static to the internet AI, and it confidently 'heard' the word **stop**. Nobody had said anything. So Robin now checks that a person actually spoke, and ignores people chatting nearby, which also saves money."*
9. **Invite a judge to talk to it:** *"Would you like to try? Say 'Robin, wave your hand'."* People remember the robot they talked to.
10. **Close:** *"Fast where it can be, smart where it needs to be, and always safe. Next, I'm putting the same decision-maker into a four-legged walking robot, which is being 3D-printed right now."* Then **"celebrate"**.

### Fun moments that always work
Sprinkle these in. They all run on Robin's own quick brain, so they're instant and don't depend on the internet:

| Moment | You say | Robin does |
|---|---|---|
| **The intro** | *"Robin, say hello to the judges."* … then *"wave both hands"* | Waves, then waves with both hands. *"It gets shy, so it waves twice."* |
| **Bored judge rescue** | *"Robin, I think the judges are bored."* … *"I'm bored"* | It dances. *"It takes that very personally."* |
| **Mood swing** | *"I'm so happy!"* → *"I'm feeling tired"* → *"Yay!"* | Celebrates, comforts you, celebrates again. *"It's more supportive than my friends."* |
| **The freeze game** | *"Hands up!"* … *"windmill"* … **"STOP!"** | Arms up, arms spinning, then frozen with angry eyebrows. *"Even mid-party, stop wins."* |
| **Compliment** | *"Good job, Robin."* | Nods and waves: *Thank you!* |
| **Nap time** | Just talk for a minute without commanding it | Its eyes droop and its head tilts: it's dozing. *"I bore it too."* Any command wakes it up |
| **The finale** | *"Robin, celebrate!"* | Both arms up, two-handed wave, happy eyes |

Two more with the camera on (`--look`; these use vision, and "imitate me" uses the internet):

| Moment | You do | Robin does |
|---|---|---|
| **It's watching you** | Walk slowly across in front of it | Its head and eyes follow you. *"It's very nosy."* |
| **Copycat** | Raise one arm: *"Robin, imitate me."* | Raises its arm on the same side, like a mirror |

**Comedy rules:** let the robot do the punchline: say the command, then wait for the movement **before** you speak. Keep a straight face; the robot is funnier when you treat it seriously. And if Robin misunderstands something, own it: *"See? Even robots get nervous in front of judges."*

### Questions non-technical judges ask
| Question | Short answer |
|---|---|
| *Where would this be used?* | Anything that talks and moves: home assistants, robots helping elderly people, toys, factory machines. Anywhere it must respond fast, keep working without internet, and always stop safely. |
| *How much did it cost?* | Electronics about ₹3,000, plus a cardboard body. The walking version's 3D-printed parts cost under ₹900. |
| *Does it need the internet?* | Only for unusual requests. Everyday commands and "stop" work offline. |
| *Does it understand Hindi or Telugu?* | The internet brain does, including Hinglish. The quick brain is English-only for now. |
| *Is it really AI?* | Yes, two AIs (one on the laptop, one on the internet) plus my decision-maker, which chooses between them. |
| *Is it listening to everything? (privacy)* | In hands-free mode it only responds when you say "Robin". Conversation that isn't for it is thrown away: not sent anywhere, not saved. |
| *What was the hardest part?* | The microphone story: I damaged it while soldering, found the fault by analysing the recordings, and that bug turned into my most important safety rule. |
| *What did you build yourself?* | The decision-maker, the robot's software and face, the voice pipeline, and the body. The AI models are existing tools that I combined and controlled. |
| *What's next?* | A reflex brain inside the robot itself, a decision-maker that learns from experience, and the walking body. |

### Tips
- **Face the judges, not the laptop.** Make the terminal font big, but let the **robot** be the screen: its face shows what it heard and which brain answered.
- **Turn the laptop volume up.** Robin says its replies out loud ("Yay! Me too!"), which lands much better with a non-technical audience than reading the screen. (`--mute` if you ever need silence.)
- **Pause after each movement.** Let them react before you explain.
- If something fails, smile: *"That's the internet being slow, which is exactly why Robin doesn't rely on it."*

---

## 1. The night before

- [ ] **Network plan: use your phone's hotspot.** The ESP32 only joins the Wi-Fi saved in `firmware/voice_node/secrets.h`. Set the phone hotspot's **name and password to exactly match that Wi-Fi**, and the robot joins it anywhere, with no reflashing. The hotspot also lets you **switch the internet off live** (mobile data off, hotspot on) for step 6.
- [ ] **Rehearse once at home on the hotspot**, not the home router. IP addresses change on the hotspot:
  - ESP32 IP: shown on the OLED at boot (`IP: ...`)
  - Laptop IP: `ipconfig` → *Wireless LAN adapter Wi-Fi* → *IPv4 Address*
- [ ] **Servo power:** a 5 V phone charger needs a wall socket. Bring an extension cord, or a **5 V power bank** (same USB cable, no socket needed).
- [ ] **Gemini quota:** don't run `evaluate.py` on demo morning. Free keys have daily limits.
- [ ] Laptop charged, mic not muted, terminal font large (`Ctrl` + scroll).
- [ ] **Flash the latest firmware** (`voice_node.ino`: Verify, then Upload). Face following needs its `/track` endpoint.
- [ ] **Camera check:** `python gaze.py` → prints `Detector: YuNet` and draws a green box on your face. Black window = camera shutter closed, the camera-off key pressed, or another app (Zoom, Teams, Camera, another `laptop_mic --look`) is using it.
- [ ] **Place the laptop right behind the robot**, webcam at face height, so looking at the robot means looking at the camera.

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

**For the 1-hour showcase, also open:**
```powershell
# window 5: hands-free + vision (start it only during that block - it hears and sees everything)
$host.UI.RawUI.WindowTitle = "HANDS-FREE";  python laptop_mic.py --esp $ESP --listen --look
#   head turns the wrong way: add --flip   turns too little/much: --gain 50 / --gain 25
#   show the camera view to the panel: --show-camera     no head following: --no-follow
# window 6: typing backup + "under the hood" (tests, logs)
$host.UI.RawUI.WindowTitle = "TYPE / TOOLS"; python laptop_mic.py --esp $ESP --type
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

## 5. The 1-hour showcase

For a guide meeting, a lab open day, an interview, or anyone who wants to see **everything**. Same setup as above, plus windows 5 and 6. The robot sits in front of you, **blinking and glancing around** while you talk, which is a good opening on its own.

| Time | Block | What it shows |
|---|---|---|
| 0:00 | A. The problem | Why a robot shouldn't ask the cloud before it stops |
| 0:05 | B. The design | Three tiers, the scheduler's rules R0–R5, "the cloud is expensive" |
| 0:15 | C. Speed | Always-cloud vs always-edge vs adaptive, side by side |
| 0:25 | D. Understanding and safety | Unknown words, the negation trap, stop, silence, chatter |
| 0:33 | E. Hands-free and vision | "Robin, look left", ignored conversation, follow-ups, stop mid-sentence, face following, look-to-talk, "imitate me" |
| 0:41 | F. Resilience | Internet off, cloud overload fallback, typing backup |
| 0:46 | G. Under the hood | Decision log, the test suite, code layout, the face firmware |
| 0:51 | H. Results and honesty | Numbers, findings, limitations |
| 0:56 | I. What's next | Device tier, learning scheduler, the quadruped body |
| 1:00 | Q&A | Let them talk to the robot |

### A. The problem (0:00–0:05)
> Use **section 4, 0:00–1:00** from the 10-minute script, a little slower. Add: *"In my first prototype, everything went to the cloud: median 3.4 seconds per command, worst case 45 seconds. That's the number this project is about."*

**[ADAPTIVE → "look to the left"]** as a teaser: *"Half a second. Keep that number in mind."*

### B. The design (0:05–0:15)
Show the README diagram (or your architecture slide). Walk through the tiers, then the rules, **one sentence each**:

| Rule | Say |
|---|---|
| **R0** Addressed? | *"In hands-free mode it only listens when you say its name, except for stop."* |
| **R1** Safety | *"Any stop word, anywhere, at any confidence, is handled locally."* |
| **R2** No speech | *"If nobody spoke, nothing happens. A cloud model once 'heard' stop in pure noise."* |
| **R3** Edge | *"If the edge understood every word and is confident, it acts: about half a second, offline."* |
| **R4** Cloud | *"Otherwise the cloud, but the cloud is treated as expensive: only phrases that look like commands, or that were addressed to the robot, are sent."* |
| **R5** Offline | *"No internet: never guess, say so."* |

Then: *"The edge is helped by a vocabulary hint. Whisper used to hear 'Use your arm' and 'Live'; with the hint it hears 'Raise your arm' and 'Wave'. And the cloud gets a full briefing: what the robot's body can and can't do, its routines, and that people chatting aren't commands."*

### C. Speed (0:15–0:25)
Follow **run-order steps 1–5** (section 3), then add:
- **[CLOUD → "dance for me"]** vs **[ADAPTIVE → "dance for me"]**: *"Same request: seconds vs instant, and the routine is a row in the edge grammar, with no firmware change."*
- Point at the **face**: happy eyes on wave, eyes following the head, the **reply** on screen, then the **tier and milliseconds** underneath.

### D. Understanding and safety (0:25–0:33)
1. **[ADAPTIVE → "say goodbye"]**: cloud → wave. *"The edge knows what it doesn't know."*
2. **[EDGE → "don't look left"]** then **[ADAPTIVE → "don't look left"]**: the trap (run-order steps 7–8).
3. **[ADAPTIVE → "raise your arm"]**, then **"wait, stop!"**: stern face, arm down, edge R1.
4. **[ADAPTIVE → press Enter, stay silent]**: R2, confused squint.
5. **[ADAPTIVE → "what's for dinner today?"]**: *Not a robot command*, **no cloud call**. *"In testing, the cloud made the robot raise its arm for 'Happy Monday!'. Chatter is now dropped before it costs anything, or does anything."*
6. **[ADAPTIVE → "I'm so happy!"]**, then **"I'm feeling tired"**: Robin reciprocates (celebrates, then comforts). *"Common feelings are handled at the edge; anything subtler, like Hinglish, goes to the cloud, which is told to respond in kind."*
7. **[TYPE → "ruko"]**: stop. *"Hindi and Telugu stop words too; the cloud also understands Hinglish."*

### E. Hands-free and vision (0:33–0:41)
Start **window 5** (`--listen --look`). *Stay quiet for one second while it calibrates.*
1. **"Robin, look to the left."**: acts.
2. Talk to the audience normally, looking at them: the terminal shows `(ignored, not addressed: ...)`. *"It hears us, but we weren't talking to it, so no action and no cloud call."*
3. **"Robin."** (wide eyes, *Yes?*) … **"wave your hand."**
4. **Follow-up:** right after it answers, say "**now dance**" without the name. *"Like a conversation: for 8 seconds after it answers, it knows you're still talking to it."*
5. **Barge-in:** "Robin, tell me a joke" … while it's still talking, "**stop!**" *"It listens while it talks, but only 'stop' can interrupt it, so it never reacts to its own voice."*
6. **Face following:** walk slowly from one side of the robot to the other. The head and the eyes follow you. *"A neural face detector, YuNet, runs on the laptop camera; the robot glides its head towards the nearest face."*
7. **Look-to-talk:** look straight at the robot and say "**wave your hand**" with no name. Terminal: `(you were looking at me)`. Then look away at the audience and say it again: ignored. *"Looking at it is the same as saying its name."*
8. **"Robin, imitate me"** with your right hand raised: it raises the arm on the same side, like a mirror (`CLOUD R4-cloud-vision`). *"Copying needs understanding, so the scheduler sends one camera frame to the cloud. The answer still goes through the same safety filter."* Also try **"Robin, what am I holding?"** with a pen or bottle.
9. **Invite someone from the audience** to try "Robin, dance for me", or "imitate me". People remember the moment they talked to it.

Be upfront: *"The camera is the laptop's webcam for now, the same way the laptop microphone stands in for the robot's. An on-robot camera is planned."*

**Stop window 5 (Ctrl+C) before you carry on**, or it will react whenever you say its name or look at it.

## 6. If something goes wrong

| Problem | What to do | What to say |
|---|---|---|
| Cloud error / "Cloud failed" | Carry on. The server already tried a second model. | *"Google's overloaded right now, and notice the robot did nothing instead of guessing. That's exactly why stop and simple commands don't depend on it."* Then do an edge command. |
| Whisper mishears (shows `R4 ... cloud`) | It still works via the cloud, just slower. Say full phrases ("wave your **hand**", not "wave"). | *"The edge wasn't confident, so it escalated. That's the design working."* |
| Noisy room, the mic keeps failing | Open a 5th window: `python laptop_mic.py --esp $ESP --type` and **type** the same commands. Same scheduler, no Whisper. | *"The room's loud, so I'll type the commands. They go through exactly the same scheduler."* |
| Terminal says *Could not reach the ESP32* | Check the OLED's IP matches `$ESP`, and the laptop is on the hotspot. | — |
| Robot doesn't move but the OLED updates | Servo power: charger or power bank on, ground wire to ESP32 GND. | — |
| Only typing works, no voice | Check the mic isn't muted and the peak level is in the thousands. | — |
| `Camera not available, look-to-talk off` or a black camera view | Close other apps using the camera; open the shutter / press the camera key. Carry on without `--look`: the name still works. | — |
| Head turns **away** from people | Restart window 5 with `--flip`. | — |
| Head twitches or chases the audience | Restart window 5 with `--no-follow`. Look-to-talk still works. | *"In a crowd it doesn't know who to look at, which is a real research problem: attention."* |
| Judges chatting while looking at it trigger it | Restart window 5 without `--look`. | — |
| No internet at all at the venue | Skip steps 1–2, 6 and 8. Run steps 11–14 as the main point: *"No internet here, which is the best demonstration of the edge."* Last resort: restart the server with `$env:MOCK="1"` **and say out loud that the cloud is simulated.** | — |

## 7. Likely questions, short answers

- **Why not always use the cloud?** Latency (2–10 s here, up to 45 s worst case), cost, and it fails without internet. Stop can't wait for any of that.
- **Why not always use the edge?** It only understands its grammar, and a naive keyword matcher gets negation wrong ("don't look left" → looks left).
- **Where's the device tier?** Designed but not built. The microphone was damaged during soldering and replacements arrive after this evaluation. Everything shown is edge and cloud, and I've labelled it that way.
- **How did you choose the thresholds (0.55 confidence, 0.6 no-speech)?** Hand-tuned on my own recordings. Learning them is scheduler v2 (a contextual bandit over the decision logs).
- **What if Whisper mishears "stop"?** Rule one fires on several stop words (stop, halt, wait, freeze, enough) at any confidence. If Whisper misses all of them, nothing happens, which is why the on-device keyword tier is the real long-term safety net.
- **Can it stop in the middle of a dance?** Yes. The robot keeps listening while it moves, so "stop" freezes it instantly and a new command replaces the routine. (Testing found this bug: stop used to wait for the dance to end.)
- **How is this different from existing work?** DDNN does device/edge/cloud early exit for images. ASTA routes the LLM step between a Jetson and the cloud based on CPU load, temperature and network latency, i.e. on *device health*; I route on *the command itself* (did the edge understand it, is it negated, is it a safety word). Willow makes the user choose local or cloud. This combines automatic three-tier selection, a microcontroller tier and a safety guarantee.
- **How do you know the cloud's answer is safe?** Every model output is filtered against the 13 allowed actions (max 8 per command), and "stop" overrides everything else.
- **How does it know I'm looking at it?** YuNet, a small neural face detector in OpenCV (30+ frames/s on the CPU), gives each face's eyes and nose. If the nose is centred between the eyes, you're facing it; the face's size tells how close you are (within about 1.5 m counts). The times you were looking are matched against the time of each spoken phrase.
- **Is the camera recording me?** No. Frames are processed in memory and dropped. Only for "imitate me" / "what am I holding?" is one frame sent to the cloud, and it isn't saved.
- **Why send imitation to the cloud?** Detecting a face is fast and local; understanding a pose ("right arm up, head turned") needs a vision-language model. Next step: a pose-keypoint model (MediaPipe / YOLO-pose) on the laptop for continuous, offline imitation.
- **Can a camera trick it into doing something unsafe?** No. Vision only adds a way to address it and one more cloud rule; every action still passes the same whitelist, and stop is still local.

---

## 8. Showcase scenarios (real-life situations you can recreate)

Each scenario is a short story: a situation, what you do, what the robot does, and the point it makes. Pick 3–4 for a short meeting, or use them all for a longer showcase.

| # | Scenario | Recreate it | What happens | The point |
|---|---|---|---|---|
| 1 | **"Hands busy, quick command"**: you're at your desk and want the robot to look at something | ADAPTIVE: "look to the left", then "look straight ahead" | Edge, ~0.5–1 s; eyes follow the head | Everyday commands never leave the laptop |
| 2 | **"Emergency stop"**: the robot's arm is up and you need it down *now* | ADAPTIVE: "raise your arm", then "wait, stop!" | Edge R1, stern eyes, arm down | Safety words are always local, any confidence |
| 3 | **"A guest gives a command"**: someone who doesn't know the robot's vocabulary | Let your **guide or evaluator speak**: "can you greet everyone?" or "say goodbye" | Edge doesn't understand → cloud → wave | Natural language works; the edge knows its limits. *Letting them speak is the most convincing moment.* |
| 4 | **"Don't do that"**: a negated command | EDGE window, then ADAPTIVE: "don't wave your hand" | Edge baseline **waves**; adaptive escalates and stays still | Keyword matching alone is unsafe |
| 5 | **"Overheard conversation"**: people talking nearby, not to the robot | ADAPTIVE: say "what's for dinner today?" | No action, confused face | It doesn't act on talk that isn't a command |
| 6 | **"Silence / noise"**: a false trigger | ADAPTIVE: press Enter and say nothing, or tap the desk | R2, no action | A cloud model once "heard" stop and nod in pure noise; R2 prevents that |
| 7 | **"Internet goes down at home"** | Phone hotspot: mobile data **off**, wait ~10 s. Then "look to the right", "say goodbye", "stop" | Edge works; the cloud command → *Offline: say it simply*; stop works | Graceful degradation: the robot never guesses |
| 8 | **"The cloud provider is overloaded"** (this really happened during testing) | Restart the server with a retired model as primary: `$env:GEMINI_MODEL="gemini-2.5-flash-lite"`, then "say goodbye" | Server log: first model 404 → **answered via `gemini-2.5-flash`** | Automatic fallback to a second model; the log records which one answered |
| 9 | **"Same command, three systems"**: the latency comparison | Say "wave your hand" in CLOUD, EDGE and ADAPTIVE | ~2–10 s vs ~0.5–1 s vs ~0.5–1 s | Adaptive matches the edge's speed and the cloud's understanding |
| 10 | **"Party mode"**: a fun closer | "dance for me", "celebrate", "spin your arm" | Routines, happy eyes | New behaviours are just grammar rows, with no firmware change |
| 11 | **"Hands-free, by name"**: talk to it like a person, no key press | `python laptop_mic.py --esp $ESP --listen`. Say "**Robin, look left**"; then "look right" *without* the name (ignored); then "Robin" alone (wide eyes, *Yes?*) followed by "wave your hand"; then just "**stop**" | Acts only when addressed by name. Chatter is ignored without a cloud call, but **stop works without the name** | Natural interaction, with safety still first. Use it in a *quiet* room; keep the Enter-key windows as backup |
| 14 | **"It sees you"** | `--listen --look`. Walk past it; look at it and say "wave" without the name; say "Robin, imitate me" with an arm up | Head follows your face; acts on a look instead of the name; copies your pose like a mirror | Vision makes it natural to talk to, and the safety rules still apply |
| 13 | **"Robin matches your mood"** | ADAPTIVE: "I'm so happy!", then "I'm feeling tired today", "I'm bored", "thank you Robin" | Happy routine (*Yay! Me too!*), a gentle nod (*Aww, I'm here for you*), a dance, nod + wave (*Thank you!*): all at the edge, instantly | It has a personality, and it still costs nothing. "I'm happy, now stop" still stops |
| 12 | **"Loud room"**: the mic can't cope | `python laptop_mic.py --esp $ESP --type`, then type the same commands | Same scheduler, no Whisper | The pipeline isn't tied to one input method (accessibility) |

### What the face means (point at it while you demo)

| Face | When |
|---|---|
| Blinking, glancing around | Idle and ready |
| Eyes shifted left/right | Head turned that way |
| Happy ^ ^ | Wave, nod, raise arm, tricks |
| Stern slanted brows | **Stop** |
| Wide eyes | Listening (BOOT voice mode) |
| Eyes looking up | Thinking (waiting for the server) |
| One eye squinting | Nothing to do: silence, offline, or the cloud failed |
| Half-closed, head drooping | Sleepy after a minute with no commands; any command wakes it and it straightens up |
| Little head shake | "Hmm?": nothing to do (silence, not a command, offline) |
| Head perks up | Heard its name in hands-free mode |
| Bottom line | Which tier answered and how long it took, e.g. `edge 523ms` (the IP address at boot) |
