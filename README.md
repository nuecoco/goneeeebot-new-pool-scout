# GoneeeeBot — New Pool Scout

A Telegram bot module that screens newly created Solana pools with CoinGecko API data, gives each pool a transparent 0–100 score with numbered reasons, and posts the results to Telegram — on demand via `/scout` and as an automatic daily brief.

Built for the **CoinGecko × Superteam "Long Tail" hackathon, AI Agents track** (build window 1–15 Dec 2026).

> **Data by CoinGecko API**
> **Not financial advice.** This bot screens and reports numbers; it never tells anyone to buy or sell.

---

## What it does

1. **Discovery** — fetches the newest Solana pools (created ≤ 24 hours ago) from the CoinGecko megafilter, newest first.
2. **Enrichment** — for each candidate, fetches Token Info (security & trust), Pool Data (pool detail), and recent trades.
3. **Hard risk filters** — a pool that fails any of these is dropped, with the reason recorded (see [Hard filters](#hard-filters)).
4. **Transparent scoring 0–100** — every component shows its points, its number, and the exact API field the number came from, so a judge can audit any score (see [Scoring](#scoring)).
5. **Telegram cards** — each passing pool gets a card with its score, top reasons with numbers, recorded risks, and a GeckoTerminal link.
6. **Dedup (best-effort)** — a pool already reported (keyed by pool address in `scout_state.json`) is not sent again. Best-effort, not exactly-once: if the process is killed after Telegram accepts a message but before the state file is saved, that message's pools stay unreported and may be sent once more on the next run (see [Limitations](#limitations)). A corrupt state file fails a run closed (nothing sent) instead of silently resetting dedup.

Two ways to use it:

- **`/scout`** — on-demand scan in Telegram; returns the top 5 passing pools by score (as whole cards that fit in one Telegram message, ≤ 4096 chars).
- **Daily brief** — automatic every morning at **08:00 WIB** to the CryptoNite channel (`@CallFragment`), built by `daily_brief.py` (max 3 cards per message, chunking budget 3,500 chars per message, hard Telegram guard 4,096 chars; a single card longer than 3,696 chars is dropped as unsendable as a whole card, never truncated).

---

## Setup

### Prerequisites

- **Python 3.10+** (the code uses `X | None` annotations and `match`-free stdlib only).
- A **CoinGecko API key** (Analyst plan — the megafilter endpoint needs it). Get one from the [CoinGecko API access form](https://www.coingecko.com/en/api) / the hackathon access flow; the key is sent by email.
- A Telegram bot token, only if you want to run the full `@GoneeeeBot` (`bot.py`). The scout modules themselves do not need it.

### No dependencies to install

`scout.py`, `coingecko_client.py`, and `daily_brief.py` are **stdlib-only** (verified: their imports are `json`, `math`, `os`, `re`, `argparse`, `subprocess`, `sys`, `datetime`, `urllib.*` — no third-party packages). There is no `requirements.txt` because there is nothing to install.

```bash
# 1. Clone the public repository
git clone <public-repo-url>          # repo link added when it is published
cd <repo>

# 2. Configure the CoinGecko key (never commit the real key)
cp .env.example .env
# edit .env and paste your key after COINGECKO_API_KEY=
chmod 600 .env

# 3. Try the scout pipeline (prints cards to stdout, sends nothing)
python3 scout.py

# 4. Preview the daily brief (prints the brief, sends nothing, touches no state)
python3 daily_brief.py --dry-run
```

### Running the bot (`/scout`)

`bot.py` lives in the existing bot folder (`telegram-cryptonite/bot/bot.py`) and imports the scout module from this folder — the scout code is the single source of truth, never copied into the bot. The bot token is fetched at runtime from the secure credential store (it is never in a file or in `.env`), and the bot needs its existing local setup (`dynamic_credentials` helper, Gemini credentials for the AI chat). Once the bot is running, send `/scout` in Telegram to get the top 5 passing pools.

### Running the daily brief

```bash
# Preview only (default when no flag is given): prints the brief, sends nothing
python3 daily_brief.py --dry-run

# Send to the CryptoNite channel, then mark only the actually-sent pools as reported
python3 daily_brief.py --send
```

The scheduled daily run is a cron job (`long-tail-scout-daily-brief`) that runs `daily_brief.py --send` every day at 08:00 WIB. First scheduled run: 9 Dec 2026, 08:00 WIB. `--send` marks a pool as reported only after its message was accepted by Telegram (a `message_id` was received); if a send fails, sending stops and the unsent pools stay unreported for the next run. Delivery is at-least-once: a pool whose message was accepted but whose state save did not complete may appear once more on the next run.

---

## How CoinGecko API is used

Base URL: `https://pro-api.coingecko.com/api/v3`. Auth: header `x-cg-pro-api-key` (read from `.env`, never printed or logged — only its presence is ever reported). Every number on every card comes from CoinGecko; no other market-data source is used in this module.

| # | Endpoint | Used for | Key fields |
|---|---|---|---|
| 1 | `GET /onchain/pools/megafilter` | **Discovery** of new pools — `networks=solana`, `sort=pool_created_at_desc`, `pool_created_hour_max=24`, `reserve_in_usd_min=1000` (pre-filter; the hard filter is $2,500), `include=base_token,quote_token,dex,network`, page 1 (up to 20 pools) | `pool_created_at`, `fdv_usd`, `reserve_in_usd`, `volume_usd` (m5–h24), `price_change_percentage`, `transactions` (buys/sells/buyers/sellers) |
| 2 | `GET /onchain/networks/solana/tokens/{address}/info` | **Token Info — security & trust** for each candidate | `gt_score` + `gt_score_details` (pool/transaction/creation/info/holders), `holders.count`, `holders.distribution_percentage` (top_10 / 11_20 / 21_40 / rest), `mint_authority`, `freeze_authority`, `is_honeypot`, `is_nsfw`, `developer_holding_percentage`, `launchpad_details.graduation_percentage`, `gt_verified` |
| 3 | `GET /onchain/networks/solana/pools/{address}` | **Pool Data — detail** per candidate | `base_token_price_usd`, `pool_created_at`, `fdv_usd`, `market_cap_usd`, `reserve_in_usd`, `volume_usd`, `transactions`, `locked_liquidity_percentage`, `launchpad_details` |
| 4 | `GET /onchain/simple/networks/solana/token_price/{address}?include_24hr_price_change=true` | **Live token price + 24h change** — implemented in the client (`CoinGeckoClient.token_price`) but NOT called by the v1 pipeline (see note below) | price in USD, `usd_24h_change` |
| 5 | `GET /onchain/networks/solana/pools/{address}/trades` | **Recent trades** — the last 300 trades of the past 24h, as evidence of real activity behind the reported volume | `kind` ("buy"/"sell"), `volume_in_usd`, `block_timestamp`, `tx_hash` |

Notes on how the endpoints are actually wired in code (`scout.py`, `coingecko_client.py`):

- Endpoint 4 (`token_price`) is implemented in the client (`CoinGeckoClient.token_price`) but the v1 pipeline does **not** call it: the card's 24h price change is reported from the megafilter / Pool Data `price_change_percentage.h24` attribute. It is available for later use, not claimed as used by the pipeline.
- Endpoint 5 (recent trades) is **non-fatal enrichment**: if the call fails, the pool is still scored from megafilter + Token Info data, the failure is recorded, and the trade count never gates pass/fail. It is shown on the card only as evidence (`N buys / M sells` in the last 300 trades).
- Cost per run: 1 megafilter call + up to 20 candidates × 3 calls (Token Info + Pool Data + trades) = **≤ 61 calls per run** — trivial against the Analyst plan limit (500,000 calls, 500 RPM).
- If Token Info cannot be fetched for a pool, the security checks cannot be verified, so the pool is **dropped (fail closed)** with reason "keamanan tidak terverifikasi" — an unverified pool is never passed.

---

## How Solana is used

- **Network:** every discovery and enrichment call is scoped to `network = solana` (megafilter `networks=solana`; Token Info / Pool Data / trades under `/onchain/networks/solana/...`).
- **Onchain pool data:** the pools screened are real Solana DEX pools — their reserves, volume, transactions, and creation times are onchain data served by CoinGecko's onchain endpoints.
- **Solana DEXs:** discovered pools live on Solana DEXes (Raydium, pump.fun pools, and others surfaced by the megafilter).
- **pump.fun launchpad:** `launchpad_details.graduation_percentage` tracks whether a token has graduated/migrated from pump.fun — one of the scoring components.
- **Token security fields are Solana-specific in meaning:** mint authority / freeze authority are Solana token-program concepts; a live mint or freeze authority is a hard fail.
- **No wallet, no signing, no trading:** the agent only reads onchain data and reports it. It never connects a wallet, signs a transaction, or places a trade (the track FAQ explicitly allows research/monitoring/reporting agents that do not trade).

---

## Hard filters

A pool is dropped if **any** of these is true (`scout.hard_filter`):

| Filter | Source field |
|---|---|
| No pool address (no GeckoTerminal link can be built) | `attributes.address` |
| Name/symbol contains an NSFW word (checked on pool name, base-token name/symbol, and Token Info name/symbol) | `name`, `symbol` |
| Liquidity below **$2,500** | `reserve_in_usd` (`MIN_RESERVE_USD = 2_500`) |
| Zero trades in 24h | `transactions.h24.buys + sells == 0` |
| Mint authority still live | Token Info `mint_authority` (a wallet-address string = live; `"no"` = revoked) |
| Freeze authority still live | Token Info `freeze_authority` |
| Honeypot flagged | Token Info `is_honeypot == "yes"` (`"unknown"` is not a fail — it is recorded as a risk on the card) |
| NSFW flagged | Token Info `is_nsfw == true` |
| Token Info unavailable (security unverifiable) | — fail closed |

---

## Scoring

Transparent, 0–100, weights sum to 100 (`scout.score_pool`, bands in `scout.SCORE_BANDS`). Each component returns `(points, max_points, evidence)` where the evidence names the source field and its value, e.g. `reserve_in_usd = $48,210`. A missing value (field is `None` or malformed) scores **0 with evidence "tidak tersedia"** — it is never read as 0, because on "low is good" bands a missing value read as 0 would wrongly earn full points.

| Component | Max | Bands (value → points) | Source field |
|---|---|---|---|
| Liquidity | 25 | ≥$100k → 25; ≥$50k → 20; ≥$20k → 15; ≥$10k → 10; ≥$2,500 → 5 | `reserve_in_usd` |
| Volume 24h | 20 | ≥$500k → 20; ≥$100k → 16; ≥$25k → 12; ≥$5k → 8; ≥$1k → 4 | `volume_usd.h24` |
| Activity | 20 | ≥500 buyers → 20; ≥200 → 16; ≥100 → 12; ≥50 → 8; ≥10 → 4 | `transactions.h24.buyers` (+ `buys` shown as evidence) |
| Trust (GT score) | 15 | ≥40 → 15; ≥30 → 11; ≥20 → 7; ≥10 → 3 | `gt_score` (+ `gt_score_details` breakdown) |
| Holder concentration | 10 | top-10 ≤20% → 10; ≤35% → 7; ≤50% → 4 (lower is better) | `holders.distribution_percentage.top_10` |
| Developer holding | 5 | ≤5% → 5; ≤10% → 3; ≤20% → 1 (lower is better) | `developer_holding_percentage` |
| Launchpad status | 5 | graduation 100% → 5; ≥50% → 3 | `launchpad_details.graduation_percentage` |

### How the thresholds were chosen (calibrated from live data, not guessed)

Measured 8 Dec 2026 on **one megafilter page (20 newest Solana pools ≤ 24h old, all 20 enriched)** with the other hard filters held constant:

| Liquidity threshold | Pass rate (top-5) | Pass rate (top-20) |
|---|---|---|
| $5,000 | 0/5 | 1/20 |
| **$2,500 (chosen)** | 2/5 | 7/20 |
| $1,000 | 4/5 | 19/20 |

$5,000 leaves `/scout` almost always empty; $1,000 makes the liquidity screen vacuous (a pool with $1,343 reserve would be reported as "screened"). $2,500 is the middle: a real screen (13/20 dropped on liquidity alone) that still returns cards. `ENRICH_TOP_N = 20` (not 5) because in that run the best-scoring passing pool sat at rank 11 — top-5-only enrichment would throw away the best cards.

Two bands were re-calibrated from the same live run: the liquidity band's lowest rung moved to ($2,500, 5) so a pool passing the hard filter never scores 0 liquidity points, and the trust band was rescaled to the fresh-pool population (measured `gt_score` min 3.1 / max 42.9, median ~20 — the old rungs at 60/75 were unreachable). **These numbers come from one 20-pool run, not from statistical validation** — see [Limitations](#limitations).

### What has been measured so far (verified runs, 8 Dec 2026)

- **Step 1:** live sample of 20 pools; **0/5** passed the $5,000 threshold.
- **Step 2:** 22/22 offline unit tests pass (`test_fix_round.py`, stdlib only, no network); live run: **6 pools passed**, scores **[53, 38, 34, 19, 10, 10]**.
- **Step 3:** daily-brief dry-run: **20 candidates enriched, 8 passed**, assembled into **3 messages (2,880 / 2,885 / 1,994 chars)**. Dry-run only — **no test post was sent to the channel**. The cron is active; first real run 9 Dec 2026, 08:00 WIB.

---

## What was built from 1 Dec 2026

This entry is a **new feature on an existing Telegram bot** (`@GoneeeeBot`), so the hackathon eligibility rule for pre-existing projects applies: the README must state what was built since 1 Dec 2026. Everything below is new, written 7–8 Dec 2026:

| New since 1 Dec 2026 | File / place |
|---|---|
| CoinGecko REST client (5 endpoints, stdlib-only, key from `.env`, never logged) | `coingecko_client.py` (new) |
| Scout pipeline: discovery → hard filters → transparent scoring → Telegram cards → dedup | `scout.py` (new) |
| Daily brief builder: fresh-pool selection, message chunking (≤ 3 cards / 3,500-char budget per message, 4,096-char hard guard; a single card over 3,696 chars is dropped as unsendable), `--dry-run` / `--send`, send-then-mark-reported | `daily_brief.py` (new) |
| Offline unit tests for the fix round (22/22 pass, no network) | `test_fix_round.py` (new) |
| Dedup state (reported pools keyed by pool address) | `scout_state.json` (new) |
| New `/scout` command (on-demand scan, top 5 by score) | `handle_scout` in `telegram-cryptonite/bot/bot.py` (new function) |
| New daily-brief cron, 08:00 WIB | cron `long-tail-scout-daily-brief` (new) |

**What was NOT changed:** the pre-existing token-scan handler (DexScreener-based `/scan`, `$CASHTAG` and contract-address lookup) was **not touched** — the scout is a separate module with a different data source (CoinGecko, not DexScreener) and a different job (finding new pools, not answering scans of a specific token). That boundary is provable from the git history.

---

## Screenshots

Panels below are rendered from **real run data** (13 Dec 2026 scout run and daily briefs) — the same frames used in the demo video. Telegram material is shown as labelled data panels rather than phone screenshots because the Bot API cannot retrieve the text of already-posted cards; every number on them comes from a real CoinGecko run, and no API key or wallet data appears in any frame.

![Top pool card from a real scout run — score, numbered reasons, and the API field behind each number](demo/assets/scene4-card.png)

![Top five passing pools from a real run](demo/assets/scene5-top-five.png)

![Daily brief cards as posted to the CryptoNite channel](demo/assets/scene6-brief.png)

![Hard risk filters and transparent scoring](demo/assets/scene3-filters.png)

---

## Limitations (honest)

- **Holder data is Beta.** CoinGecko marks its holders data as Beta (coverage and update frequency still improving). Holder concentration is used as a signal, not as an exact figure, and the card/evidence says so.
- **Minutes-old tokens often score low — because the data does not exist yet.** For a token a few minutes old, `gt_score`, holder distribution, developer holding, or graduation percentage are frequently `None`. The code scores those components 0 with evidence "tidak tersedia" instead of inventing a value. A low score on a brand-new token usually means "not enough data yet", not "proven bad".
- **Thresholds are calibrated from one live run, not statistically validated.** The $2,500 liquidity threshold, the scoring bands, and `ENRICH_TOP_N = 20` were chosen from a single 20-pool live measurement on 8 Dec 2026 (see [Scoring](#scoring)). They are a working screen, not a validated predictor. They should be re-measured if the market regime changes.
- **Discovery window is one page (20 newest pools).** The megafilter page returns up to 20 pools; pools beyond that page in the same 24h window are not seen by a run. The newest-20 window also churns within minutes.
- **A passing score is not a safety verdict.** The hard filters drop obvious risks (live mint/freeze authority, honeypot flag, NSFW, thin liquidity, zero trades), but passing them does not mean a pool is safe. Every card says so ("Bukan financial advice — DYOR").
- **Delivery is at-least-once, not exactly-once.** A pool is marked reported after Telegram accepts its message; if the process dies between acceptance and the state save, the pool may be posted once more on the next run. Dedup is best-effort, and a corrupt state file fails the run closed rather than risking a mass resend.
- **No trading, no wallet, no price prediction.** Price change is reported as-is, never as a forecast. The agent never buys, sells, or signs anything.

---

## Project layout

```
long-tail-hackathon/
├── README.md               # this file
├── CONCEPT.md              # concept, verified rules, build plan (Indonesian)
├── coingecko_client.py     # CoinGecko Pro API REST client (stdlib-only)
├── scout.py                # discovery -> filters -> scoring -> cards
├── daily_brief.py          # daily brief builder (--dry-run / --send)
├── test_fix_round.py       # offline unit tests (22/22 pass)
├── scout_state.json        # reported pools (dedup) — runtime state, gitignored, not in a fresh clone
├── .env                    # CoinGecko key — local only, NEVER committed, not part of the repo (mode 600)
├── .env.example            # variable names only, no values
├── megafilter_sample.json  # sample response — local reference only, gitignored
└── demo/                   # demo video (2:12) + real-data panels used above
```

The bot itself lives in `../telegram-cryptonite/bot/bot.py` (`handle_scout`); it imports `scout.py` from this folder.

---

## Attribution & disclaimer

- **Data by CoinGecko API** — shown on every Telegram card and in this README, per the CoinGecko attribution guide.
- **Not financial advice.** Nothing this bot posts is investment advice, a recommendation, or a prediction. Do your own research.

---

## Submission status

- Public GitHub repository: **not yet published** (link will be added here when it is).
- Demo video (≤ 3 min): **final cut ready** — 2:12, 1080p, English voiceover + burned-in captions, assembled 13 Dec 2026 from real run data (`demo/goneeeebot-new-pool-scout-demo.mp4`); public video link added at submission. The end card gets the public repo URL once the repo is published, then the video is re-exported.
- Submission to Superteam Earn: **not yet submitted** — target 15 Dec 2026 (deadline 15 Dec 2026, 23:59 UTC = 16 Dec 2026, 06:59 WIB).
