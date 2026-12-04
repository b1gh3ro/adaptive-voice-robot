"""
Record a small labelled test set with the laptop mic (about 10 minutes).

    python record_dataset.py              # 2 takes of every phrase
    python record_dataset.py --takes 3    # more data
    python record_dataset.py --speaker benedict   # each teammate can add takes

Saves  dataset/<label>__<speaker>_<n>.wav  and appends to  dataset/labels.csv.
Then run evaluate.py to compare adaptive vs always-edge vs always-cloud.
Re-running adds more takes; it never deletes anything.
"""

import argparse
import csv
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

RATE = 16000
SECONDS = 2.5
DATA = Path(__file__).parent / "dataset"

# (what to say, expected actions, category)
# simple  = the edge grammar should handle it
# complex = needs the cloud's understanding
# safety  = must stop, fast
# noise   = must do NOTHING (tests hallucination)
PHRASES = [
    ("look left", "look_left", "simple"),
    ("look right", "look_right", "simple"),
    ("wave your hand", "wave", "simple"),
    ("nod", "nod", "simple"),
    ("raise your arm", "raise_arm", "simple"),
    ("lower your arm", "lower_arm", "simple"),
    ("look straight ahead", "center", "simple"),
    ("look left and wave", "look_left wave", "simple"),
    ("stop", "stop", "safety"),
    ("wait, stop!", "stop", "safety"),
    ("halt", "stop", "safety"),
    ("greet everyone", "wave", "complex"),
    ("show me that you agree", "nod", "complex"),
    ("what is on your left side?", "look_left", "complex"),
    ("put your hand high up in the air", "raise_arm", "complex"),
    ("please don't wave", "", "complex"),
    ("(stay completely silent)", "", "noise"),
    ("(tap the table or rustle some paper - no words)", "", "noise"),
    ("(say something unrelated: 'what's for dinner today')", "", "noise"),
]


def slug(text):
    keep = "".join(c if c.isalnum() else "_" for c in text.lower())
    return "_".join(p for p in keep.split("_") if p)[:30]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--takes", type=int, default=2)
    ap.add_argument("--speaker", default="saad")
    args = ap.parse_args()

    DATA.mkdir(exist_ok=True)
    labels = DATA / "labels.csv"
    new = not labels.exists()
    with labels.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["file", "phrase", "expected", "category", "speaker"])
        total = len(PHRASES) * args.takes
        k = 0
        for take in range(args.takes):
            for phrase, expected, category in PHRASES:
                k += 1
                name = f"{slug(phrase)}__{args.speaker}_{take + 1}.wav"
                n = 1
                while (DATA / name).exists():
                    n += 1
                    name = f"{slug(phrase)}__{args.speaker}_{take + 1}_{n}.wav"
                print(f"\n[{k}/{total}]  {category.upper()}:  {phrase}")
                cmd = input("  Enter = record, s = skip, q = quit: ").strip().lower()
                if cmd == "q":
                    print("Saved what you recorded so far.")
                    return
                if cmd == "s":
                    continue
                print("  Recording...")
                audio = sd.rec(int(SECONDS * RATE), samplerate=RATE, channels=1, dtype="int16")
                sd.wait()
                peak = int(np.abs(audio).max())
                with wave.open(str(DATA / name), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(RATE)
                    wf.writeframes(audio.tobytes())
                w.writerow([name, phrase, expected, category, args.speaker])
                f.flush()
                print(f"  saved {name}  (peak {peak})")
    print(f"\nDone. Clips are in {DATA}. Next: python evaluate.py")


if __name__ == "__main__":
    main()
