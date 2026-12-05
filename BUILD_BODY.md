# Building the robot body (cardboard, about 2 hours)

**You need:** a small cardboard box for the body (shoe-box size or smaller, about 10 × 10 × 8 cm), a smaller box for the head (about 6 × 4 × 4 cm; a soap or medicine box works), a cutter, hot glue or strong tape, the screws and plastic horns that came with the MG90S servos, and an ice-cream stick for the arm.

```
        ┌───────────┐
        │  ◉     ◉  │  ← head box, OLED face in a window
        └─────┬─────┘
              │  ← pan servo shaft (head turns left/right)
   ┌──────────┴──────────┐
   │                     │══════  ← arm: ice-cream stick on servo horn
   │      body box       │
   │  ESP32 + wires      │
   └─────────────────────┘
        cables out the back
```

## 0. Centre the servos FIRST (important)
Power everything and open `http://192.168.1.25/do?a=center`. The servos move to their middle and rest positions.
**Fit the horns only now, while they're centred.** If you fit a horn at a random angle, "look left" won't look left.

## 1. Neck (pan servo, GPIO 18)
1. On the **top** of the body box, trace the servo body (about 23 × 12 mm) and cut the rectangle out.
2. Push the servo down into the hole with its **shaft pointing up**. The two mounting tabs rest on the cardboard. Screw or hot-glue the tabs.
3. Push the cross-shaped horn onto the shaft, pointing straight forward.

## 2. Head (OLED face)
1. On the front of the head box, cut a window about **26 × 14 mm** for the OLED screen.
2. Tape the OLED inside, with the screen in the window and the pins pointing down.
3. Make a small hole in the **bottom** of the head for the 4 OLED wires.
4. Hot-glue the head's bottom onto the cross horn, keeping it centred and facing forward.
5. Run the OLED wires down through a hole **next to** the servo shaft, not through it. **Leave about 5 cm of slack** inside so the head can turn fully left and right without pulling the wires.

## 3. Arm (GPIO 19)
1. On the **side** of the body, cut another 23 × 12 mm hole, near the top.
2. Mount the second servo with its **shaft pointing out sideways**.
3. Screw the single-arm horn on, pointing **down** (the rest position).
4. Hot-glue or screw an ice-cream stick (about 8 cm) to the horn. That's the arm.

## 3b. Second arm (left arm, GPIO 23)
Same as step 3, on the **opposite side wall**: same hole size and height, shaft end towards the **front**.
1. Wire it: yellow → **GPIO 23**, red/brown → the 5 V rail (like the other servos).
2. Flash the firmware, power on, open `/do?a=center`. Both arms go to rest.
3. Fit the single-arm horn pointing **down**, then glue on the arm strips.
4. Test `/do?a=raise_left_arm`, then `/do?a=lower_left_arm`. **If the left arm points UP at rest**, swap the two numbers `ARM2_REST` and `ARM2_UP` near the top of the firmware (it's mounted mirrored, so its angles run the other way) and flash again.
5. Try `/do?a=raise_arms` and `/do?a=wave_both`.

## 4. Inside the body
- Place the ESP32 and the small power rail inside, and stick them down with double-sided tape.
- Cut a hole at the back for the ESP32's USB cable and the servo charger cable.
- Keep the **1000 µF capacitor** on the rail.
- Leave the back flap openable for fixes on demo day.

## 5. Test
Open these in order:
- `/do?a=look_left` and `/do?a=look_right`: the head turns, and the wires don't pull.
- `/do?a=wave`: the arm swings and doesn't hit the body. If it does, lower `ARM_UP` in the firmware from 160 to 140.
- `/do?a=nod`, then `/do?a=center`.

**Optional (after Monday):** a tilt servo on GPIO 27 for a real "nod". Mount it between the pan horn and the head.

**Make it look finished:** cover it with white chart paper, and draw a mouth under the OLED or add stickers. Neat and simple beats fancy and fragile on demo day.
