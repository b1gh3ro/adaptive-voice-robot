# 5. Microphone failure and the noise-hallucination finding

**Wiring:** VDD→3V3, GND→GND, L/R→GND (left channel), WS→GPIO25, SCK→GPIO26, SD→GPIO33.

**Firmware changes for voice mode:**
- 80 ms button debounce.
- `mck_io_num = I2S_PIN_NO_CHANGE`, so the I2S driver does not drive a clock on GPIO0 (the BOOT/talk button).
- A silent-microphone check, so dead audio is never sent to the server.
- Without a multimeter, `short_check.ino` uses the ESP32's internal pull-ups to test for shorts.

**Diagnosis.** Recordings sounded like static. Analysis of the WAV files:
- 99.9% of the energy was at 3–10 Hz (breath and air pressure, not sound).
- 5,198 samples were clipped.
- Speech was present at ~9× the noise in the audible band.

![Raw recording clipping; filtered recording with speech; later recording with no signal](images/mic-recordings-analysis.png)

A DC blocker and a 2nd-order Butterworth 120 Hz high-pass filter were added to the firmware, which removed the clipping. Subsequent recordings had no speech energy, and a >300 Hz energy test showed no response to music or finger snaps. **Conclusion:** the MEMS element was damaged by heat or flux during rework. Replacements are on order; the laptop microphone is used meanwhile.

**Finding.** Given pure noise from the faulty microphone, Gemini returned the commands "stop" and "nod", which nobody said.

![Gemini returning transcript "stop" for static](images/gemini-heard-stop.png)

This motivates rule R2 (no action without detected speech) and filtering all model output through `clean()`. A second lesson: peak level alone is misleading, because breath raises it; measure energy in the speech band.

**Servo power:** a separate rail fed by a 5 V charger with a shared ground and a 1000 µF capacitor. The arm rest angle was moved from 0° to 15° to stop the servo stalling against its end stop.

![Servo power rail](images/servo-power-rail.jpg)

→ [Post 6: Scheduler design](06-three-tiers-one-scheduler.md)
