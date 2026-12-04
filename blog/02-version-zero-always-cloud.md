# 2. Version zero: send everything to the cloud and hope

Before building anything clever, I built the "everyone else does it this way" version. Partly as a baseline to beat, partly because I wanted *something* moving on my desk.

## The setup

- **ESP32** running a small web server
- **MG90S servos**: one turns the head, one swings an arm
- **SSD1306 OLED** showing what the robot heard
- A **FastAPI** server on my laptop that forwards the audio to **Gemini 2.5 Flash** and asks for JSON back: a transcript, a list of actions, and a short reply

The robot knows exactly 8 actions: `stop`, `center`, `look_left`, `look_right`, `raise_arm`, `lower_arm`, `wave`, `nod`. Gemini has to pick from that list, and a `clean()` function throws away anything else. **Never trust model output.** That rule pays for itself in post 5.

## Every mistake I made getting it running

Debugging stories are the most honest part of any project, so here's my full list:

- **`MOCK=1` doesn't work in PowerShell.** That's bash syntax. PowerShell wants `$env:MOCK="1"`.
- **I ran the server in WSL by accident.** WSL has its own network, so the ESP32 couldn't reach it. Moved it to plain PowerShell.
- **`ip a` in WSL gave me the wrong IP.** The real one comes from `ipconfig` on Windows.
- **The ArduinoJson library wasn't installed.** Compile error, a moment of panic, Library Manager.
- **The BOOT button kept pressing itself.** The ESP32 sent silent audio to the server in an endless loop. (I fixed it properly later; see post 5.)
- **Old logs from a previous robot sketch** were still printing in the Serial Monitor and confused me for a good while.
- **My mic was with my brother.** So I added a **laptop-mic mode** (the laptop records, the ESP32 just moves) and a **text mode** (type commands in the Serial Monitor). Both turned out to be really useful later.
- **A mysterious 404:** on my laptop, `127.0.0.1:8000` is answered by *something else* (probably WSL). Using the laptop's Wi-Fi IP fixed it.

And then: **"wave your hand"** → Gemini → `['wave']` → ESP32 → the arm waved. First success. 🎉

## The first real number: 7 seconds

Each command took **about 7,000 ms**. Seven seconds to wave.

Two changes brought it down:

1. **Turning off Gemini's "thinking".** For a task like *pick one of 8 actions*, the model doesn't need to reason through it.
2. **Making the server handle requests concurrently**, instead of blocking.

The result was **about 1,800 ms, roughly 4× faster.** Nice! And still way too slow for "stop".

That's the moment the project stopped being a vague idea and became a real argument.

## What the log says over the whole day

The server logged every cloud request to `latency_log.csv`: **240 rows**.

| What happened | Count |
|---|---|
| ❌ Failed because **I hadn't set the API key** | **194** |
| ❌ Google said 503 (overloaded) | 3 |
| ❌ No internet (DNS failed) | 2 |
| ✅ Actually worked | 41 |

Yes, 194. PowerShell environment variables only live as long as that terminal window, and I kept opening new ones.

Of the 41 that worked, the median was **3.4 s** and the worst was **45.6 s**. On a good run the cloud does ~1.8 s. On a bad one, the robot could finish its shift and go home before it stops.

→ [Post 3: Is this even original?](03-is-this-original.md)
