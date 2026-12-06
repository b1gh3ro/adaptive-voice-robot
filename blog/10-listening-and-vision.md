# 10. Listening and vision

**Wake word.** The robot was renamed Robin. Greetings before the name are skipped, and names that are not everyday words are accepted anywhere in the sentence; "robot" is accepted only at the start or end. Common mishearings ("Robbie", "Robyn") are accepted.

**Listening:**
- Audio capture runs on its own thread and never pauses.
- Replies are spoken on a separate thread; while the robot is talking only "stop" is accepted.
- Threshold max(150, 3 × background); a phrase ends after 800 ms of quiet.
- For 8 s after a reply, the name is not required.

**Vision** (laptop webcam; on-robot camera planned). Face detection uses YuNet, OpenCV's CNN face detector (230 KB model, 30+ fps on CPU), which replaced Haar cascades because they flickered on turned faces.

![Robin following a face](images/robin-face-follow.gif)

| Feature | Method |
|---|---|
| Look-to-talk | Nose centred between the eyes = facing the camera; a close face (≲1.5 m) facing it during a phrase counts as addressed |
| Face following | Face position → head angle (median of 5, 4° dead zone) → ESP32 `/track`; the firmware eases the servo; paused during actions and for 5 s after "stop" |
| Imitation | Rule R4-cloud-vision sends one frame and the request to Gemini; output filtered by `clean()`; "stop" never sent to the cloud |

**Tests:** 84 scheduler tests (6 for vision), all passing.

**Limitations:** the camera is not on the robot, so following is accurate only with the laptop directly behind it; imitation uses a single frame; look-to-talk can be triggered by people looking at the robot while talking to each other.
