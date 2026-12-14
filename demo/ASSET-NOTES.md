# Demo final cut — asset and deviation notes

Final file: `goneeeebot-new-pool-scout-demo.mp4` (1920×1080).

## Real assets and traceability

- Fresh terminal run saved as `assets/scout-run-2026-12-13.txt`: 20 candidates enriched, 4 passed hard filters. Scene 2 uses those counts; Scene 3 uses actual dropped examples and reasons from the same run; Scene 4 uses the actual top card from that run (Heartbeat Cat, score 28/100) with its recorded reasons, risks, and GeckoTerminal-link statement.
- Scene 5 lists the actual top five pools/scores from the 11 Dec daily brief recorded in `scout_state.json`: LAMBO 47, SHARDS 43, UOF 35, LION MUSK 25, LION MUSK 21 (two distinct pools).
- Scene 6 uses the 13 Dec daily-brief log: 20 enriched, 7 passed, 7 cards sent to the channel, top score Vetocat 41/100. Dedup count 24 comes from `scout_state.json` after that run.
- Scenes 3 and 7 render README hard-filter/setup content. No API key value, `.env` contents, bot token, or wallet data is shown; setup only names `.env.example`, `.env`, and `chmod 600 .env`.
- Title/end cards follow `DESIGN.md` tokens. End card carries “Data by CoinGecko API · Not financial advice.”

## Deviations from storyboard

- `/scout` was not triggered and no `/scout` screenshot is claimed, to avoid spamming Telegram. Scene 5 VO was minimally changed to: “On demand, /scout returns the top five passing pools as Telegram cards like these.” The visual is actual daily-brief pool/score data, not a fabricated command bubble. Code/README confirm `/scout` returns the top five passing pools.
- Telegram material is rendered as readable data panels from actual run/log/state records rather than phone screenshots, because the Bot API cannot retrieve the already-posted channel card text by message ID and the public Telegram page did not expose it to the text fetcher. No numbers were invented or altered.
- Public repo is not published yet, so the end card has no repo URL. Scene 7 says the public repository link is in the submission; insert the real clone URL after publication and re-export if desired.
- Planned duration is 2:12 (target ≤2:30, hard cap 3:00). Voiceover was synthesized in one English TTS call, then scene dwell was added between speech segments; captions are burned in.
- Dedup wording was corrected to “best-effort dedup against repeat reports” to match the README at-least-once delivery limitation, rather than claiming a pool can never be reported twice.
- Rendered panels are labeled as actual output/card text/README excerpts where applicable; they are not presented as phone screenshots.

## Verification

- Measured final: 132.033 seconds (2:12.03), 1920×1080, 30 fps H.264, AAC 48 kHz mono, 3,824,276 bytes. Full-file decode passed.
- Integrated loudness measured about -17.2 LUFS, true peak about -1.45 dBTP.
- Representative frames from all eight scenes were extracted and visually inspected; captions are burned in and readable without covering the main panels. Scene 4 was re-encoded static after inspection caught a pan cropping the right panel/link.
- Text-pattern scan of assets/captions/notes found no CoinGecko key value, Telegram bot-token pattern, email, or home path. Frame inspection found no API key, `.env` contents, bot token, or wallet data. The only address-like string is the public GeckoTerminal pool link from the actual card.
- Gemini CLI and Codex CLI reviewed the final checklist. Both flagged the `/scout` demonstration boundary and the need to distinguish the 11 Dec and 13 Dec brief data from the fresh 13 Dec scout run. Applied fix: Scene 5 now explicitly labels the actual 11 Dec top five and states `/scout` was not triggered here; Scenes 2 and 6 label their actual run/log/state context and dates. Gemini also suggested removing “top five” from VO because the fresh run passed four; not applied because the visual top five is explicitly the 11 Dec brief and code/README confirm `/scout` returns up to the top five passing pools.
- SHA-256: `d6688f6ddcbf3b35d42897d67ebfadd7c038853c1fa87ac15e389e540daa1201`.
