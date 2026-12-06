# 9. Body and routines

**Body:** 15 cardboard pieces (body 15 × 12 × 10 cm, head 7 × 5 × 4 cm), OLED mounted on the face, back panel hinged for access. Servos are centred (`/do?a=center`) before the horns are fitted.

![The cardboard robot](images/robot-cardboard-body.jpg)

**Routines.** The firmware executes a comma-separated action list in order (`/do?a=look_left,wave,...`), so routines are defined in the edge grammar without firmware changes:

| Command | Sequence |
|---|---|
| "dance" | look left → wave → look right → wave → nod → centre |
| "shake your head" | left → right → left → right → centre |
| "celebrate" / "party" | arm up → nod → wave → arm down |
| "spin your arm" | alternating arm swings |

Routines run at the edge and work offline; negated forms ("don't dance") still go to the cloud. "nod" is a pan wiggle until a tilt servo is added.

→ [Post 10: Listening and vision](10-listening-and-vision.md)
