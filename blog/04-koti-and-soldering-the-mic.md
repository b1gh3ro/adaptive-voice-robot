# 4. Hardware

**Components.** The first online order (₹3,062) covered the core parts. Missing items were bought locally at Gujarati Galli, Koti (Hyderabad).

| Component | Source | Purpose |
|---|---|---|
| ESP32 DevKit, 2× ESP32-C3 | online order | Main controller (C3 boards unused) |
| 8× MG90S servos | online order | Head and arms; legs later |
| SSD1306 OLED 128×64 | online order | Face and status display |
| 2× INMP441 microphones | online order | On-robot audio (I2S) |
| XL4015 buck converter | online order | 5 V servo supply |
| PAM8403 amplifiers | online order | Audio output (unused) |
| Soldering iron, solder, flux, heat shrink, berg strips, jumper wires | online order | Assembly |
| INMP441 microphone | Koti | Extra microphone |
| Female-to-female jumper wires | Koti | Module connections off the breadboard |
| DC adapter (unlabelled) and panel-mount DC jack | Koti | Power input for the buck converter |

Not bought: ESP32-S3 (the plain ESP32 is sufficient), a camera and a speaker (out of scope at the time).

![Online order summary](images/parts-order-summary.png)

<p>
<img src="images/koti-inmp441-packet.jpg" width="49%" alt="INMP441 microphone in its packet">
<img src="images/koti-haul.jpg" width="49%" alt="DC adapter, INMP441 and jumper wires bought in Koti">
</p>

**Power:** adapter → XL4015 buck converter → 5 V servo rail. Servos are not powered from the ESP32, and the servo ground is shared with the ESP32 ground so the PWM signal has a common reference. The XL4015 stays unused until it can be set to 5.0 V with a multimeter; a 5 V USB charger supplies the rail meanwhile.

**Design:** a desk robot with a pan servo for the head, servo-driven arms, and an OLED face.

**Microphone:** the INMP441 header pins were soldered using a breadboard as a jig. One joint spilled solder onto the ground ring and needed rework with desoldering wick, which later damaged the microphone (post 5).

![INMP441 before and after soldering](images/solder-blob.jpg)

→ [Post 5: Microphone failure](05-rip-inmp441.md)
