"""
Unit tests for the scheduler rules (no models, no network, no hardware).
Run:  python test_scheduler.py
"""

from scheduler import decide_after_edge, is_stop, parse, split_wake

PARSE_CASES = [
    ("look left", ["look_left"], True),
    ("Look to the left, please.", ["look_left"], True),
    ("turn right", ["look_right"], True),
    ("right", ["look_right"], True),
    ("wave your hand", ["wave"], True),
    ("can you nod", ["nod"], True),
    ("raise your arm", ["raise_arm"], True),
    ("put your hand down", ["lower_arm"], True),
    ("look left and wave", ["look_left", "wave"], True),
    ("look around", ["look_left", "look_right", "center"], True),
    ("hello", ["wave"], True),
    ("say hello to the judges", ["wave"], True),
    ("do a backflip", [], False),                # unknown -> not understood
    ("dance for me", ["look_left", "wave", "look_right", "wave_both", "nod", "center"], True),  # trick
    ("shake your head", ["look_left", "look_right", "look_left", "look_right", "center"], True),
    ("let's celebrate", ["raise_arms", "nod", "wave_both", "lower_arms"], True),
    ("spin your arm", ["raise_arm", "lower_arm", "raise_left_arm", "lower_left_arm"] * 2, True),
    ("do the windmill", ["raise_arm", "lower_arm", "raise_left_arm", "lower_left_arm"] * 2, True),
    # two arms: singular = right arm (default), "left" = left arm, plural = both
    ("raise your right arm", ["raise_arm"], True),
    ("raise your left arm", ["raise_left_arm"], True),
    ("put your left hand down", ["lower_left_arm"], True),
    ("hands up", ["raise_arms"], True),
    ("put your hands down", ["lower_arms"], True),
    ("wave both hands", ["wave_both"], True),
    ("look left and raise your left arm", ["look_left", "raise_left_arm"], True),
    ("wave three times", ["wave"], False),       # modifier the edge can't do
    ("it's all right now", [], False),           # "right" must not trigger look_right
]

DECIDE_CASES = [
    # transcript, conf, no_speech, mode, network -> expected route, rule prefix
    ("stop", 0.2, 0.9, "adaptive", False, "edge", "R1"),          # stop always wins
    ("please wait robot", 0.9, 0.0, "adaptive", True, "edge", "R1"),
    ("", 0.0, 1.0, "adaptive", True, "none", "R2"),               # noise rejected
    ("look left", 0.3, 0.8, "adaptive", True, "none", "R2"),     # probably noise
    ("look left", 0.9, 0.05, "adaptive", True, "edge", "R3"),
    ("look left", 0.3, 0.05, "adaptive", True, "cloud", "R4-cloud-low"),
    ("say goodbye", 0.9, 0.05, "adaptive", True, "cloud", "R4-cloud-unknown"),
    ("show me that you agree", 0.9, 0.05, "adaptive", True, "cloud", "R4-cloud-unknown"),
    ("what is on your left side", 0.9, 0.05, "adaptive", True, "cloud", "R4-cloud-unknown"),
    ("Happy Monday everyone!", 0.5, 0.05, "adaptive", True, "none", "R4-skip"),  # chatter: no cloud call
    ("Dope.", 0.5, 0.05, "adaptive", True, "cloud", "R4-cloud-unknown"),     # short: maybe a misheard "stop"
    ("what's for dinner today", 0.9, 0.05, "adaptive", True, "none", "R4-skip"),
    ("I need a little bit more.", 0.35, 0.05, "adaptive", True, "none", "R4-skip"),
    ("dance for me", 0.9, 0.05, "adaptive", True, "edge", "R3"),   # trick runs at the edge
    ("I'm so happy!", 0.9, 0.05, "adaptive", True, "edge", "R3"),  # Robo reciprocates feelings
    ("I'm feeling tired today", 0.9, 0.05, "adaptive", True, "edge", "R3"),
    ("thank you robo", 0.9, 0.05, "adaptive", True, "edge", "R3"),
    ("I'm not happy", 0.9, 0.05, "adaptive", True, "cloud", "R4-cloud-negation"),   # don't celebrate
    ("I'm happy, now stop", 0.9, 0.05, "adaptive", True, "edge", "R1"),             # stop still wins
    ("don't wave", 0.9, 0.05, "adaptive", True, "cloud", "R4-cloud-negation"),
    ("don't dance", 0.9, 0.05, "adaptive", True, "cloud", "R4-cloud-negation"),
    ("say goodbye", 0.9, 0.05, "adaptive", False, "none", "R5"),    # offline: never guess
    ("look left", 0.9, 0.05, "adaptive", False, "edge", "R3"),     # offline still works
    ("don't wave", 0.9, 0.05, "edge", False, "edge", "edge-only"), # baseline acts naively
    ("imitate me", 0.9, 0.05, "adaptive", True, "cloud", "R4-cloud-vision"),   # needs the camera
    ("copy what I'm doing", 0.9, 0.05, "adaptive", True, "cloud", "R4-cloud-vision"),
    ("what am I holding?", 0.9, 0.05, "adaptive", True, "cloud", "R4-cloud-vision"),
    ("look at me", 0.9, 0.05, "adaptive", True, "cloud", "R4-cloud-vision"),
    ("imitate me", 0.9, 0.05, "adaptive", False, "none", "R5-offline-vision"),
    ("stop copying me", 0.9, 0.05, "adaptive", True, "edge", "R1"),            # stop still wins
]


def main():
    fails = 0
    for text, acts, understood in PARSE_CASES:
        got = parse(text)
        ok = got == (acts, understood)
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  parse({text!r}) -> {got}")
    # stop sound-alikes count only right after the robot's name ("Robo shop." was "stop")
    for text, addressed, rule in [("shop", True, "R1"), ("shop", False, "R4"), ("let's go shop", False, "R4-skip")]:
        d = decide_after_edge(text, 0.7, 0.05, "adaptive", True, addressed=addressed)
        ok = d["rule"].startswith(rule)
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  soundalike {text!r} addressed={addressed} -> {d['rule']}")
    ok = split_wake("Robyn, wave your hands.", ["robin", "robyn", "robot"]) == (True, "wave your hands")
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'}  name variant 'Robyn' accepted")
    # addressed by name ("Robo, tell me a joke"): clearly meant for the robot, so it may use the cloud
    for text, addressed, route in [("tell me a joke", True, "cloud"), ("tell me a joke", False, "none")]:
        d = decide_after_edge(text, 0.9, 0.05, "adaptive", True, addressed=addressed)
        ok = d["route"] == route
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  addressed={addressed!s:5} {text!r} -> {d['route']} {d['rule']}")
    for text, conf, nsp, mode, net, route, rule in DECIDE_CASES:
        d = decide_after_edge(text, conf, nsp, mode, net)
        ok = d["route"] == route and d["rule"].startswith(rule)
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {mode:8} net={net!s:5} {text!r:22} -> {d['route']:5} {d['rule']}")
    names = ["robin", "robo", "robot"]
    for text, want in [
        ("Robin, look left.", (True, "look left")),
        ("Hey robot, dance for me!", (True, "dance for me")),
        ("look left, robin", (True, "look left")),
        ("Robin.", (True, "")),                          # name only -> wait for the command
        ("Hello, Robin, dance.", (True, "dance")),        # greeting before the name
        ("Okay hello robin, wave", (True, "wave")),
        ("Hello Robin.", (True, "")),
        ("hello there, the robot is cool", (False, "hello there the robot is cool")),
        ("can you please robin dance for me", (True, "can you please dance for me")),  # made-up name mid-sentence
        ("I think robin should wave", (True, "i think should wave")),
        ("look left", (False, "look left")),            # not addressed -> ignore
        ("the robot is cool though", (False, "the robot is cool though")),  # name mid-sentence
        ("roboticist", (False, "roboticist")),          # not the whole word
    ]:
        got = split_wake(text, names)
        ok = got == want
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  split_wake({text!r}) -> {got}")
    for text, want in [("stop", True), ("wait, stop!", True), ("ruko!", True), ("ruk jao", True), ("look left", False)]:
        ok = is_stop(text) == want
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  is_stop({text!r}) -> {is_stop(text)}")

    for text, reply in [("dance for me", "Let's dance!"), ("look left", "Looking left.")]:
        got = decide_after_edge(text, 0.9, 0.05, "adaptive", True)["reply"]
        ok = got == reply
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  reply for {text!r} -> {got!r}")
    print(f"\n{'ALL PASSED' if not fails else f'{fails} FAILED'}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
