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

## Step 1: cleaning up the joints, with no multimeter

From a close-up photo, one joint was covered in strands of desoldering wick, and there was a smeared ring of solder near another pin. Shorts were very possible.

![The back of my INMP441 after rework: six joints, and solder smeared around the outer ground ring](images/inmp441-solder-joints.jpg)
*The patient. Note the solder creeping around the outer ring. The tiny silver box in the middle is the actual microphone.*

I didn't have a multimeter. So I wrote **`short_check.ino`**: it uses the ESP32's own pins with their **internal pull-up resistors** to check whether two lines are connected to each other or to ground.

**Lesson:** a microcontroller can stand in as a basic short-circuit tester. Not as good as a multimeter, but miles better than squinting.

## Step 2: turning voice mode back on

Earlier, the BOOT button kept triggering itself, so I'd disabled it (with the very professional `if (false && ...)`). Now I fixed it properly:

- an **80 ms debounce** on the button
- `mck_io_num = I2S_PIN_NO_CHANGE`, so the microphone driver can't output a clock signal on **GPIO0**, which *is* the BOOT pin. (That was very likely the "ghost button press".)
- a **silent-mic check**, so dead audio never gets sent to the cloud

![The OLED cycling through Listening, Sending audio to server, and Sorry, try again (cloud)](images/oled-voice-mode.gif)
*Voice mode working end to end: press BOOT → "Listening… Speak now" → "Sending audio to server" → "Sorry, try again". The pipeline was fine. The mic wasn't.*

## Step 3: the static mystery

Every recording sounded like static. And yet, when I sent those recordings to Gemini…

**Gemini "heard" "stop" and "nod".** Nobody had said either.

I tried the obvious things first: swapped the I2S channel, and took the mic **off the breadboard** to check the wiring (breadboard strips can short a module's pin rows). Still static.

![The INMP441 hanging off the breadboard on jumper wires, next to the OLED](images/mic-off-breadboard.jpg)
*Mic off the breadboard, on its own jumpers. Ruling things out one at a time.*

So I stopped guessing and **analysed the WAV in Python**:

- **99.9% of the energy was between 3 and 10 Hz.** That's far below hearing: breath and air-pressure changes, not sound.
- **5,198 samples were clipped**, maxed out by that rumble.
- My voice *was* there, about **9× above the noise** in the audible band, but buried under the low-frequency junk.

## Step 4: filtering it

I added a **DC blocker** and a **120 Hz Butterworth high-pass filter** to the ESP32 firmware, and verified the filter in simulation first. The clipping disappeared. 🎉

Then the next recordings came out completely flat: a noise floor, and **no speech energy at all**.

To be sure, I wrote a test sketch that measures only energy **above 300 Hz**, where speech lives. I played music at it and snapped my fingers next to it. Nothing.

## Verdict

The mic was damaged by heat or flux during all that rework. It still reacted to **air pressure** (breath), but not to **sound**.

Ordered two replacements and a multimeter: **₹728**. With shipping, they'll arrive *after* my evaluation. Classic. Until then, the laptop mic stands in, and the firmware is ready for the new mic with the filter and silent-mic check already in.

## Two lessons worth the ₹728

**1. A "peak level" number can fool you.** My first test showed a nice big peak when I talked… because **breath moves the number too**. Measure the frequency band you actually care about.

**2. A cloud model will confidently hallucinate commands from noise.**

That second one matters. I asked Gemini to find robot commands in some audio, and it *really* wanted to help, so it found some. In silence. Imagine noise turning into "raise arm" while there's a coffee mug next to the robot.

So the scheduler got a rule whose only job is to **check that someone actually spoke before doing anything** (R2), and `clean()` filters everything any model says. A dead mic gave me the best evidence for why those rules exist.

## Meanwhile, the servos

Same night, smaller wins:

- Built a little **power rail** (V, G, signal), fed by a **5 V USB phone charger** instead of the ESP32

![A small perfboard power rail with header pins, servo wires plugged in, next to a tin of soldering flux](images/servo-power-rail.jpg)
*The servo power rail: perfboard, header pins, and a USB cable sacrificed for the cause. The flux tin is a cameo.*
- **Buzzing servos fixed:** the servo ground wasn't connected to the ESP32's ground. Shared ground → calm servos.
- **The arm buzzed at 0°** because it was pushing against its own end stop. The rest position is now 15°. Peace restored.
- Tested every movement straight from a browser: `http://<esp32-ip>/do?a=wave`

Under the hood, that URL goes `web.on("/do")` → `handleDo()` → `doAction("wave")`. The action names have to match **exactly** on the server and in the firmware, or nothing happens. (Ask me how I know.)

→ [Post 6: Three tiers, one scheduler](06-three-tiers-one-scheduler.md)
