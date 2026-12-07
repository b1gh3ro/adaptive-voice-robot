/*
 * Voice node firmware - MVP (adaptive edge-cloud; the server picks the tier)
 * Major Project: Self-Improving Low-Cost Quadruped Robot with Reinforcement-Learned Locomotion and Adaptive Edge–Cloud Voice Intelligence
 * (Phase 1: voice node on the prototype robot)
 *
 * Flow: press BOOT button -> record 2 s of audio from INMP441 ->
 *       POST raw audio to the FastAPI server -> receive JSON actions ->
 *       move servos and show the result on the OLED.
 *
 * Board:     ESP32 Dev Module (38-pin NodeMCU-32)
 * Libraries (Arduino Library Manager):
 *   - ESP32Servo         (Kevin Harrington)
 *   - Adafruit SSD1306   (+ Adafruit GFX, installed with it)
 *   - ArduinoJson        (Benoit Blanchon, v7)
 *
 * Uses the legacy I2S driver (driver/i2s.h). It works on ESP32 Arduino
 * core 2.0.x and still compiles on core 3.x (with a deprecation warning).
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <WebServer.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <ESP32Servo.h>
#include <ArduinoJson.h>
#include "driver/i2s.h"

// ---------------- EDIT secrets.h ----------------
// Copy secrets.example.h to secrets.h and fill in your Wi-Fi and laptop IP.
// secrets.h is in .gitignore so the password never reaches GitHub.
#include "secrets.h"
// -------------------------------------------------

// Pins (see README wiring table)
#define I2S_SCK_PIN   26   // INMP441 SCK
#define I2S_WS_PIN    25   // INMP441 WS
#define I2S_SD_PIN    33   // INMP441 SD
#define OLED_SDA_PIN  21
#define OLED_SCL_PIN  22
#define SERVO_PAN_PIN 18   // servo 1: "head" (look left / right)
#define SERVO_ARM_PIN 19   // servo 2: the robot's RIGHT arm (wave / raise / lower)
#define SERVO_ARM2_PIN 23  // servo 3: the robot's LEFT arm (mounted mirrored on the other side)
#define BUTTON_PIN    0    // the BOOT button on the dev board

// Servo limits: 0 and 180 can push an MG90S into its end stop (buzzing, heat).
#define ARM_REST      15   // arm down. Raise if the arm still buzzes at rest
#define ARM_UP        160  // arm up. Lower if it buzzes when raised
// Left arm: mirror-mounted, so its angles run the other way. If it points UP at rest
// after flashing, swap these two numbers.
#define ARM2_REST     165
#define ARM2_UP       20

// Audio settings
#define SAMPLE_RATE     16000
#define RECORD_SECONDS  2
#define NUM_SAMPLES     (SAMPLE_RATE * RECORD_SECONDS)
#define MIC_SHIFT       11     // lower = louder (must be 9 or more). Try 10-13 if too quiet/clipped
#define I2S_PORT        I2S_NUM_0
// L/R tied to GND = left channel. Some core versions swap channels:
// if the peak level is always 0, change this to I2S_CHANNEL_FMT_ONLY_RIGHT
#define MIC_CHANNEL     I2S_CHANNEL_FMT_ONLY_LEFT
#define MIC_SILENT_PEAK 50     // a peak below this means the mic is not sending audio

// BOOT button: must be held LOW this long to count (stops false triggers)
#define BUTTON_HOLD_MS  80

Adafruit_SSD1306 display(128, 64, &Wire, -1);
Servo panServo;
Servo armServo;    // right arm
Servo armServo2;   // left arm
int16_t* audioBuffer = nullptr;
bool micOk = false;   // set by setupMic(); voice mode is skipped if the mic failed
WebServer web(80);   // lets the laptop send actions directly (laptop-mic mode)

// ---------- Animated face (OLED) ----------
// Two rounded eyes + a one-line caption (tier and latency, or status).
// Moods are plain ints (not an enum) so Arduino's auto-generated prototypes compile.
const uint8_t MOOD_NORMAL = 0, MOOD_HAPPY = 1, MOOD_STERN = 2, MOOD_THINK = 3,
              MOOD_SLEEPY = 4, MOOD_SURPRISED = 5, MOOD_CONFUSED = 6;
uint8_t mood = MOOD_NORMAL;
int8_t lookX = 0;                 // +1 = robot's left (viewer's right), -1 = robot's right
int8_t glanceX = 0;               // short idle glances
String caption = "";
unsigned long moodUntil = 0;      // a temporary mood ends at this time (0 = keep)
unsigned long textUntil = 0;      // a text screen from show() stays up until this time
unsigned long nextBlink = 3000, blinkEnd = 0, nextGlance = 7000, glanceEnd = 0;
unsigned long lastActivity = 0;
bool blinking = false;

void drawEye(int cx, int cy, int w, int h, uint8_t m, bool leftEye) {
  int x = cx - w / 2, y = cy - h / 2;
  int r = (w < h ? w : h) / 3;
  display.fillRoundRect(x, y, w, h, r, SSD1306_WHITE);
  if (m == MOOD_HAPPY) {          // cut the bottom away: ^ ^
    display.fillRoundRect(x - 2, y + h / 2, w + 4, h, r, SSD1306_BLACK);
  } else if (m == MOOD_STERN) {   // slanted brows
    if (leftEye) display.fillTriangle(x, y - 1, x + w, y - 1, x + w, y + h / 2, SSD1306_BLACK);
    else         display.fillTriangle(x, y - 1, x + w, y - 1, x, y + h / 2, SSD1306_BLACK);
  }
}

void drawFace(bool closed) {
  display.clearDisplay();
  int dx = (lookX + glanceX) * 14, dy = 0, w = 30, h = 34;
  if (mood == MOOD_THINK)     { dx = 10; dy = -8; h = 24; }
  if (mood == MOOD_SLEEPY)    { h = 8; dy = 6; }
  if (mood == MOOD_SURPRISED) { w = 34; h = 40; }
  if (caption.length() > 21) dy -= 4;            // two-line caption: lift the eyes a little
  int cy = 26 + dy;
  if (closed && mood != MOOD_SLEEPY) {
    display.fillRect(40 + dx - w / 2, cy - 2, w, 4, SSD1306_WHITE);
    display.fillRect(88 + dx - w / 2, cy - 2, w, 4, SSD1306_WHITE);
  } else {
    drawEye(40 + dx, cy, w, h, mood, true);
    if (mood == MOOD_CONFUSED) drawEye(88 + dx, cy + h / 4, w, h / 2, MOOD_NORMAL, false);  // one squint
    else                       drawEye(88 + dx, cy, w, h, mood, false);
  }
  drawCaption();
  display.display();
}

// Bottom text: one centred line, or two if it is longer than 21 characters.
void drawCaption() {
  String l1 = caption, l2 = "";
  if (caption.length() > 21) {
    int cut = caption.lastIndexOf(' ', 21);       // break at a space if possible
    if (cut < 1) cut = 21;
    l1 = caption.substring(0, cut);
    l2 = caption.substring(cut);
    l2.trim();
    if (l2.length() > 21) l2 = l2.substring(0, 21);
  }
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  if (l2.length()) {
    display.fillRect(0, 46, 128, 18, SSD1306_BLACK);   // keep the text readable over the eyes
    display.setCursor((128 - (int)l1.length() * 6) / 2, 47);
    display.print(l1);
    display.setCursor((128 - (int)l2.length() * 6) / 2, 56);
    display.print(l2);
  } else {
    display.setCursor((128 - (int)l1.length() * 6) / 2, 56);
    display.print(l1);
  }
}

// Show the robot's reply first, then (after 3 s) the tier and latency.
String captionNext = "";
unsigned long captionSwapAt = 0;

void sayThen(const String& reply, const String& after) {
  if (reply.length()) { caption = reply; captionNext = after; captionSwapAt = millis() + 3000; }
  else                { caption = after; captionSwapAt = 0; }
}

// ---------- Body language (small moves around where the head points) ----------
#define IDLE_HEAD_MOVES 1   // 0 = the head stays still when idle (only the eyes move)
int panPos = 90;            // where the head is supposed to point (set by actions)
int trackTarget = -1;       // face tracking: where the head is gliding to (-1 = not tracking)
unsigned long lastTrackAt = 0;  // when the laptop last sent a face position

void setPan(int angle) { panPos = angle; panServo.write(angle); }

// Quick little head shake around the current direction ("hmm?" / "no")
void headShake(int amp, int times, int ms) {
  for (int i = 0; i < times; i++) {
    panServo.write(constrain(panPos + amp, 0, 180)); delay(ms);
    panServo.write(constrain(panPos - amp, 0, 180)); delay(ms);
  }
  panServo.write(panPos);
}

// Change the expression now. holdMs > 0: go back to normal after that long.
void setFace(uint8_t m, unsigned long holdMs = 0) {
  if (mood == MOOD_SLEEPY && m != MOOD_SLEEPY) panServo.write(panPos);   // wake up: straighten head
  mood = m;
  moodUntil = holdMs ? millis() + holdMs : 0;
  textUntil = 0;
  lastActivity = millis();
  drawFace(false);
}

// Called from loop(): blinking, idle glances, mood timeouts, falling asleep.
void faceTick() {
  unsigned long now = millis();
  if (textUntil && now < textUntil) return;      // a text screen is showing
  bool redraw = false;
  if (textUntil) { textUntil = 0; redraw = true; }
  if (moodUntil && now >= moodUntil) { mood = MOOD_NORMAL; moodUntil = 0; redraw = true; }
  if (captionSwapAt && now >= captionSwapAt) { caption = captionNext; captionSwapAt = 0; redraw = true; }
  if (mood == MOOD_NORMAL && now - lastActivity > 60000) {
    mood = MOOD_SLEEPY; redraw = true;
    panServo.write(constrain(panPos + 8, 0, 180));            // dozing: head droops to one side
  }
  if (!blinking && now >= nextBlink) { blinking = true; blinkEnd = now + 130; drawFace(true); return; }
  if (blinking && now >= blinkEnd) { blinking = false; nextBlink = now + random(2500, 6000); redraw = true; }
  if (mood == MOOD_NORMAL && lookX == 0 && glanceX == 0 && now >= nextGlance && now - lastTrackAt > 3000) {
    glanceX = random(0, 2) ? 1 : -1; glanceEnd = now + 700; redraw = true;
    if (IDLE_HEAD_MOVES && random(0, 3) == 0) panServo.write(panPos + glanceX * 10);  // sometimes the head follows
  }
  if (glanceX != 0 && now >= glanceEnd) {
    glanceX = 0; nextGlance = now + random(5000, 11000); redraw = true;
    panServo.write(panPos);
  }
  if (redraw) drawFace(false);
}

// ---------- OLED text screens (status and errors) ----------
// Stays up for 3 s, then the face comes back. Set textUntil = 0xFFFFFFFF to keep it.
void show(const String& line1, const String& line2 = "", const String& line3 = "") {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println(line1);
  display.println();
  display.println(line2);   // long text wraps automatically
  display.println();
  display.println(line3);
  display.display();
  textUntil = millis() + 3000;
  Serial.println("[OLED] " + line1 + " | " + line2 + " | " + line3);
}

// ---------- I2S microphone ----------
void setupMic() {
  i2s_config_t config = {
    .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX),
    .sample_rate = SAMPLE_RATE,
    .bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT,      // INMP441 sends 24-bit data in 32-bit frames
    .channel_format = MIC_CHANNEL,                     // see MIC_CHANNEL above
    .communication_format = I2S_COMM_FORMAT_STAND_I2S,
    .intr_alloc_flags = ESP_INTR_FLAG_LEVEL1,
    .dma_buf_count = 8,
    .dma_buf_len = 256,
    .use_apll = false,
    .tx_desc_auto_clear = false,
    .fixed_mclk = 0
  };
  i2s_pin_config_t pins = {
    // Keep as NO_CHANGE: if left at 0, the driver may route the I2S master
    // clock to GPIO0, which is the BOOT button pin used for voice mode.
    .mck_io_num = I2S_PIN_NO_CHANGE,
    .bck_io_num = I2S_SCK_PIN,
    .ws_io_num = I2S_WS_PIN,
    .data_out_num = I2S_PIN_NO_CHANGE,
    .data_in_num = I2S_SD_PIN
  };
  if (i2s_driver_install(I2S_PORT, &config, 0, NULL) != ESP_OK ||
      i2s_set_pin(I2S_PORT, &pins) != ESP_OK) {
    Serial.println("I2S setup FAILED - voice mode will not work");
    show("Mic setup failed", "Text mode still works");
    delay(2000);
    return;
  }
  i2s_zero_dma_buffer(I2S_PORT);
  micOk = true;
}

// True only if BOOT has been held down for BUTTON_HOLD_MS (debounced)
bool buttonPressed() {
  static unsigned long lowSince = 0;
  if (digitalRead(BUTTON_PIN) == LOW) {
    if (lowSince == 0) lowSince = millis();
    if (millis() - lowSince >= BUTTON_HOLD_MS) {
      lowSince = 0;
      return true;
    }
  } else {
    lowSince = 0;
  }
  return false;
}

// Records NUM_SAMPLES 16-bit samples into audioBuffer, returns the peak level
int32_t recordAudio() {
  const int CHUNK = 256;
  int32_t raw[CHUNK];
  size_t bytesRead = 0;

  // Throw away stale audio: the DMA buffers fill up while we wait for BOOT,
  // and the mic outputs junk right after it wakes up (~200 ms total)
  for (int i = 0; i < 12; i++) {
    i2s_read(I2S_PORT, raw, sizeof(raw), &bytesRead, portMAX_DELAY);
  }

  // Step 1, DC blocker: removes the INMP441's constant offset.
  // Step 2, 120 Hz high-pass (2nd-order Butterworth, fs = 16 kHz): removes the
  // slow 3-10 Hz pressure swings (breath / air on the mic hole) that were
  // 25x louder than speech and clipped the audio into "static".
  // Speech lives above ~150 Hz, so nothing useful is lost.
  const float B0 = 0.96722698f, B1 = -1.93445397f, B2 = 0.96722698f;
  const float A1 = -1.93337963f, A2 = 0.93552831f;
  float hx1 = 0, hx2 = 0, hy1 = 0, hy2 = 0;
  float prevIn = 0, prevOut = 0;
  bool first = true;
  const float scale = 1.0f / (1 << (MIC_SHIFT - 8));
  int64_t dcSum = 0;

  int written = 0;
  int32_t peak = 0;
  while (written < NUM_SAMPLES) {
    i2s_read(I2S_PORT, raw, sizeof(raw), &bytesRead, portMAX_DELAY);
    int got = bytesRead / sizeof(int32_t);
    for (int i = 0; i < got && written < NUM_SAMPLES; i++) {
      float x = (float)(raw[i] >> 8);          // 24-bit sample
      dcSum += (int32_t)x;
      if (first) { prevIn = x; first = false; }
      float y = x - prevIn + 0.995f * prevOut;  // remove DC, keep speech
      prevIn = x;
      prevOut = y;

      float h = B0 * y + B1 * hx1 + B2 * hx2 - A1 * hy1 - A2 * hy2;
      hx2 = hx1; hx1 = y;
      hy2 = hy1; hy1 = h;

      int32_t s = (int32_t)(h * scale);
      if (s > 32767) s = 32767;
      if (s < -32768) s = -32768;
      if (abs(s) > peak) peak = abs(s);
      audioBuffer[written++] = (int16_t)s;
    }
  }
  // Peak near 0 = wiring problem; peak at 32767 often = too loud (raise MIC_SHIFT)
  Serial.printf("Recorded %d samples, peak level %ld, DC offset %ld\n",
                written, (long)peak, (long)(dcSum / written));
  return peak;
}

// ---------- Action queue: keep listening while moving ----------
// Requests only QUEUE actions; loop() runs them one by one. While a move is running,
// waitMs() keeps answering the web server, so a new command can interrupt it, and
// "stop" freezes the robot immediately - even in the middle of a dance.
String actionQueue = "";        // comma-separated actions still to do
bool abortMove = false;         // set when a new command arrives during a move
bool acting = false;            // an action is running right now
unsigned long trackQuietUntil = 0;  // face tracking leaves the head alone until then

bool waitMs(unsigned long ms) { // returns true if the current move should be abandoned
  unsigned long t0 = millis();
  while (millis() - t0 < ms) {
    web.handleClient();
    if (abortMove) return true;
    delay(5);
  }
  return false;
}

void stopNow() {
  actionQueue = "";
  abortMove = true;
  lookX = 0;
  setFace(MOOD_STERN, 2500);
  setPan(90);
  armServo.write(ARM_REST);
  armServo2.write(ARM2_REST);
  trackQuietUntil = millis() + 5000;   // stop means hold still: no face tracking for 5 s
  trackTarget = -1;
  Serial.println("STOP (interrupts everything)");
}

// Queue a comma-separated action list. "stop" anywhere = stop right now.
void queueActions(const String& actions) {
  if (("," + actions + ",").indexOf(",stop,") >= 0) { stopNow(); return; }
  actionQueue = actions;        // a new command replaces the routine in progress
  abortMove = true;
}

// ---------- Robot actions ----------
// Must match ALLOWED_ACTIONS in server/scheduler.py
void doAction(const String& action) {
  Serial.println("Action: " + action);
  if (action == "stop" || action == "center") {
    lookX = 0;
    if (action == "stop") setFace(MOOD_STERN, 2500); else setFace(MOOD_NORMAL);
    setPan(90);
    armServo.write(ARM_REST);
    armServo2.write(ARM2_REST);
  } else if (action == "look_left") {
    lookX = 1; setFace(MOOD_NORMAL);      // eyes follow the head
    setPan(150);
  } else if (action == "look_right") {
    lookX = -1; setFace(MOOD_NORMAL);
    setPan(30);
  } else if (action == "raise_arm") {
    setFace(MOOD_HAPPY, 2000);
    armServo.write(ARM_UP);
  } else if (action == "lower_arm") {
    setFace(MOOD_NORMAL);
    armServo.write(ARM_REST);
  } else if (action == "wave") {
    setFace(MOOD_HAPPY, 2500);
    for (int i = 0; i < 3; i++) {
      armServo.write(ARM_UP); if (waitMs(300)) return;
      armServo.write(100);    if (waitMs(300)) return;
    }
    armServo.write(ARM_REST);
  } else if (action == "raise_left_arm") {
    setFace(MOOD_HAPPY, 2000);
    armServo2.write(ARM2_UP);
  } else if (action == "lower_left_arm") {
    setFace(MOOD_NORMAL);
    armServo2.write(ARM2_REST);
  } else if (action == "raise_arms") {          // both arms up: "hooray!"
    setFace(MOOD_HAPPY, 2500);
    armServo.write(ARM_UP);
    armServo2.write(ARM2_UP);
  } else if (action == "lower_arms") {
    setFace(MOOD_NORMAL);
    armServo.write(ARM_REST);
    armServo2.write(ARM2_REST);
  } else if (action == "wave_both") {           // two-handed wave, arms in turn
    setFace(MOOD_HAPPY, 2500);
    for (int i = 0; i < 3; i++) {
      armServo.write(ARM_UP);  armServo2.write((ARM2_UP + ARM2_REST) / 2); if (waitMs(300)) return;
      armServo.write(100);     armServo2.write(ARM2_UP);                  if (waitMs(300)) return;
    }
    armServo.write(ARM_REST);
    armServo2.write(ARM2_REST);
  } else if (action == "nod") {
    setFace(MOOD_HAPPY, 2000);
    for (int i = 0; i < 2; i++) {
      panServo.write(70);  if (waitMs(250)) return;
      panServo.write(110); if (waitMs(250)) return;
    }
    lookX = 0;
    setPan(90);
  } else {
    Serial.println("Unknown action, ignored");
    return;
  }
  waitMs(400);  // give the servo time to reach the position (still listening)
}

// ---------- Send audio or text, get actions ----------
// mode: "audio" sends the recorded clip to /infer; "text" sends typed text to /infer_text
void sendToServer(const String& mode, const String& text = "") {
  if (WiFi.status() != WL_CONNECTED) {
    show("No Wi-Fi", "Reconnecting...");
    WiFi.reconnect();
    return;
  }

  caption = "Thinking...";
  setFace(MOOD_THINK);
  unsigned long t0 = millis();

  HTTPClient http;
  int code;
  if (mode == "audio") {
    http.begin(String(SERVER_BASE) + "/infer");
    http.setTimeout(20000);
    http.addHeader("Content-Type", "application/octet-stream");
    http.addHeader("X-Sample-Rate", String(SAMPLE_RATE));
    code = http.POST((uint8_t*)audioBuffer, NUM_SAMPLES * sizeof(int16_t));
  } else {
    http.begin(String(SERVER_BASE) + "/infer_text");
    http.setTimeout(20000);
    http.addHeader("Content-Type", "text/plain");
    code = http.POST(text);
  }
  String body = http.getString();
  http.end();

  unsigned long roundTrip = millis() - t0;
  Serial.printf("HTTP %d in %lu ms: %s\n", code, roundTrip, body.c_str());

  if (code != 200) {
    show("Server error", "HTTP " + String(code), "Is server.py running?");
    return;
  }

  JsonDocument doc;
  if (deserializeJson(doc, body)) {
    show("Bad reply", "Could not parse JSON");
    return;
  }

  String transcript = doc["transcript"] | "";
  String reply = doc["reply"] | "";
  String tier = doc["tier"] | "cloud";   // which tier the scheduler picked
  String tierInfo = tier + " " + String(roundTrip) + " ms";
  Serial.println("Heard: \"" + transcript + "\"  reply: " + reply);
  sayThen(reply, tierInfo);

  JsonArray list = doc["actions"].as<JsonArray>();
  if (list.size() == 0) {
    setFace(MOOD_CONFUSED, 2500);  // nothing to do: silence, offline, cloud failed
    headShake(12, 2, 140);         // "hmm?"
    return;
  }
  String csv = "";
  for (JsonVariant a : list) {
    if (csv.length()) csv += ",";
    csv += a.as<String>();
  }
  queueActions(csv);               // same queue as laptop-mic mode; "stop" happens right now
}

// ---------- Laptop-mic mode ----------
// The laptop records your voice, gets actions from the server, then calls
//   http://<esp32-ip>/do?a=wave,nod&t=<transcript>
void handleDo() {
  String actions = web.arg("a");
  String transcript = web.arg("t");
  String tierInfo = web.arg("k");     // e.g. "edge 420ms" - which tier decided
  String reply = web.arg("r");        // e.g. "Hello there!" - what the robot "says"
  web.send(200, "text/plain", "ok");   // reply first so the laptop isn't kept waiting
  if (web.arg("m") == "listen") {      // hands-free: name heard, waiting for the command
    caption = reply.length() ? reply : "Yes?";
    captionNext = "";                  // clear it when the listening window ends
    captionSwapAt = millis() + 6000;
    setFace(MOOD_SURPRISED, 6000);
    panServo.write(constrain(panPos - 8, 0, 180)); delay(120);   // perk up
    panServo.write(panPos);
    return;
  }
  Serial.println("Heard (laptop): \"" + transcript + "\"  " + tierInfo + "  -> " + actions + "  says: " + reply);
  sayThen(reply, tierInfo.length() ? tierInfo : transcript);
  if (actions.length() == 0) {
    setFace(MOOD_CONFUSED, 2500);      // nothing to do: silence, offline, cloud failed
    headShake(12, 2, 140);             // "hmm?"
    return;
  }

  queueActions(actions);               // loop() runs them; "stop" happens right now
}

// ---------- Face tracking: the laptop camera sends /track?deg=<30..150> a few times a second
// The head turns towards the person. Ignored while an action runs, and for a moment after one,
// so commands (and "stop") always win over tracking.
void handleTrack() {
  web.send(200, "text/plain", "ok");
  if (!web.hasArg("deg") || acting || actionQueue.length() || millis() < trackQuietUntil) return;
  trackTarget = constrain(web.arg("deg").toInt(), 30, 150);   // loop() glides the head there
  if (mood == MOOD_SLEEPY) setFace(MOOD_NORMAL);      // someone is here: wake up
  lastActivity = lastTrackAt = millis();
  int8_t eyes = trackTarget > 105 ? 1 : (trackTarget < 75 ? -1 : 0);   // the eyes lead the head
  if (eyes != lookX) { lookX = eyes; drawFace(false); }
}

// Called from loop(): move the head smoothly towards trackTarget (fast when far, slow when close),
// so it glides instead of jumping between the positions the camera sends.
unsigned long nextTrackStep = 0;
void trackTick() {
  if (trackTarget < 0 || acting || actionQueue.length() || millis() < nextTrackStep) return;
  nextTrackStep = millis() + 20;                       // 50 steps a second
  int diff = trackTarget - panPos;
  if (diff == 0) return;
  int step = constrain(abs(diff) / 4, 1, 6);           // ease in: big gap = bigger steps
  setPan(panPos + (diff > 0 ? step : -step));
}

// ---------- Wi-Fi (keeps retrying, so the hotspot can be switched on after the robot) ----------
bool wifiUp = false, webStarted = false;
unsigned long nextWifiTry = 0;

void checkWifi() {
  bool connected = WiFi.status() == WL_CONNECTED;
  if (connected && !wifiUp) {                      // just connected (or reconnected)
    bool firstTime = !webStarted;
    if (!webStarted) { web.on("/do", handleDo); web.on("/track", handleTrack); web.begin(); webStarted = true; }
    Serial.println("Ready! IP: " + WiFi.localIP().toString());
    caption = "IP " + WiFi.localIP().toString();   // stays until the first command
    setFace(MOOD_HAPPY, 1500);                     // hello!
    if (firstTime) {                               // a little wave when it first comes online
      armServo.write(ARM_REST + 70); delay(250);
      armServo.write(ARM_REST + 30); delay(250);
      armServo.write(ARM_REST + 70); delay(250);
      armServo.write(ARM_REST);
    }
  }
  if (!connected && wifiUp) {                      // lost it
    caption = "Wi-Fi lost, retrying";
    setFace(MOOD_CONFUSED);
  }
  if (!connected && millis() >= nextWifiTry) {     // try again every 10 s
    Serial.println("Connecting to Wi-Fi: " + String(WIFI_SSID));
    WiFi.disconnect();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    nextWifiTry = millis() + 10000;
  }
  wifiUp = connected;
}

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON_PIN, INPUT_PULLUP);

  Wire.begin(OLED_SDA_PIN, OLED_SCL_PIN);
  if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("OLED not found - check wiring (continuing without it)");
  }
  show("Booting...");

  panServo.setPeriodHertz(50);
  armServo.setPeriodHertz(50);
  armServo2.setPeriodHertz(50);
  panServo.attach(SERVO_PAN_PIN, 500, 2400);
  armServo.attach(SERVO_ARM_PIN, 500, 2400);
  armServo2.attach(SERVO_ARM2_PIN, 500, 2400);
  doAction("center");

  audioBuffer = (int16_t*)malloc(NUM_SAMPLES * sizeof(int16_t));
  if (!audioBuffer) {
    show("Out of memory!");
    while (true) delay(1000);
  }

  setupMic();

  show("Connecting Wi-Fi", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 15000) {
    delay(300);
  }
  randomSeed(micros());
  if (WiFi.status() != WL_CONNECTED) {
    // Diagnose: list the networks the ESP32 can actually see (it only sees 2.4 GHz).
    // Security: 3 = WPA2 (works), 4 = WPA/WPA2 (works), 6 = WPA3 only (often fails), 7 = WPA2/WPA3
    int n = WiFi.scanNetworks();
    bool seen = false;
    Serial.printf("Could not join \"%s\" (status %d). Networks I can see:\n", WIFI_SSID, (int)WiFi.status());
    for (int i = 0; i < n; i++) {
      Serial.printf("  %-24s  ch %2d  signal %4d dBm  security %d\n", WiFi.SSID(i).c_str(),
                    (int)WiFi.channel(i), (int)WiFi.RSSI(i), (int)WiFi.encryptionType(i));
      if (WiFi.SSID(i) == WIFI_SSID) seen = true;
    }
    WiFi.scanDelete();
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    show("Wi-Fi not joined:", WIFI_SSID,
         seen ? "Seen: check password/WPA2" : "Not seen: 2.4GHz? Retrying");
    textUntil = 0xFFFFFFFF;                          // keep this on screen until connected
    nextWifiTry = millis() + 10000;
  }
  checkWifi();                                       // connected: start the web server, show the IP
}

void loop() {
  checkWifi();          // reconnects automatically if the hotspot appears later
  web.handleClient();   // LAPTOP-MIC MODE: actions sent from laptop_mic.py
  faceTick();           // blink, glance, mood timeouts
  trackTick();          // face tracking: glide the head towards the person

  // Run queued actions one at a time. While each one moves, waitMs() keeps
  // listening, so "stop" or a new command can cut in.
  if (actionQueue.length()) {
    int comma = actionQueue.indexOf(',');
    String next = comma < 0 ? actionQueue : actionQueue.substring(0, comma);
    actionQueue = comma < 0 ? "" : actionQueue.substring(comma + 1);
    next.trim();
    abortMove = false;
    if (next.length()) {
      acting = true;
      trackTarget = -1;                   // the action owns the head now
      doAction(next);
      acting = false;
      trackQuietUntil = millis() + 2500;  // let the move be seen before following faces again
    }
  }

  // TEXT MODE (no mic needed): type a command in Serial Monitor and press Enter
  if (Serial.available()) {
    String typed = Serial.readStringUntil('\n');
    typed.trim();
    if (typed.length() > 0) {
      Serial.println("You typed: " + typed);
      sendToServer("text", typed);
    }
  }

  // VOICE MODE: press BOOT and speak
  if (micOk && buttonPressed()) {
    caption = "Listening...";
    setFace(MOOD_SURPRISED);
    int32_t peak = recordAudio();
    if (peak < MIC_SILENT_PEAK) {
      // Don't waste a cloud call on silence/wiring faults
      show("Mic silent?", "Peak " + String(peak), "Check wires/channel");
      delay(2000);
    } else {
      sendToServer("audio");
    }
    // wait for button release so one press = one command
    while (digitalRead(BUTTON_PIN) == LOW) delay(10);
    delay(200);
  }
  delay(10);
}
