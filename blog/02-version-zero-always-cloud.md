# 2. Always-cloud baseline

**Setup.** ESP32 web server driving two servos (head pan, arm) and an OLED; a FastAPI server forwards audio to Gemini 2.5 Flash, which returns JSON (`transcript`, `actions`, `reply`). Actions are restricted to 8 names (`stop`, `center`, `look_left`, `look_right`, `raise_arm`, `lower_arm`, `wave`, `nod`); `clean()` discards anything else.

**Integration issues resolved:**
- PowerShell environment syntax (`$env:MOCK="1"`, not `MOCK=1`); environment variables are per terminal.
- The server must run in Windows, not WSL, to be reachable from the ESP32; on this laptop `127.0.0.1:8000` is answered by another service, so the LAN IP is used.
- A floating BOOT button triggered recordings in a loop (fixed later with debouncing).
- Laptop-microphone and serial text modes were added as alternative inputs.

![Silent recordings sent to the cloud in a loop](images/silent-audio-loop.png)

**Latency.** First end-to-end command: ~7,000 ms. Disabling Gemini's thinking and making the server non-blocking reduced it to ~1,800 ms.

![Heard 'wave your hand', 7065 ms](images/first-success-7-seconds.png)
![After the fixes: 1781 ms and 1714 ms](images/after-fix-1-8-seconds.png)

**Day log (`latency_log.csv`, 240 requests):** 194 failed because the API key was not set, 3 returned 503, 2 had no network, 41 succeeded. Successful requests: median 3.4 s, worst 45.6 s.

→ [Post 3: Related work](03-is-this-original.md)
