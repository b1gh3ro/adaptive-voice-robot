# 5. RIP INMP441: the microphone that heard nothing (and the AI that heard "stop" anyway)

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

![Close-up of the ESP32's pin header with jumper wires plugged into G25, G26 and G33](images/esp32-mic-pins.jpg)
*The microphone's three signal wires on G25, G26 and G33. The pin labels are tiny; I checked them about five times.*

## Step 1: cleaning up the joints, with no multimeter

From a close-up photo, one joint was covered in strands of desoldering wick, and there was a smeared ring of solder near another pin. Shorts were very possible.

![Close-up of the INMP441 after rework: six solder joints, one fuzzy with wick strands, and solder smeared around the outer ground ring](images/inmp441-joints-closeup.jpg)
*The patient. Top right: a joint wearing a fuzzy coat of desoldering wick. Bottom left and right: solder smeared along the outer ring, which is ground.*

I didn't have a multimeter. So I wrote **`short_check.ino`**: it uses the ESP32's own pins with their **internal pull-up resistors** to check whether two lines are connected to each other or to ground.

Confession: I was confident in my joints, so I skipped running it and went straight to testing the mic. (Spoiler: in the end, the problem wasn't a short.)

**Lesson:** a microcontroller can stand in as a basic short-circuit tester. Not as good as a multimeter, but miles better than squinting.

## Step 2: turning voice mode back on

Voice mode (press BOOT, talk) had been switched off with the very professional `if (false && ...)`. Now I turned it back on properly:

- an **80 ms debounce** on the button, so electrical noise can't count as a press
- `mck_io_num = I2S_PIN_NO_CHANGE`, so the microphone driver can't output a clock signal on **GPIO0**, which *is* the BOOT pin. That's a trap worth avoiding when the same pin is your talk button.
- a **silent-mic check**, so dead audio never gets sent to the cloud

![The OLED showing Ready! Press BOOT and speak](images/oled-ready.jpg)
*Ready and waiting. (The photo was taken upside down; the OLED really is the right way up.)*

![The OLED cycling through Listening, Sending audio to server, and Sorry, try again (cloud)](images/oled-voice-mode.gif)
*Voice mode working end to end: press BOOT → "Listening… Speak now" → "Sending audio to server" → "Sorry, try again". The pipeline was fine. The mic wasn't.*

## Step 3: the static mystery

Every recording sounded like static. And yet, when I sent those recordings to Gemini…

**Gemini "heard" "stop" and "nod".** Nobody had said either.

![Serial Monitor: peak level 32767, then Gemini returns transcript stop, actions stop, reply Stopping now!](images/gemini-heard-stop.png)
*The receipts. The recording is pure static (peak level maxed out at 32,767), and Gemini confidently replies `"transcript":"stop"`, `"Stopping now!"`. I said neither "stop" nor "nod".*

I tried the obvious things first: swapped the I2S channel, and took the mic **off the breadboard** onto its own jumper wires (breadboard strips can short a module's pin rows). Still static.

![The INMP441 held between fingers with female jumper wires pushed straight onto its pins; the labels SD, VDD and GND are visible](images/mic-on-jumpers.jpg)
*Off the breadboard, jumpers straight onto the pins. You can read SD, VDD and GND on the board. Ruling things out one at a time.*

So I stopped guessing and **analysed the WAV in Python**:

- **99.9% of the energy was between 3 and 10 Hz.** That's far below hearing: breath and air-pressure changes, not sound.
- **5,198 samples were clipped**, maxed out by that rumble.
- My voice *was* there, about **9× above the noise** in the audible band, but buried under the low-frequency junk.

![Three waveform plots: the raw recording slamming into the clipping limit; the same clip with sub-120 Hz removed showing small speech bursts; a later recording that is completely flat](images/mic-recordings-analysis.png)
*The whole story in three plots, made from the actual WAV files. Top: slow swings hit the clipping limit. Middle: filter them out and there's my voice, small but present. Bottom: a recording after the fix, from about 20 cm away, with nothing in it at all.*

## Step 4: filtering it

I added a **DC blocker** and a **120 Hz Butterworth high-pass filter** to the ESP32 firmware, and verified the filter in simulation first. The clipping disappeared. 🎉

Then the next recordings came out completely flat: a noise floor, and **no speech energy at all**.

To be sure, I wrote a test sketch that measures only energy **above 300 Hz**, where speech lives. I played music at it and snapped my fingers next to it. Nothing.

## Verdict

The mic was damaged by heat or flux during all that rework. It still reacted to **air pressure** (breath), but not to **sound**.

Ordered two replacements and a multimeter: **₹728**. With shipping, they'll arrive *after* my evaluation. Classic. Until then, the laptop mic stands in, and the firmware is ready for the new mic with the filter and silent-mic check already in.

## Two lessons worth the ₹728

**1. A "peak level" number can fool you.** My first test showed a nice big peak when I talked… because **breath moves the number too**. Measure the frequency band you actually care about.

![Serial Monitor printing peak values: 127833 and 113122 when making noise, settling to about 4000 to 5000 in silence](images/peak-test-fooled-me.png)
*"It works!", I said, looking at this. 127,833 when I made noise, about 4,000 in silence. It was mostly measuring my breath.*

**2. A cloud model will confidently hallucinate commands from noise.**

That second one matters. I asked Gemini to find robot commands in some audio, and it *really* wanted to help, so it found some. In silence. Imagine noise turning into "raise arm" while there's a coffee mug next to the robot.

So the scheduler got a rule whose only job is to **check that someone actually spoke before doing anything** (R2), and `clean()` filters everything any model says. A dead mic gave me the best evidence for why those rules exist.

## Meanwhile: servos, and a 404

Same night, smaller wins:

- Built a little **power rail** (V, G, signal), fed by a **5 V USB phone charger** instead of the ESP32
- **Buzzing servos fixed**, with two fixes at once: the charger's ground is now tied to the ESP32's ground (without a shared ground the signal means nothing to the servo), and the arm rests at 15° instead of 0°, where it was pushing against its own end stop. Peace restored.
- Tested every movement straight from a browser: `http://<esp32-ip>/do?a=wave`

![A small perfboard power rail with header pins, servo wires plugged in, next to a tin of soldering flux](images/servo-power-rail.jpg)
*The servo power rail: perfboard, header pins, and a USB cable sacrificed for the cause. The flux tin is a cameo.*

Under the hood, that URL goes `web.on("/do")` → `handleDo()` → `doAction("wave")`. The action names have to match **exactly** on the server and in the firmware, or nothing happens. (Ask me how I know.)

One more mini-mystery: `laptop_mic.py` kept getting **HTTP 404**, even though the ESP32 talked to the same server just fine.

![Terminal: laptop_mic.py prints good peak levels, then Server problem: HTTP Error 404: Not Found, four times](images/laptop-mic-404.png)
*The mic was fine (peaks around 18,000). The audio just never reached my server.*

The script was sending to `127.0.0.1:8000`, and on my laptop something else (most likely WSL) was answering on that address. My real server was listening on the laptop's network IP, which is what the ESP32 used all along. Pointing the script at `192.168.1.4:8000` fixed it instantly.

→ [Post 6: Three tiers, one scheduler](06-three-tiers-one-scheduler.md)
