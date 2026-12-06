"""
Scheduler v1 (rules) - decides WHICH TIER handles each voice command.

This file has no network, model or hardware code, so it can be unit-tested
and explained on a slide. server.py calls decide_after_edge() once the edge
tier (faster-whisper) has produced a transcript.

Tiers
    device : ESP32 on-device keyword model     (planned - needs the new INMP441)
    edge   : laptop, faster-whisper + keyword grammar   (fast, works offline)
    cloud  : Gemini                              (slow, understands anything)

Rules, in priority order (adaptive mode)
    R1 SAFETY      "stop"/"halt"/"wait"/... anywhere -> ["stop"] at the edge, at once.
                   Never waits for the network, even at low confidence (fail-safe).
    R2 NO SPEECH   empty transcript or Whisper says "no speech" -> do nothing.
                   (Stops the cloud from hallucinating commands out of noise.)
    R3 EDGE        every word is understood by the grammar AND confidence is high
                   -> run the parsed actions at the edge.
    R4 CLOUD       anything else (unknown words, negation, low confidence)
                   -> send to the cloud, if the network is up - but the cloud is
                   "expensive": only if the words look like a robot command, or the
                   robot was addressed by name. Chatter ("happy monday") is dropped.
    R5 OFFLINE     network down -> do nothing and say so (never guess).
"""

import re

ALLOWED_ACTIONS = [
    "stop", "center", "look_left", "look_right",
    "raise_arm", "lower_arm", "wave", "nod",               # *_arm / wave = the robot's RIGHT arm
    "raise_left_arm", "lower_left_arm",                    # the LEFT arm
    "raise_arms", "lower_arms", "wave_both",               # both arms
]

# Includes Hindi "ruko"/"ruk jao" and Telugu "aagu"/"aapu" (typed text, or when Whisper catches them)
STOP_RE = re.compile(r"\b(stop|stopp?ed|halt|freeze|wait|enough|emergency|ruko|ruk\s?jao|aagu|aapu)\b")
NEGATION_RE = re.compile(r"\b(don'?t|do not|dont|never|not|no)\b")
# What Whisper sometimes hears for a short "stop" (seen in the logs: "Robo shop.")
STOP_SOUNDALIKES = {"shop", "top", "stab", "stub", "stopp", "stock"}

# R4 gate: words that suggest a phrase is meant as a robot command. Without one of
# these (and without being addressed by name), a phrase the edge can't parse is
# treated as background talk and never sent to the cloud.
COMMAND_HINT_RE = re.compile(
    r"\b(look\w*|turn\w*|face|wav\w*|nod\w*|raise|lift|lower|drop|put|say|greet\w*|show|"
    r"danc\w*|shake|spin|swing|flap|celebrat\w*|party|move|point\w*|act|bow|"
    r"left|right|arms?|hands?|head|hello|hi|bye|goodbye|yes|please|robot|robo|robin|robbie|robby|"
    r"feel\w*|thanks?|love|awesome|amazing)\b")
# (Bare emotion words like "happy" are not hints: "Happy Monday everyone!" is chatter.
#  "I'm happy" / "I'm sad" are caught by the feelings rows in TRICKS instead.)

# (pattern, actions). Order does not matter: matches are sorted by position.
GRAMMAR = [
    (r"\blook\w*\s+around\b", ["look_left", "look_right", "center"]),
    (r"\b(?:look|turn|face|go|head)\w*\s+(?:to\s+)?(?:the\s+|your\s+)?left\b|^left$", ["look_left"]),
    (r"\b(?:look|turn|face|go|head)\w*\s+(?:to\s+)?(?:the\s+|your\s+)?right\b|^right$", ["look_right"]),
    (r"\b(?:center|centre|reset)\b|\bstraight(?:\s+ahead)?\b|\bface\s+forward\b|\blook\s+forward\b", ["center"]),
    # One arm (singular "arm"/"hand"; "right" is optional - it's the default arm)
    (r"\bwav(?:e|es|ing)(?:\s+(?:your\s+|the\s+|a\s+)?(?:right\s+)?(?:hand|arm))?\b"
     r"|\bsay\s+(?:hi|hello)(?:\s+to\s+(?:the\s+|my\s+|our\s+)?\w+)?\b|^(?:hi|hello)$", ["wave"]),   # "say hello to the judges"
    (r"\bnod(?:s|ding)?\b|\bsay\s+yes\b|^yes$", ["nod"]),
    (r"\b(?:raise|lift)\s+(?:up\s+)?(?:the\s+|your\s+)?(?:right\s+)?(?:arm|hand)\b|\b(?:right\s+)?(?:arm|hand)\s+up\b"
     r"|\bput\s+(?:your\s+|the\s+)?(?:right\s+)?(?:arm|hand)\s+up\b|^up$", ["raise_arm"]),
    (r"\b(?:lower|drop)\s+(?:the\s+|your\s+)?(?:right\s+)?(?:arm|hand)\b|\b(?:right\s+)?(?:arm|hand)\s+down\b"
     r"|\bput\s+(?:your\s+|the\s+)?(?:right\s+)?(?:arm|hand)\s+down\b|^down$", ["lower_arm"]),
    # The left arm
    (r"\b(?:raise|lift)\s+(?:up\s+)?(?:the\s+|your\s+)?left\s+(?:arm|hand)\b|\bleft\s+(?:arm|hand)\s+up\b"
     r"|\bput\s+(?:your\s+|the\s+)?left\s+(?:arm|hand)\s+up\b", ["raise_left_arm"]),
    (r"\b(?:lower|drop)\s+(?:the\s+|your\s+)?left\s+(?:arm|hand)\b|\bleft\s+(?:arm|hand)\s+down\b"
     r"|\bput\s+(?:your\s+|the\s+)?left\s+(?:arm|hand)\s+down\b", ["lower_left_arm"]),
    # Both arms (plural "arms"/"hands")
    (r"\b(?:raise|lift|put)\s+(?:up\s+)?(?:both\s+(?:your\s+)?|your\s+|the\s+)?(?:arms|hands)(?:\s+up)?\b"
     r"|\b(?:both\s+)?(?:arms|hands)\s+up\b|\bhands\s+in\s+the\s+air\b|\bhooray\b", ["raise_arms"]),
    (r"\b(?:lower|drop|put)\s+(?:both\s+(?:your\s+)?|your\s+|the\s+)?(?:arms|hands)(?:\s+down)?\b"
     r"|\b(?:both\s+)?(?:arms|hands)\s+down\b", ["lower_arms"]),
    (r"\bwav(?:e|es|ing)\s+(?:with\s+)?(?:both\s+(?:your\s+)?|your\s+|the\s+)?(?:hands|arms)\b|\bwave\s+both\b", ["wave_both"]),
]

# Tricks: named sequences of the basic moves above. The ESP32 runs an action list in
# order, so a new trick needs no firmware change - just a row here.
TRICKS = [
    # (name, pattern, actions, OLED reply). The names are also given to the cloud model.
    ("dance", r"\b(?:do\s+(?:a\s+)?)?danc(?:e|ing)\b",
     ["look_left", "wave", "look_right", "wave_both", "nod", "center"], "Let's dance!"),
    ("shake head (no)", r"\bshake\s+(?:your\s+|the\s+)?head\b",
     ["look_left", "look_right", "look_left", "look_right", "center"], "Nope!"),
    ("celebrate", r"\bcelebrat(?:e|ion)\b|\bparty\b",
     ["raise_arms", "nod", "wave_both", "lower_arms"], "Woohoo!"),
    ("windmill (arms take turns)",
     r"\bwindmill\b|\bhelicopter\b|\b(?:spin|swing|flap)\s+(?:your\s+|the\s+)?(?:arm|hand)s?\b",
     ["raise_arm", "lower_arm", "raise_left_arm", "lower_left_arm"] * 2, "Wheee!"),
    # Reacting to how you feel - Robo reciprocates
    ("share joy (you're happy)",
     r"\b(?:i'?m|i am|feeling|feel)\s+(?:so\s+|very\s+|really\s+)?(?:happy|excited|great|good)\b"
     r"|\bhaving\s+(?:so\s+much\s+|a\s+lot\s+of\s+)?fun\b|\b(?:yay|woohoo|awesome)\b",
     ["wave_both", "nod", "raise_arms", "lower_arms"], "Yay! Me too!"),
    ("comfort (you're sad)",
     r"\b(?:i'?m|i am|feeling|feel)\s+(?:so\s+|very\s+|really\s+|a\s+bit\s+)?(?:sad|upset|tired|down|lonely)\b"
     r"|\b(?:i'?m|i am|feeling)\s+not\s+(?:so\s+|very\s+)?(?:happy|good|okay|ok|well|fine)\b",
     ["nod", "center"], "Aww, I'm here for you"),
    ("cheer up (you're bored)", r"\b(?:i'?m|i am|feeling)\s+(?:so\s+|very\s+|really\s+)?bored\b",
     ["look_left", "wave", "look_right", "wave_both", "nod", "center"], "Let's dance!"),
    ("say thanks (compliment)",
     r"\bthank(?:s|\s+you)\b|\bgood\s+(?:job|boy|robot)\b|\bwell\s+done\b|\b(?:i\s+)?love\s+you\b"
     r"|\byou(?:'re|\s+are)\s+(?:so\s+|very\s+)?(?:awesome|cool|the\s+best|amazing|cute)\b",
     ["nod", "wave"], "Thank you!"),
]
TRICK_REPLIES = {tuple(actions): reply for _, _, actions, reply in TRICKS}
GRAMMAR = [(re.compile(p), a) for p, a in GRAMMAR + [(p, a) for _, p, a, _ in TRICKS]]

# Words that may appear around a command without changing its meaning.
# Any OTHER leftover word means "the edge does not fully understand this".
FILLER = {
    "please", "can", "could", "would", "will", "you", "robot", "buddy", "hey",
    "ok", "okay", "the", "your", "to", "a", "now", "and", "then", "me", "at",
    "just", "kindly", "go", "it", "up", "for", "us", "also", "too", "quickly",
    "let's", "lets", "do", "robo", "robin", "robbie", "robby", "both",
    "i", "i'm", "im", "so", "really", "very", "today", "oh", "wow", "much",   # feelings talk
}

CONF_MIN = 0.55          # edge confidence needed to act without the cloud
CHATTER_MIN_WORDS = 3    # R4 gate: phrases this long with no command words are not sent up
NO_SPEECH_MAX = 0.6      # Whisper no_speech_prob above this = treat as noise

EDGE_REPLIES = {
    "stop": "Stopped.", "center": "Looking ahead.", "look_left": "Looking left.",
    "look_right": "Looking right.", "raise_arm": "Arm up!", "lower_arm": "Arm down.",
    "wave": "Hello!", "nod": "Yes!",
    "raise_left_arm": "Left arm up!", "lower_left_arm": "Arm down.",
    "raise_arms": "Hooray!", "lower_arms": "Arms down.", "wave_both": "Hello hello!",
}


def is_stop(text: str) -> bool:
    return bool(STOP_RE.search(normalise(text)))


COMMON_NAMES = {"robot"}   # wake names that are also everyday words


def split_wake(text: str, names) -> tuple:
    """Hands-free mode: was the robot addressed by name, at the start ("hey robin, look left")
    or at the end ("look left, robin")? Returns (addressed, rest of the command)."""
    t = normalise(text)
    alt = "|".join(re.escape(normalise(n)) for n in names if normalise(n))
    if not alt:
        return True, t
    m = re.match(rf"^(?:(?:hey|hi|hello|helo|hallo|ok|okay|yo|oh|so|please|excuse me|hey there)\s+){{0,2}}(?:{alt})\b\s*(.*)$", t)
    if m:
        return True, m.group(1).strip()
    m = re.match(rf"^(.*?)\s*\b(?:{alt})$", t)
    if m:
        return True, m.group(1).strip()
    # Names ("robin", "robo") count anywhere in the sentence: nobody says them by
    # accident. Everyday words like "robot" only count at the start or end, otherwise every
    # "the robot is cool" from the audience would be treated as a command.
    unique = "|".join(re.escape(normalise(n)) for n in names
                      if normalise(n) and normalise(n) not in COMMON_NAMES)
    if unique:
        m = re.search(rf"\b(?:{unique})\b", t)
        if m:
            return True, re.sub(r"\s+", " ", t[:m.start()] + " " + t[m.end():]).strip()
    return False, t


def edge_reply(actions) -> str:
    """Short OLED text for actions run at the edge."""
    return TRICK_REPLIES.get(tuple(actions)) or EDGE_REPLIES.get(actions[0], "OK")


def normalise(text: str) -> str:
    text = text.lower().replace("’", "'")
    text = re.sub(r"[^a-z' ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse(text: str):
    """Keyword grammar used by the edge tier.

    Returns (actions, fully_understood). fully_understood is False if any
    word is left over that is not a command or a filler word.
    """
    t = normalise(text)
    if not t:
        return [], False

    hits = []
    for rx, acts in GRAMMAR:
        for m in rx.finditer(t):
            hits.append((m.start(), m.end(), acts))
    hits.sort(key=lambda h: (h[0], -(h[1] - h[0])))

    actions, covered, last_end = [], [], -1
    for start, end, acts in hits:
        if start < last_end:          # overlaps a longer/earlier match
            continue
        actions.extend(acts)
        covered.append((start, end))
        last_end = end

    leftover = t
    for start, end in reversed(covered):
        leftover = leftover[:start] + " " + leftover[end:]
    extra = [w for w in leftover.split() if w not in FILLER]
    return actions[:8], (len(actions) > 0 and not extra)


# Requests that need the camera: copy my pose, or say what you see. Rule R4-cloud-vision sends
# them to the cloud with one camera frame (only when the client has a camera).
VISION_RE = re.compile(
    r"\b(imitate|copy|mirror|mimic|do (?:what|as) i do|do the same|"
    r"what am i (?:doing|holding|wearing|showing)|what (?:do|can) you see|can you see|"
    r"look at (?:me|this)|what is this|what's this|who am i)\b")


def wants_vision(text: str) -> bool:
    return bool(VISION_RE.search(normalise(text)))


def decide_after_edge(transcript, confidence, no_speech_prob, mode, network_up, addressed=False):
    """Decision after the edge tier has transcribed the audio.

    Returns a dict:
        route   : "edge" (act now) | "cloud" (call the cloud) | "none" (do nothing)
        actions : actions to run if route == "edge"
        rule    : which rule fired (for logs and slides)
        reply   : short text for the OLED
    addressed: the robot was called by name (hands-free mode), so the phrase is clearly
               meant for it even without command words.
    """
    t = normalise(transcript)
    actions, understood = parse(t)

    # R1 SAFETY - in every mode that has an edge tier
    if STOP_RE.search(t):
        return {"route": "edge", "actions": ["stop"], "rule": "R1-safety-stop", "reply": "Stopped."}
    # ...including words Whisper hears instead of "stop" ("Robo shop."), but only when the
    # robot was just addressed by name, so ordinary talk about shops doesn't freeze it.
    if addressed and t in STOP_SOUNDALIKES:
        return {"route": "edge", "actions": ["stop"], "rule": "R1-safety-stop-soundalike", "reply": "Stopped."}

    if mode == "edge":
        # Baseline "always edge": run whatever the grammar finds, no gating.
        if actions:
            return {"route": "edge", "actions": actions, "rule": "edge-only",
                    "reply": edge_reply(actions)}
        return {"route": "none", "actions": [], "rule": "edge-only-no-match",
                "reply": "Sorry, I can't do that"}

    # adaptive
    if not t or no_speech_prob > NO_SPEECH_MAX:
        return {"route": "none", "actions": [], "rule": "R2-no-speech", "reply": "Didn't catch that"}

    # Vision: "imitate me" can't be done from words alone, so it always needs the cloud
    if wants_vision(t):
        if network_up:
            return {"route": "cloud", "actions": [], "rule": "R4-cloud-vision", "reply": "Let me see..."}
        return {"route": "none", "actions": [], "rule": "R5-offline-vision", "reply": "I need the internet to see"}

    if understood and confidence >= CONF_MIN and not NEGATION_RE.search(t):
        return {"route": "edge", "actions": actions, "rule": "R3-edge-confident",
                "reply": edge_reply(actions)}

    # R4 gate. Short phrases still go up: they are often misheard commands that the cloud
    # rescues from the audio ("Dope." was "stop"). Longer sentences with no command words
    # are background talk - and in testing the cloud invented actions for them
    # ("Happy Monday!" -> raise_arm), so skipping them saves quota AND false actions.
    if (not addressed and not actions and len(t.split()) >= CHATTER_MIN_WORDS
            and not COMMAND_HINT_RE.search(t)):
        return {"route": "none", "actions": [], "rule": "R4-skip-not-a-command",
                "reply": "Not a robot command"}

    if network_up:
        why = ("negation" if NEGATION_RE.search(t)
               else "unknown-words" if not understood
               else "low-confidence")
        return {"route": "cloud", "actions": [], "rule": f"R4-cloud-{why}", "reply": ""}

    return {"route": "none", "actions": [], "rule": "R5-offline", "reply": "Offline: say it simply"}


def clean(result: dict) -> dict:
    """Never trust model output: keep only allowed actions, cap the list."""
    actions = [a for a in result.get("actions", []) if a in ALLOWED_ACTIONS][:8]
    if "stop" in actions:
        actions = ["stop"]
    return {
        "transcript": str(result.get("transcript", ""))[:200],
        "actions": actions,
        "reply": str(result.get("reply", ""))[:40],
    }
