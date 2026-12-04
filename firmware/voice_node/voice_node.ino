/*
 * Voice node firmware - MVP (adaptive edge-cloud; the server picks the tier)
 * Major Project: Adaptive Edge-Cloud Processing of Voice Commands for Low-Cost Robots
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
#define SERVO_ARM_PIN 19   // servo 2: "arm" (wave / raise / lower)
#define BUTTON_PIN    0    // the BOOT button on the dev board

// Servo limits: 0 and 180 can push an MG90S into its end stop (buzzing, heat).
#define ARM_REST      15   // arm down. Raise if the arm still buzzes at rest
#define ARM_UP        160  // arm up. Lower if it buzzes when raised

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
Servo armServo;
int16_t* audioBuffer = nullptr;
bool micOk = false;   // set by setupMic(); voice mode is skipped if the mic failed
WebServer web(80);   // lets the laptop send actions directly (laptop-mic mode)

// ---------- OLED helper ----------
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

// ---------- Robot actions ----------
// Must match ALLOWED_ACTIONS in server/scheduler.py
void doAction(const String& action) {
  Serial.println("Action: " + action);
  if (action == "stop" || action == "center") {
    panServo.write(90);
    armServo.write(ARM_REST);
  } else if (action == "look_left") {
    panServo.write(150);
  } else if (action == "look_right") {
    panServo.write(30);
  } else if (action == "raise_arm") {
    armServo.write(ARM_UP);
  } else if (action == "lower_arm") {
    armServo.write(ARM_REST);
  } else if (action == "wave") {
    for (int i = 0; i < 3; i++) {
      armServo.write(ARM_UP); delay(300);
      armServo.write(100); delay(300);
    }
    armServo.write(ARM_REST);
  } else if (action == "nod") {
    for (int i = 0; i < 2; i++) {
      panServo.write(70); delay(250);
      panServo.write(110); delay(250);
    }
    panServo.write(90);
  } else {
    Serial.println("Unknown action, ignored");
    return;
  }
  delay(400);   // give the servo time to reach the position
}

// ---------- Send audio or text, get actions ----------
// mode: "audio" sends the recorded clip to /infer; "text" sends typed text to /infer_text
void sendToServer(const String& mode, const String& text = "") {
  if (WiFi.status() != WL_CONNECTED) {
    show("No Wi-Fi", "Reconnecting...");
    WiFi.reconnect();
    return;
  }

  show("Thinking...", mode == "audio" ? "Sending audio to server" : "\"" + text + "\"");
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
  show("Heard:", "\"" + transcript + "\"", tierInfo);

  for (JsonVariant a : doc["actions"].as<JsonArray>()) {
    String action = a.as<String>();
    doAction(action);
    if (action == "stop") break;   // stop ends the sequence immediately
  }

  if (reply.length() > 0) {
    show("Done", reply, tierInfo);
  }
}

// ---------- Laptop-mic mode ----------
// The laptop records your voice, gets actions from the server, then calls
//   http://<esp32-ip>/do?a=wave,nod&t=<transcript>
void handleDo() {
  String actions = web.arg("a");
  String transcript = web.arg("t");
  String tierInfo = web.arg("k");     // e.g. "edge 420ms" - which tier decided
  show("Heard (laptop):", "\"" + transcript + "\"",
       tierInfo.length() ? tierInfo : actions);
  web.send(200, "text/plain", "ok");   // reply first so the laptop isn't kept waiting

  int start = 0;
  while (start < (int)actions.length()) {
    int comma = actions.indexOf(',', start);
    if (comma < 0) comma = actions.length();
    String action = actions.substring(start, comma);
    action.trim();
    if (action.length() > 0) {
      doAction(action);
      if (action == "stop") break;
    }
    start = comma + 1;
  }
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
  panServo.attach(SERVO_PAN_PIN, 500, 2400);
  armServo.attach(SERVO_ARM_PIN, 500, 2400);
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
  if (WiFi.status() == WL_CONNECTED) {
    web.on("/do", handleDo);
    web.begin();
    show("Ready!", "Press BOOT and speak", "IP: " + WiFi.localIP().toString());
  } else {
    show("Wi-Fi failed", "Check SSID/password");
  }
}

void loop() {
  web.handleClient();   // LAPTOP-MIC MODE: actions sent from laptop_mic.py

  // TEXT MODE (no mic needed): type a command in Serial Monitor and press Enter
  if (Serial.available()) {
    String typed = Serial.readStringUntil('\n');
    typed.trim();
    if (typed.length() > 0) {
      Serial.println("You typed: " + typed);
      sendToServer("text", typed);
      show("Ready!", "Type a command or press BOOT");
    }
  }

  // VOICE MODE: press BOOT and speak
  if (micOk && buttonPressed()) {
    show("Listening...", "Speak now (2 s)");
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
    show("Ready!", "Press BOOT and speak");
  }
  delay(10);
}
