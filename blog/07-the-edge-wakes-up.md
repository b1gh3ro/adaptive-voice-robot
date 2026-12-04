# 7. The edge wakes up: 0.5 seconds vs 10

*4 Dec 2026, evening*

Until tonight, the edge tier was code plus unit tests, but it had never run with the real model. Tonight it did.

## What's Whisper, quickly

**Whisper** is OpenAI's speech-to-text model. It's **not** an LLM in the chatbot sense: it does exactly one job, turning audio into text. I'm running:

- `base.en`: about **74 million parameters**, English only (Gemini is in the hundreds of billions)
- through **faster-whisper**, a quicker engine for the same model
- in **int8**, with the weights squeezed to 8-bit so it's fast on a laptop CPU

So the edge tier is Whisper doing the listening plus my grammar doing the understanding.

## Installing it (a tiny war)

`pip install faster-whisper` went fine. Then my first test crashed:

```
TypeError: open() got an unexpected keyword argument 'metadata_errors'
```

It turned out the newest version of the audio library (PyAV) doesn't get along with faster-whisper's WAV loader. Before panicking, I checked how my server feeds it audio: as a **numpy array**, not a file. That path never touches PyAV. Crisis cancelled. Sometimes the best fix is noticing you don't need one.

## First real run

Server up, model loaded in 1.6 s, and `/health` finally said `"edge_ready": true`. Then I spoke to it:

| I said | Tier | Rule | Server time |
|---|---|---|---|
| "Look to the left." | **EDGE** | R3 confident | **741 ms** |
| "Dance for me" | **CLOUD** | R4 unknown words | 10,481 ms |
| "Stop." | **EDGE** | R1 safety | **523 ms** |

![ESP32 in hand, wired to an OLED that reads: Heard (laptop) "Dance for me"](images/oled-dance-for-me.jpg)
*The OLED showing what it heard, and from where: `Heard (laptop) "Dance for me"`.*

The servo turned. The OLED showed which tier answered. I may have said "LET'S GO" out loud to an empty room.

**About half a second at the edge, ten seconds in the cloud.** And "stop" never left my laptop.

(The cloud *did* get "dance for me" right, though: it picked `wave`, which is the closest thing my robot has to dance moves.)

## A nice accident

On one take, Whisper misheard "dance for me" as **"Thanks for me."** with low confidence (0.54). The scheduler saw both the low confidence and the unknown words, and sent it to the cloud. The cloud gets the **original audio**, not Whisper's transcript, so it heard me properly and came back with `wave, nod`.

That's the design working as intended: when the edge isn't sure, it doesn't guess, it escalates.

→ [Post 8: When the cloud says no](08-when-the-cloud-says-no.md)
