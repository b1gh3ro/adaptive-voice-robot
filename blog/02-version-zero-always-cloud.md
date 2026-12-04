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

![PowerShell: MOCK=1 is not recognized as the name of a cmdlet, function, script file or operable program](images/powershell-mock-error.png)
*Mistake number one, about four minutes in.*

- **I ran the server in WSL by accident.** WSL has its own network, so the ESP32 couldn't reach it. Moved it to plain PowerShell.
- **`ip a` in WSL gave me the wrong IP.** The real one comes from `ipconfig` on Windows.
- **The ArduinoJson library wasn't installed.** Compile error, a moment of panic, Library Manager. Where I then searched for "adruinojson" and wondered why nothing showed up.

<img src="images/arduinojson-typo.png" width="300" alt="Arduino Library Manager search box containing the typo adruinojson, with no results">

*Zero results. Spelling matters.*

- **The BOOT button kept pressing itself.** The ESP32 sent silent audio to the server in an endless loop: `peak level 0`, send it anyway, get "Sorry, try again" back, repeat. (I fixed it properly later; see post 5.)

![Serial Monitor: Recorded 32000 samples, peak level 0, HTTP 200, transcript empty, Sorry try again, then Listening again on its own](images/silent-audio-loop.png)
*Nobody pressed anything. Nobody said anything. The ESP32 recorded silence and sent it to the cloud anyway, over and over.*

- **Old logs from a previous robot sketch** were still printing in the Serial Monitor and confused me for a good while.

![Serial Monitor: Running in AP-only mode, AP Created IP 192.168.4.1, mDNS responder started http://sesame-robot.local, then Wi-Fi failed](images/old-sketch-logs.png)
*"sesame-robot.local"? That's not my code. These lines were left over from the robot sketch that used to live on the board.*
- **My mic was with my brother.** So I added a **laptop-mic mode** (the laptop records, the ESP32 just moves) and a **text mode** (type commands in the Serial Monitor). Both turned out to be really useful later.
- **A mysterious 404:** on my laptop, `127.0.0.1:8000` is answered by *something else* (probably WSL). Using the laptop's Wi-Fi IP fixed it.

And then: **"wave your hand"** → Gemini → `['wave']` → ESP32 → the arm waved. First success. 🎉

## The first real number: 7 seconds

Each command took **about 7,000 ms**. Seven seconds to wave.

![Terminal: Laptop-mic mode, peak level 22245, Heard 'wave your hand' -> actions ['wave'] (7065 ms), Sent to ESP32, Total 7243 ms](images/first-success-7-seconds.png)
*The first time it worked end to end. Note the timing: 7,065 ms for Gemini alone. (The 404 traceback above it is the mystery from post 5.)*

Two changes brought it down:

1. **Turning off Gemini's "thinking".** For a task like *pick one of 8 actions*, the model doesn't need to reason through it.
2. **Making the server handle requests concurrently**, instead of blocking.

The result was **about 1,800 ms, roughly 4× faster.** Nice! And still way too slow for "stop".

![Terminal: Heard 'Look left.' -> actions ['look_left'] (1781 ms), Total 1883 ms; Heard 'Look right' -> actions ['look_right'] (1714 ms), Total 1798 ms](images/after-fix-1-8-seconds.png)
*After the two fixes: 1,781 ms and 1,714 ms. Better. Still nearly two seconds for a robot to look sideways.*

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
