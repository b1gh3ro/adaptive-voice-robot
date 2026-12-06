"""
Laptop-mic mode: use the laptop's microphone instead of the INMP441.

    laptop mic -> server.py (scheduler: edge or cloud) -> actions -> ESP32 -> OLED + servos

Run (server.py must already be running in another terminal):
    python laptop_mic.py --esp 192.168.1.25                  # press Enter, then speak
    python laptop_mic.py --esp 192.168.1.25 --listen         # hands-free: "Robin, look left"
    python laptop_mic.py --esp 192.168.1.25 --mode edge      # always-edge baseline
    python laptop_mic.py --esp 192.168.1.25 --mode cloud     # always-cloud baseline
    python laptop_mic.py --esp 192.168.1.25 --type           # type commands (noisy-room backup)
The ESP32's IP is shown on its OLED after it connects to Wi-Fi.
Server address: --server, or $env:ROBOT_SERVER (see client_common.py).

Robo says its replies out loud through the laptop speakers (Windows' built-in voice,
offline). Use --mute to keep it quiet.

Hands-free (--listen): say the robot's name with the command ("Robin, wave your hand",
"look left, robin"), or the name alone and then the command within 6 s. Speech without the
name is ignored - except "stop", which always works. After it answers, you have 8 s to
carry on the conversation without the name (like a follow-up question).

Look-to-talk (--listen --look): the laptop webcam watches for a face looking at the robot.
Speak while looking at it and the name isn't needed (see gaze.py). Test the camera: python gaze.py
"""

import argparse
import queue
import threading
import time
import urllib.parse
import urllib.request

from client_common import (DEFAULT_SERVER, RATE, SECONDS, record, send_audio, send_image, send_text,
                           speak, speech_segments)

ARMED_SECONDS = 6      # after hearing just the name, how long to wait for the command
FOLLOW_UP_SECONDS = 8  # after the robot answers, keep talking to it without the name


def send_to_esp(esp: str, params: dict) -> None:
    try:
        urllib.request.urlopen(f"http://{esp}/do?{urllib.parse.urlencode(params)}", timeout=5).read()
    except Exception as e:
        print("Could not reach the ESP32:", e, "- check the IP on the OLED and that both are on the same Wi-Fi")


def act(esp, result: dict, ms: int, talk: bool = True, wait_talk: bool = False) -> None:
    """Print what happened, send the actions (plus reply and tier) to the robot, and say the reply."""
    model = f" via {result['cloud_model']}" if result.get("cloud_model") else ""
    print(f"Heard: {result.get('transcript')!r} -> actions {result.get('actions')}")
    print(f"Tier: {result.get('tier', '?').upper()}{model}  rule: {result.get('rule', '')}  "
          f"(edge {result.get('edge_ms', 0)} ms, cloud {result.get('cloud_ms', 0)} ms, total {ms} ms)")
    if result.get("reply"):
        print(f"Robot says: {result['reply']}")
    if esp:
        send_to_esp(esp, {
            "a": ",".join(result.get("actions", [])),
            "t": result.get("transcript", "")[:60],
            "k": f"{result.get('tier', '?')} {ms}ms",       # OLED bottom line
            "r": result.get("reply", "")[:42],              # the robot "says" this first
        })
    if talk:
        speak(result.get("reply", ""), wait=wait_talk)       # out loud, while it moves


class Voice:
    """Speaks replies on a background thread, so the microphone keeps listening meanwhile.
    Remembers when it was talking, so phrases recorded over its own voice can be treated
    with suspicion (only "stop" is accepted from them)."""

    def __init__(self, mute: bool):
        self.mute = mute
        self.lines = queue.Queue()
        self.talking = threading.Event()
        self.last_end = 0.0
        threading.Thread(target=self._run, daemon=True).start()

    def say(self, text: str) -> None:
        if text and not self.mute:
            self.talking.set()                    # set now, so a phrase ending meanwhile counts
            self.lines.put(text)

    def _run(self) -> None:
        while True:
            text = self.lines.get()
            self.talking.set()
            speak(text, wait=True)
            self.last_end = time.time()
            if self.lines.empty():
                self.talking.clear()

    def overlapped(self, start: float) -> bool:
        """Was the robot talking at any point since `start` (plus a short echo tail)?"""
        return self.talking.is_set() or start < self.last_end + 0.3


def listen_loop(args, names) -> None:
    print(f"Hands-free: say \"{names[0].title()}, look left\" (or the name, then the command). "
          f"\"Stop\" works without the name, even while it talks. Ctrl+C to quit.")
    voice = Voice(args.mute)
    phrases = queue.Queue()
    gaze = None
    if args.look:
        try:
            from gaze import Gaze, follow_face
            gaze = Gaze(args.camera, show=args.show_camera)
            print(f"Look-to-talk on ({gaze.detector}): look at the robot while you speak and the name isn't needed.")
            if args.esp and not args.no_follow:
                follow_face(gaze, args.esp, flip=args.flip, gain=args.gain)
                print("Face following on: the head turns towards you (--flip if it turns the wrong way).")
        except Exception as e:
            print("Camera not available, look-to-talk off:", e)

    def capture():                                # the mic never stops: nothing said is lost
        for audio in speech_segments(cooldown_s=0):
            end = time.time()
            start = end - len(audio) / RATE
            looked = bool(gaze) and gaze.looked_during(start, end)
            phrases.put((start, end, audio, voice.overlapped(start), looked))

    threading.Thread(target=capture, daemon=True).start()
    armed_until = 0.0
    follow_up = False          # the robot just answered: the next phrase may skip the name
    while True:
        try:
            start, end, audio, over_voice, looked = phrases.get(timeout=0.5)   # timeout: Ctrl+C works
        except queue.Empty:
            continue
        if time.time() - end > 8:                 # said long ago while we were busy: too stale
            continue
        # the follow-up window starts when the robot finishes speaking, not when it starts
        in_follow_up = follow_up and (voice.talking.is_set() or
                                      time.time() < voice.last_end + FOLLOW_UP_SECONDS)
        armed = time.time() < armed_until or in_follow_up or looked   # looking at it = talking to it
        if looked:
            print("  (you were looking at me)")
        try:
            result, ms = send_audio(args.server, audio.tobytes(), RATE, args.mode,
                                    wake=names, armed=armed, camera=bool(gaze))
            if result.get("need_image") and gaze and not over_voice:   # "imitate me": show the cloud a frame
                print(f"  (looking at you for: {result.get('transcript')!r})")
                if args.esp:
                    send_to_esp(args.esp, {"m": "listen", "r": "Let me see..."})
                jpeg = gaze.snapshot()
                if jpeg:
                    result, ms2 = send_image(args.server, jpeg, result.get("transcript", ""))
                    ms += ms2
        except Exception as e:
            print("Server problem:", e)
            continue
        rule = result.get("rule", "")
        if over_voice and not rule.startswith("R1"):
            # Recorded while the robot was talking: may be its own voice. Only stop counts.
            print(f"  (ignored, heard while talking: {result.get('transcript')!r})")
            continue
        if rule == "R0-not-addressed":
            print(f"  (ignored, not addressed: {result.get('transcript')!r})")
            continue
        if rule == "R0-wake-only":
            armed_until = time.time() + ARMED_SECONDS
            print(f"\n{names[0].title()} is listening... ({ARMED_SECONDS} s)")
            if args.esp:
                send_to_esp(args.esp, {"m": "listen", "r": result.get("reply", "Yes?")})
            voice.say(result.get("reply", "Yes?"))
            continue
        print()
        act(args.esp, result, ms, talk=False)     # the reply is spoken below, without blocking
        voice.say(result.get("reply", ""))
        # conversation: a follow-up within a few seconds doesn't need the name again
        armed_until = 0.0 if rule.startswith("R1") else time.time() + FOLLOW_UP_SECONDS
        follow_up = not rule.startswith("R1")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--esp", help="ESP32 IP address shown on the OLED (omit to test without the ESP32)")
    parser.add_argument("--server", default=DEFAULT_SERVER)
    parser.add_argument("--mode", choices=["adaptive", "edge", "cloud"], default=None,
                        help="override the server's mode for these requests")
    parser.add_argument("--type", action="store_true",
                        help="type commands instead of speaking (backup for noisy rooms; same scheduler, no Whisper)")
    parser.add_argument("--listen", action="store_true",
                        help="hands-free: always listening, acts only when addressed by name")
    parser.add_argument("--mute", action="store_true",
                        help="don't say the robot's replies out loud (they're spoken through the laptop by default)")
    parser.add_argument("--name", default="robin,robyn,robbin,robbie,robby,robbing,robo,robot",
                        help="robot name(s) for --listen, comma-separated; include common mishearings (default: robin + mishearings robyn/robbin/robbie/robby/robbing, robo, robot)")
    parser.add_argument("--look", action="store_true",
                        help="with --listen: webcam look-to-talk, no name needed while you look at the robot")
    parser.add_argument("--camera", type=int, default=0, help="webcam number for --look (default 0)")
    parser.add_argument("--show-camera", action="store_true", help="with --look: show what the camera sees")
    parser.add_argument("--no-follow", action="store_true", help="with --look: don't turn the head towards faces")
    parser.add_argument("--flip", action="store_true", help="with --look: head turns the wrong way? add this")
    parser.add_argument("--gain", type=float, default=35,
                        help="with --look: how far the head turns for a face at the edge of the picture (degrees)")
    args = parser.parse_args()
    if not args.mute:
        speak("Robin is ready!")          # also starts the voice, so later replies are instant

    if args.listen:
        try:
            listen_loop(args, [n.strip() for n in args.name.split(",") if n.strip()])
        except KeyboardInterrupt:
            print("\nBye.")
        return

    how = "Type a command and press Enter" if args.type else f"Press Enter, then speak for {SECONDS} s"
    print(f"[{(args.mode or 'adaptive').upper()}] {how}. Ctrl+C to quit.")
    while True:
        try:
            if args.type:
                text = input("\nCommand> ").strip()
                if not text:
                    continue
                result, ms = send_text(args.server, text, args.mode)
            else:
                input("\n[Enter] to talk ")
                print("Listening...")
                audio, peak = record()
                print(f"Peak level: {peak} (should be in the thousands when you speak)")
                result, ms = send_audio(args.server, audio.tobytes(), RATE, args.mode)
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            return
        except Exception as e:
            print("Server problem:", e, "- check the server terminal for errors, then try again")
            continue
        act(args.esp, result, ms, talk=not args.mute)


if __name__ == "__main__":
    main()
