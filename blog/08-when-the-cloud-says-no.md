# 8. Cloud failures and fallback

From `decision_log.csv`, 4 Dec, 21:36–21:44:

| Time | Model | Result |
|---|---|---|
| 21:36 | Gemini 2.5 Flash | OK (7.9 s) |
| 21:36–21:39 | same | 504 DEADLINE_EXCEEDED ×3 |
| 21:41–21:43 | Flash-Lite | 404 (retired for new users) |
| 21:44 | suggested replacement | 503, OK (5.5 s), 503 |

503 means the service is overloaded; quota exhaustion is 429. On every failure the robot took no action and displayed "Cloud failed: say it simply", while edge commands and "stop" continued to work.

**Fallback added:** `ask_cloud()` tries a second model on 503/504/429/404 and stops immediately on 400/401/403. The answering model is logged.

→ [Post 9: Body and routines](09-it-has-a-body.md)
