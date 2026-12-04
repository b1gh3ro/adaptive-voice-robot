# Build log: teaching a cardboard robot when to ask the cloud

*by Mohammed Saad, final-year B.E. CSE (Honors), UCE Osmania University*

This is the messy, honest diary of my final-year major project:
**Adaptive Edge-Cloud Processing of Voice Commands for Low-Cost Robots.**

The short version: I'm building a small desk robot (an ESP32, a couple of servos and an OLED face) that you talk to. Every voice command can be handled in one of three places: on the robot, on my laptop, or in the cloud. A scheduler decides which one, command by command. And no matter what, **"stop" never waits for the internet.**

The long version is below, including the parts where things caught fire. Figuratively. Mostly.

![The OLED in voice mode: Listening, Sending audio to server, Sorry, try again](images/oled-voice-mode.gif)
