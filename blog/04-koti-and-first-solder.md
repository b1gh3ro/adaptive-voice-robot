# 4. Shopping in Koti, and my first solder joint

## Gujarati Galli

If you're in Hyderabad and need electronic components, go to **Gujarati Galli in Koti**. Not CTC in Secunderabad, which is mostly computer parts. Learned that one the efficient way: by asking first.

**Bought:**
- INMP441 microphone
- Female-to-female jumper wires
- A DC adapter (unlabelled 🙃) and a DC jack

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

Night time. Soldering header pins onto the INMP441, using a breadboard to hold the pins straight (a good trick).

![Holding the freshly soldered INMP441 between two fingers, with the ESP32 and OLED wired up in the background](images/inmp441-solder-joints.jpg)
*The INMP441, fresh off the iron. It's about the size of a fingernail. The tiny silver box in the middle is the actual microphone.*

Most joints: fine.

One joint: **a solder blob spilled onto the board's outer ring**, which is ground. A little trail of solder ran along the edge too.

I didn't know it yet, but that blob was the start of the longest debugging session of the project.

→ [Post 5: RIP INMP441](05-rip-inmp441.md)
