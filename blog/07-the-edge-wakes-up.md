# 7. Edge tier: first results

**Model:** Whisper `base.en` (~74 M parameters, English) via faster-whisper (CTranslate2), int8 on the laptop CPU. Load time 1.6 s.

A PyAV incompatibility in faster-whisper's WAV loader did not affect the server, which passes audio as a NumPy array.

| Command | Tier | Rule | Server time |
|---|---|---|---|
| "Look to the left." | Edge | R3 | 741 ms |
| "Dance for me" | Cloud | R4 unknown words | 10,481 ms |
| "Stop." | Edge | R1 | 523 ms |

![OLED showing Heard (laptop) "Dance for me"](images/oled-dance-for-me.jpg)

**Escalation example:** "dance for me" was once transcribed as "Thanks for me." (confidence 0.54). The scheduler escalated it; the cloud receives the original audio, not the transcript, and returned `wave, nod`.

→ [Post 8: Cloud failures](08-when-the-cloud-says-no.md)
