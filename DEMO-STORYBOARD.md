# Demo Video Storyboard — GoneeeeBot New Pool Scout (≤3:00)

Prepared 11 Dec 2026 evening (ahead of the 12 Dec storyboard slot in CONCEPT.md §4).
Assembly: 13 Dec by Gone from real bot screenshots + voiceover (user decision 6 Dec).
Language: English voiceover + on-screen captions (judges are international).
Hard rules: never show the CoinGecko API key, .env contents, bot token, or wallet data
in any frame; every number on screen must be traceable to a real run; end card states
"Data by CoinGecko API — Not financial advice."

## Scenes

| # | Time | Visual (real screenshot / screen) | Voiceover (EN) |
|---|------|-----------------------------------|----------------|
| 1 | 0:00–0:15 | Title card: "GoneeeeBot — New Pool Scout" + CryptoNite channel header | "Every day, hundreds of new Solana pools launch. Most are noise, some are traps. New Pool Scout screens them before you ever see them." |
| 2 | 0:15–0:40 | Terminal: `python3 scout.py` running, candidate count printing | "It pulls the newest Solana pools — created in the last 24 hours — from CoinGecko's megafilter, then enriches each candidate with Token Info, pool data, and recent trades." |
| 3 | 0:40–1:05 | README hard-filters section / a dropped pool with its recorded reason | "Hard risk filters drop anything that fails: mint or freeze authority still active, honeypot signals, NSFW, thin liquidity. Every drop keeps its reason." |
| 4 | 1:05–1:40 | One real Telegram card, zoomed: score, numbered reasons, risks, GeckoTerminal link | "Survivors get a transparent score from 0 to 100. Every component shows its points, its number, and the exact API field it came from — a judge can audit any score back to CoinGecko data." |
| 5 | 1:40–2:05 | Telegram: `/scout` command → top-5 cards reply | "On demand, anyone can run /scout in Telegram and get the top five passing pools as cards." |
| 6 | 2:05–2:30 | CryptoNite channel: a real daily brief (e.g. 11 Dec, 5 pools, top score LAMBO 47) | "And every morning at 8 a.m. Jakarta time, the daily brief posts automatically to the CryptoNite channel — deduped, so no pool is ever reported twice." |
| 7 | 2:30–2:50 | README setup block: clone → cp .env.example → run (key value never shown) | "It's Python standard library only — nothing to install. Clone, add your own CoinGecko key, run." |
| 8 | 2:50–3:00 | End card: repo URL (once published) + "Data by CoinGecko API · Not financial advice" | "New Pool Scout. Screening with receipts — not financial advice." |

## Assets to capture 13 Dec (real, no mockups)
- [ ] Terminal run of `python3 scout.py` (fresh numbers; redact nothing — it prints no key)
- [ ] `/scout` reply in Telegram (top-5 cards)
- [ ] One daily-brief post already in @CallFragment (11 Dec brief is usable as-is)
- [ ] README hard-filters + scoring sections (from the public repo once published)
- [ ] Voiceover recorded from the script above; captions burned in

## Timing check
VO script ≈ 230 words ≈ 1:35–1:50 at normal pace, leaving breathing room for
screen dwell inside the 3:00 cap (50% rule target: ≤2:30 finished cut).
