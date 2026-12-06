"""
Look-to-talk and face following: the webcam watches for faces.
If someone is looking at the robot while they speak, the phrase counts as addressed to it,
so the name ("Robin, ...") isn't needed. The nearest face also steers the robot's head.

Face detector: YuNet (OpenCV's built-in neural face detector, 2023; model file ~230 KB in
models/, runs on the CPU at 30+ frames/s). It gives each face's box plus 5 landmarks
(eyes, nose, mouth corners), so "looking at me" is measured from the head's angle:
  - the nose sits between the eyes when you face the camera; turned away = nose off-centre
  - size check: the face must be big enough, i.e. the person is close (about 1.5 m or less),
    so people in the background don't count.
If the model file is missing it falls back to OpenCV's older Haar cascades (Viola-Jones).

Run on its own to test the camera:   python gaze.py
"""

import threading
import time
from pathlib import Path

MIN_FACE_FRACTION = 0.12     # face width / frame width: smaller = further away = ignored
MAX_YAW = 0.25               # nose offset from the eye midpoint / eye distance: bigger = turned away
HOLD_S = 1.0                 # a look still counts this long after the face turns away
YUNET = Path(__file__).with_name("models") / "face_detection_yunet_2023mar.onnx"
W, H = 320, 240              # detection size (frames are shrunk to this)


class Gaze:
    def __init__(self, camera: int = 0, show: bool = False):
        import cv2
        self.cv2 = cv2
        self.cap = cv2.VideoCapture(camera, cv2.CAP_DSHOW) if hasattr(cv2, "CAP_DSHOW") else cv2.VideoCapture(camera)
        if not self.cap.isOpened():
            raise RuntimeError(f"camera {camera} could not be opened")
        self.yunet = None
        if YUNET.exists() and hasattr(cv2, "FaceDetectorYN"):
            self.yunet = cv2.FaceDetectorYN.create(str(YUNET), "", (W, H), 0.7)
        else:
            self.face = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
            self.eyes = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")
        self.detector = "YuNet" if self.yunet else "Haar cascades"
        self.show = show
        self.last_seen = 0.0         # last time someone was looking at the robot
        self.seen_since = None       # start of the current look (None = nobody looking)
        self.looks = []              # (start, end) of recent looks, to match against phrases
        self.face_x = 0.0            # nearest face: -1 = left edge of the image, +1 = right edge
        self.face_time = 0.0         # when a face was last seen at all (for tracking)
        self.frame = None            # latest camera frame (for "imitate me")
        self.lock = threading.Lock()
        threading.Thread(target=self._run, daemon=True).start()

    def _faces(self, small):
        """-> list of (x, y, w, h, facing) for every face in the small frame."""
        cv2 = self.cv2
        out = []
        if self.yunet:
            _, faces = self.yunet.detect(small)
            for f in faces if faces is not None else []:
                x, y, w, h = (int(v) for v in f[:4])
                rex, rey, lex, ley, nx = f[4], f[5], f[6], f[7], f[8]
                eye_dist = max(abs(lex - rex), 1.0)
                yaw = (nx - (rex + lex) / 2) / eye_dist      # 0 = facing the camera
                out.append((x, y, w, h, abs(yaw) < MAX_YAW))
                if self.show:
                    for px, py in ((rex, rey), (lex, ley), (nx, f[9])):
                        cv2.circle(small, (int(px), int(py)), 2, (255, 255, 0), -1)
            return out
        grey = cv2.equalizeHist(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
        for (x, y, w, h) in self.face.detectMultiScale(grey, 1.1, 4, minSize=(22, 22)):
            top = grey[y: y + h // 2 + h // 8, x: x + w]           # eyes are in the upper half
            eyes = self.eyes.detectMultiScale(top, 1.1, 4, minSize=(w // 8, w // 8))
            out.append((x, y, w, h, len(eyes) >= 2))
        return out

    def _looking(self, frame) -> bool:
        cv2 = self.cv2
        small = cv2.resize(frame, (W, H))
        faces = self._faces(small)
        if faces:
            x, y, w, h, _ = max(faces, key=lambda f: f[2])      # the nearest (biggest) face
            self.face_x = (x + w / 2) / (W / 2) - 1
            self.face_time = time.time()
        found = False
        for (x, y, w, h, facing) in faces:
            ok = facing and w >= W * MIN_FACE_FRACTION           # facing it, and close enough
            found = found or ok
            if self.show:
                cv2.rectangle(small, (x, y), (x + w, y + h), (0, 255, 0) if ok else (0, 0, 255), 2)
        if self.show:
            cv2.imshow("Robin sees (q to hide)", small)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                self.show = False
                cv2.destroyAllWindows()
        return found

    def _run(self) -> None:
        while True:
            ok, frame = self.cap.read()
            if not ok:
                time.sleep(0.2)
                continue
            self.frame = frame
            now = time.time()
            if self._looking(frame):
                with self.lock:
                    if self.seen_since is None:
                        self.seen_since = now
                    self.last_seen = now
            elif self.seen_since is not None and now - self.last_seen > HOLD_S:
                with self.lock:
                    self.looks = [l for l in self.looks if now - l[1] < 30] + [(self.seen_since, self.last_seen)]
                    self.seen_since = None
            time.sleep(0.01)

    def snapshot(self):
        """The latest camera frame as JPEG bytes, or None."""
        if self.frame is None:
            return None
        ok, buf = self.cv2.imencode(".jpg", self.frame, [self.cv2.IMWRITE_JPEG_QUALITY, 80])
        return buf.tobytes() if ok else None

    def looking_now(self) -> bool:
        return time.time() - self.last_seen < HOLD_S

    def looked_during(self, start: float, end: float) -> bool:
        """Was someone looking at the robot for part of [start, end]? (the phrase's timing)"""
        with self.lock:
            spans = list(self.looks)
            if self.seen_since is not None:
                spans.append((self.seen_since, self.last_seen))
        return any(s <= end and e + HOLD_S >= start for s, e in spans)



TRACK_GAIN = 35          # degrees of head turn from the image centre to its edge (webcam FOV is ~70)


def follow_face(gaze: Gaze, esp: str, flip: bool = False, gain: float = TRACK_GAIN) -> None:
    """Background thread: turn the robot's head towards the nearest face (ESP32 /track?deg=).
    The camera is fixed next to the robot, so the face's left-right position in the image maps
    to a head angle. The laptop only sends WHERE to look (filtered, ~8 times a second); the
    ESP32 glides the servo there smoothly. The firmware ignores it while an action runs."""
    import urllib.request

    def run():
        recent, sent, centred, seen_at = [], None, True, 0.0
        while True:
            time.sleep(0.12)
            if gaze.face_time > seen_at:                  # a new detection
                seen_at = gaze.face_time
                recent = (recent + [gaze.face_x])[-5:]
                x = sorted(recent)[len(recent) // 2]      # median of the last 5: ignores glitches
                x = -x if flip else x
                target = int(round(90 - x * gain))        # face on the image's right = robot's right
                centred = False
            elif not centred and time.time() - seen_at > 4:
                target, centred, recent = 90, True, []    # nobody there: face forward again
            else:
                continue                                  # face lost briefly: hold still
            if sent is None or abs(target - sent) >= 4:   # dead zone: no twitching when you sit still
                try:
                    urllib.request.urlopen(f"http://{esp}/track?deg={target}", timeout=0.4).read()
                    sent = target
                except Exception:
                    pass                                  # robot busy or offline: try next time

    threading.Thread(target=run, daemon=True).start()


if __name__ == "__main__":
    g = Gaze(show=True)
    print("Detector:", g.detector)
    print("Look at the camera (green box = looking, red = face but not facing). Ctrl+C to quit.")
    was = None
    try:
        while True:
            now = g.looking_now()
            if now != was:
                print("LOOKING at Robin" if now else "not looking")
                was = now
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
