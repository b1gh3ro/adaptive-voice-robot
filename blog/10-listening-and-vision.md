# 10. Better listening, and a camera

*6–7 Dec 2026*

This post covers the changes made the day before the review: the robot was renamed, hands-free listening was rebuilt, and the laptop webcam was added for face following, look-to-talk and imitation.

![Robin turning its head to follow a face](images/robin-face-follow.gif)

## Renamed to Robin
"Hello, Robo, dance." was ignored, because the name was only accepted at the start or end of a sentence, and "Hello" came first. Two changes:
- Greetings before the name ("hello", "hey", "okay") are skipped.
- A name that isn't an everyday word is accepted anywhere in the sentence. "Robot" is still only accepted at the start or end, so "the robot is cool" is not treated as a command.

The robot was then renamed **Robin**. Whisper heard it as "Robbie", "Robyn" and "robbing", so those are accepted as well.

## Listening
Problems found while testing:
- Anything said while the server was working or the robot was talking was lost, because the microphone was paused.
- Quiet speech did not start a recording.
- A short pause split "Robin… dance" into two phrases.

Changes:
- The microphone runs on its own thread and never stops.
- Replies are spoken on a separate thread, so the robot listens while it talks. Anything heard while it is talking is ignored unless it is "stop", so it can be interrupted but does not react to its own voice.
- The speech threshold went from 250 to 150, and a phrase now ends after 800 ms of quiet instead of 600 ms.
- After the robot answers, the next phrase within 8 seconds does not need the name.

## Vision
The laptop webcam stands in for an on-robot camera, the same way the laptop microphone stands in for the broken INMP441.

The first version used OpenCV's Haar cascades (Viola–Jones). Detection flickered and lost faces that were slightly turned. It was replaced with **YuNet**, a small neural face detector included with OpenCV (a 230 KB model, 30+ frames per second on the CPU). YuNet also returns the positions of the eyes and nose.

Three features use it:

| Feature | How it works |
|---|---|
| Look-to-talk | If the nose is centred between the eyes, the person is facing the camera. If a close face (within about 1.5 m) was facing it while a phrase was spoken, the phrase counts as addressed, without the name. |
| Face following | The nearest face's horizontal position is converted to a head angle and sent to a new ESP32 endpoint, `/track`. The laptop filters it (median of 5, 4° dead zone); the ESP32 moves the servo towards it in small steps so it glides. Tracking pauses during actions and for 5 s after "stop". |
| "Imitate me" | Copying a pose needs more than face detection, so a new scheduler rule, R4-cloud-vision, sends one camera frame and the request to Gemini. The answer goes through the same action whitelist as every other cloud answer, and "stop" is never sent to the cloud. |

The YuNet model file is in `server/models/`, and `python gaze.py` opens a camera test window.

## Tests
84 scheduler tests now pass, including 6 for the vision rule. The cloud fallback tests are unchanged.

## Limitations
- The camera is on the laptop, not the robot, so face following is only accurate when the laptop sits directly behind the robot.
- Imitation is from a single frame, not continuous. Continuous imitation needs a pose-keypoint model (MediaPipe or YOLO-pose) and is planned.
- Look-to-talk can be triggered by people who look at the robot while talking to each other.
