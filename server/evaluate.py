"""
Evaluation: adaptive scheduler vs always-edge vs always-cloud, on the same clips.

    1. Start the server (real Gemini key, NOT mock) in another terminal.
    2. python record_dataset.py          (once)
    3. python evaluate.py

Every clip in dataset/labels.csv is sent to the server once per mode
(header X-Mode). Results go to results/eval_runs.csv and results/summary.md.

Free Gemini keys have a per-minute limit, so the script waits --delay seconds
after every request that used the cloud. If you see 429 errors, raise --delay.
"""

import argparse
import csv
import json
import statistics
import time
import urllib.request
import wave
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "dataset"
OUT = HERE / "results"
MODES = ["cloud", "edge", "adaptive"]
NAMES = {"cloud": "Always-cloud", "edge": "Always-edge", "adaptive": "Adaptive (ours)"}


def send(url, wav_path, mode):
    with wave.open(str(wav_path), "rb") as w:
        rate = w.getframerate()
        pcm = w.readframes(w.getnframes())
    req = urllib.request.Request(url, data=pcm, method="POST", headers={
        "Content-Type": "application/octet-stream", "X-Sample-Rate": str(rate), "X-Mode": mode})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read())
    body["client_ms"] = round((time.perf_counter() - t0) * 1000)
    return body


def pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return 0
    k = min(len(xs) - 1, max(0, round(p / 100 * (len(xs) - 1))))
    return xs[k]


def summarise(rows):
    lines = []
    lines.append(f"# Evaluation results ({datetime.now():%d %b %Y %H:%M})\n")
    lines.append(f"Clips: {len(rows) // len(MODES)} per mode\n")
    lines.append("| Mode | Accuracy | Noise: false actions | Stop latency (avg) | "
                 "Latency avg | Latency median | Latency p95 | Cloud calls |")
    lines.append("|---|---|---|---|---|---|---|---|")
    stats = {}
    for m in MODES:
        r = [x for x in rows if x["mode"] == m and not x["error"]]
        if not r:
            continue
        acc = sum(x["correct"] for x in r) / len(r)
        noise = [x for x in r if x["category"] == "noise"]
        false_act = sum(1 for x in noise if x["got"]) / len(noise) if noise else 0
        stop = [x["client_ms"] for x in r if x["category"] == "safety"]
        lat = [x["client_ms"] for x in r]
        cloud = sum(1 for x in r if x["tier"] == "cloud") / len(r)
        stats[m] = dict(acc=acc, false_act=false_act, lat=lat, cloud=cloud)
        lines.append(
            f"| {NAMES[m]} | {acc:.0%} | {false_act:.0%} of {len(noise)} | "
            f"{(statistics.mean(stop) if stop else 0):.0f} ms | {statistics.mean(lat):.0f} ms | "
            f"{statistics.median(lat):.0f} ms | {pct(lat, 95):.0f} ms | {cloud:.0%} |")

    lines.append("\n## Accuracy by category\n")
    cats = ["simple", "safety", "complex", "noise"]
    lines.append("| Mode | " + " | ".join(cats) + " |")
    lines.append("|---|" + "---|" * len(cats))
    for m in MODES:
        cells = []
        for c in cats:
            r = [x for x in rows if x["mode"] == m and x["category"] == c and not x["error"]]
            cells.append(f"{sum(x['correct'] for x in r) / len(r):.0%} ({len(r)})" if r else "-")
        lines.append(f"| {NAMES[m]} | " + " | ".join(cells) + " |")

    lines.append("\n## Which rule handled each clip (adaptive)\n")
    counts = {}
    for x in rows:
        if x["mode"] == "adaptive":
            counts[x["rule"]] = counts.get(x["rule"], 0) + 1
    for k, v in sorted(counts.items(), key=lambda kv: -kv[1]):
        lines.append(f"- {k}: {v}")

    errs = [x for x in rows if x["error"]]
    if errs:
        lines.append(f"\n**{len(errs)} request(s) failed** (not counted above) - see eval_runs.csv")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://192.168.1.4:8000/infer")
    ap.add_argument("--delay", type=float, default=6.0, help="seconds to wait after a cloud call")
    ap.add_argument("--modes", default=",".join(MODES))
    args = ap.parse_args()
    modes = [m for m in args.modes.split(",") if m in MODES]

    labels = list(csv.DictReader((DATA / "labels.csv").open(encoding="utf-8")))
    if not labels:
        raise SystemExit("No clips. Run record_dataset.py first.")
    OUT.mkdir(exist_ok=True)
    rows = []
    total = len(labels) * len(modes)
    k = 0
    for lab in labels:
        expected = lab["expected"].split()
        for m in modes:
            k += 1
            row = {"file": lab["file"], "phrase": lab["phrase"], "category": lab["category"],
                   "mode": m, "expected": " ".join(expected), "got": "", "correct": False,
                   "tier": "", "rule": "", "client_ms": 0, "edge_ms": 0, "cloud_ms": 0,
                   "transcript": "", "error": ""}
            try:
                r = send(args.url, DATA / lab["file"], m)
                row.update(got=" ".join(r.get("actions", [])), tier=r.get("tier", ""),
                           rule=r.get("rule", ""), client_ms=r["client_ms"],
                           edge_ms=r.get("edge_ms", 0), cloud_ms=r.get("cloud_ms", 0),
                           transcript=r.get("transcript", ""))
                row["correct"] = r.get("actions", []) == expected
                if r.get("error"):          # e.g. Gemini quota/timeout - don't score it
                    row["error"] = r["error"][:200]
            except Exception as e:
                row["error"] = f"{type(e).__name__}: {e}"[:200]
            rows.append(row)
            mark = "ERR " if row["error"] else ("ok  " if row["correct"] else "MISS")
            print(f"[{k}/{total}] {mark} {m:8} {row['tier']:11} {row['client_ms']:5d} ms  "
                  f"{lab['phrase'][:30]!r:34} expected [{row['expected']}] got [{row['got']}]")
            if row["cloud_ms"]:
                time.sleep(args.delay)

    with (OUT / "eval_runs.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    summary = summarise(rows)
    (OUT / "summary.md").write_text(summary, encoding="utf-8")
    print("\n" + summary)
    print(f"\nSaved results/eval_runs.csv and results/summary.md")


if __name__ == "__main__":
    main()
