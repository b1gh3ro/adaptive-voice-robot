# 9. It has a body now (and it knows tricks)

*5 Dec 2026, well past midnight*

Until tonight, my "robot" was an ESP32, a breadboard and two servos lying on a desk. It worked, but nobody looks at a breadboard and says *aww*.

So: cardboard.

![The finished cardboard robot: a box body with a smaller box head on top, the OLED face showing what it heard](images/robot-cardboard-body.jpg)

## The raw material
One big shipping box. The face I used was **85 × 50 cm**, which is enough for about four robots. I drew everything with a pencil and a ruler, then cut out **15 pieces**:

| Part | Pieces | Size (cm) |
|---|---|---|
| Body top and bottom | 2 | 15 × 12 |
| Body front and back | 2 | 15 × 10 |
| Body sides | 2 | 11 × 10 |
| Head front, back, top, bottom | 4 | 7 × 5 |
| Head sides | 2 | 4 × 5 |
| Arm strips (glued double) | 2 | 7 × 1.5 |

## Things I got wrong, in order
1. **Used the lid as the front.** Both are 15 cm wide, but the lid is 12 tall and the front is 10. Nothing lined up. Swapped them; everything lined up.
2. **"Why are the sides 11 and not 12?"** Because the box is 12 deep, but the front and back each eat about 0.5 cm of cardboard thickness. 0.5 + 11 + 0.5 = 12. Cardboard has thickness. Who knew. (Everyone. Everyone knew.)
3. **The arm was too long.** At 9 cm it would've hit the table every time it hung down. Trimmed it to 7.

## Things that went right
- **Tracing beats measuring.** For the servo holes, I stood the servo on the cardboard and traced around its bottom. A perfect fit, first try. The only rule: the servo's shaft is at one *end*, not the middle, so the **shaft** goes over the centre mark, not the servo.
- **The face.** I'd planned a neat window cut out for the OLED glass. Instead I poked the header pins through a hole and mounted the screen on the *outside*, blue board and all. It looks like a little screen bolted onto a face, which honestly suits it.
- **Centre first, then horns.** Before fitting the horns, I sent `/do?a=center` so both servos sat at their middle positions, then pushed the horns on: forward for the head, down for the arm. That's the difference between "look left" looking left and looking at the ceiling.
- **A back door.** The back panel is taped on one side only, so it swings open like a door, with a notch at the bottom for the cables. Demo-day repairs take seconds, not surgery.

## Then I taught it tricks
Here's my favourite design decision so far. The firmware already runs a **list** of actions in order:

```
/do?a=look_left,wave,look_right,wave,nod,center
```

So a "trick" doesn't need new firmware. It's just a sequence of moves the robot already knows, added to the **edge grammar**:

| Say | It does | Face says |
|---|---|---|
| "dance" | look left → wave → look right → wave → nod → centre | *Let's dance!* |
| "shake your head" | left → right → left → right → centre | *Nope!* |
| "celebrate" / "party" | arm up → nod → wave → arm down | *Woohoo!* |
| "spin your arm" / "do the windmill" | full arm swings ×3 | *Wheee!* |

Because they're in the grammar, the tricks run **at the edge**: instant, and they work with the Wi-Fi off. And because of rule R4, "**don't** dance" still goes to the cloud instead of making it dance. The negation check doesn't care how fun the command is.

One honest footnote: "nod" is currently a quick left-right wiggle of the head, because there's no tilt servo yet. A real nod needs a third servo on GPIO 27, which is already on the list.

Next: the boring-but-important part. A proper dataset and an evaluation of all three modes before Monday.

→ [Post 10: Better listening, and a camera](10-listening-and-vision.md)
