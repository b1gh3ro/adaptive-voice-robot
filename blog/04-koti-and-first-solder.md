# 4. Shopping in Koti, and my first solder joint

## Gujarati Galli

If you're in Hyderabad and need electronic components, go to **Gujarati Galli in Koti**. Not CTC in Secunderabad, which is mostly computer parts. Learned that one the efficient way: by asking first.

**Bought:**
- INMP441 microphone
- Female-to-female jumper wires
- A DC adapter (unlabelled 🙃) and a DC jack

<p>
<img src="images/koti-inmp441-packet.jpg" width="49%" alt="An INMP441 microphone in an anti-static packet with yellow header pins, held over a shop counter, with rainbow jumper wires beside it">
<img src="images/koti-haul.jpg" width="49%" alt="On a glass shop counter: a black DC adapter with a barrel plug, the INMP441 packet and a bundle of female-to-female jumper wires">
</p>

*Left: the INMP441, about the size of a coin, with its header pins in the bag. Right: the haul, on the counter. Note the complete absence of any label on that adapter.*

The DC jack turned out to be a panel-mount one with solder tabs, not the screw-terminal kind I wanted. Fine. More soldering practice.

<img src="images/dc-jack.jpg" width="360" alt="A panel-mount DC barrel jack with two solder tabs held in fingers, next to the adapter cable">

**Didn't buy, on purpose:**
- **ESP32-S3**: nicer for ML, but more expensive, and the plain ESP32 does the job
- **Camera**: out of scope. This is a *voice* project. Stay focused.
- **Speaker**: none available. The robot will express itself through servo moves and an OLED face for now

## Things I actually understood for the first time

- **The power chain:** adapter → **XL4015 buck converter** (steps the voltage down) → 5 V → servos. The servos should never run off the ESP32's own pin.
- **Why grounds must be shared:** a signal is a voltage *relative to ground*. If the servo's ground and the ESP32's ground aren't connected, "high" and "low" mean nothing to the servo.
- **How a DC jack works**, which sounds trivial until you have to wire one.

(The adapter is still unlabelled and unmeasured, so the XL4015 stays in its bag until I have a multimeter and can set it to exactly 5.0 V. A servo-frying incident is not on the risk ladder.)

## The robot design

A **desk robot**, no legs, because see post 1 for my opinion on gait tuning.

```
        ┌───────────┐
        │  ◉     ◉  │  ← OLED face (animated eyes, planned)
        └─────┬─────┘
              │  ← pan servo: head turns left/right
   ┌──────────┴──────────┐
   │                     │══════  ← arm: ice-cream stick on a servo horn
   │      body box       │
   └─────────────────────┘
```

The body is cardboard, and I'm committing to that publicly.

## First solder joint(s)

Night time. Soldering header pins onto the INMP441, using a breadboard to hold the pins straight (a good trick: push the long ends of the pins into the breadboard, drop the board on top, and everything stays square while you solder).

<p>
<img src="images/breadboard-solder-trick.jpg" width="49%" alt="The INMP441 sitting on yellow header pins pushed into a breadboard, pins poking through its holes, not yet soldered">
<img src="images/solder-blob.jpg" width="49%" alt="The same INMP441 after soldering: three neat joints on top, and on the bottom row a large blob spilling onto the silver outer ring plus a trail of solder along the right edge">
</p>

*Before and after. Left: pins in the breadboard, board on top, ready. Right: the top three joints are fine. The bottom row is where it went wrong.*

Most joints: fine.

One joint: **a solder blob spilled onto the board's outer ring**, which is ground. A little trail of solder ran along the edge too. You can see both in the right-hand photo: bottom left, and up the right side.

![Holding the INMP441 between two fingers after rework, with the ESP32 and OLED wired up in the background](images/inmp441-solder-joints.jpg)
*Later, after a round with the desoldering wick (that's the green spool in the background). It's about the size of a fingernail. The tiny silver box in the middle is the actual microphone.*

I didn't know it yet, but that blob was the start of the longest debugging session of the project.

→ [Post 5: RIP INMP441](05-rip-inmp441.md)
