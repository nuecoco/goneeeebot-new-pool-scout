"""New Pool Scout - orchestration for "GoneeeeBot - New Pool Scout".

CoinGecko x Superteam Long Tail hackathon, track AI Agents.
Scope approved by user 2026-12-08 17:08 WIB. Step 1: working framework.

Pipeline (CONCEPT.md section 2.3 / 3.3):
  discovery (megafilter) -> hard risk filters -> transparent scoring 0-100
  -> Telegram card text -> (later steps: dedup state, /scout command, cron)

Data source for every number: CoinGecko API only (via coingecko_client.py).
No DexScreener, no fabricated numbers. Every scoring component shows its
number AND the exact API field it came from, so a judge can audit the score.

Hard filters (a pool that fails any of these is dropped, with a reason):
  * mint_authority is live (not null)            [Token Info]
  * freeze_authority is live (not null)          [Token Info]
  * is_honeypot is true                          [Token Info]
  * is_nsfw is true, or name/symbol matches the NSFW word list
                                                 [Token Info / heuristic]
  * reserve_in_usd below MIN_RESERVE_USD         [megafilter / Pool Data]
  * zero trades in h24 (buys + sells == 0)       [megafilter / Pool Data]

Scoring 0-100 (weights sum to 100). Each component returns
(points, max_points, label, evidence) where evidence is a human-readable
string naming the source field and its value, e.g.
"reserve_in_usd = $48,210 (megafilter)".

  Liquidity      25 pts  reserve_in_usd
  Volume 24h     20 pts  volume_usd.h24
  Activity       20 pts  transactions.h24.buyers (+ buys)
  Trust          15 pts  gt_score (+ gt_score_details breakdown)
  Holders        10 pts  holders.distribution_percentage.top_10
  Developer       5 pts  developer_holding_percentage
  Launchpad       5 pts  launchpad_details.graduation_percentage

Thresholds are documented below (SCORE_BANDS) and are meant to be tuned
after seeing real data; they are part of the README's audit story.

Token Info status:
  Token Info IS called for real in this framework (endpoint path verified
  in CONCEPT.md section 3.2 from docs.coingecko.com, and exercised live in
  the step-1 test). If a Token Info call fails for a pool, the components
  that depend on it score 0 with evidence "Token Info tidak tersedia"
  instead of inventing a value, and the hard filters that depend on it
  (mint/freeze/honeypot) are treated as UNKNOWN and the pool is dropped
  with reason "keamanan tidak terverifikasi" - fail closed, never pass
  an unverified pool.

NOT built in this step (explicitly out of scope for step 2):
  * daily brief cron - step 3
  * repo publik / submit / video demo - later steps

Step 2 (2026-12-08): review fixes (null-relationship guard, JSONDecodeError
+ malformed-response hardening, NSFW on base-token name/symbol, no-address
rejection), liquidity threshold + ENRICH_TOP_N decided from measured pass
rates (see comment at MIN_RESERVE_USD), full Token Info integration with
None-means-missing scoring, recent-trades enrichment (endpoint confirmed
from official docs + verified live), /scout command + dedup by pool
address in bot.py.
"""

from __future__ import annotations

import json
import math
import os
import re
from datetime import datetime, timezone

from coingecko_client import CoinGeckoClient, CoinGeckoError

# ---------------------------------------------------------------------------
# Tunable thresholds (documented; tune after real-data review)
# ---------------------------------------------------------------------------

MIN_RESERVE_USD = 2_500.0        # hard filter: liquidity below this -> drop
MIN_H24_VOLUME_USD = 0.0         # hard filter is "zero trades", not volume
MAX_AGE_HOURS = 24               # discovery window: pools created <= 24h ago
DISCOVERY_PAGE_SIZE = 20         # megafilter returns up to 20 pools / page
ENRICH_TOP_N = 20                # how many discovery candidates get Token Info

# --- How MIN_RESERVE_USD = 2,500 and ENRICH_TOP_N = 20 were decided -----
# Measured live 2026-12-08 ~17:30 WIB on ONE megafilter page (20 newest
# Solana pools <= 24h, reserve_in_usd_min=1000), all 20 enriched
# (Token Info + Pool Data + recent trades), same candidate set, other
# hard filters held constant:
#   ambang $5.000:  lolos 0/5 (top-5)  /  1/20 (top-20), skor maks 25
#   ambang $2.500:  lolos 2/5 (top-5)  /  7/20 (top-20), skor 0-25
#   ambang $1.000:  lolos 4/5 (top-5)  / 19/20 (top-20), skor 0-28
# $5.000 leaves /scout almost always empty (step-1 verification run also
# found 0/5 pass); $1.000 makes the liquidity screen vacuous (19/20 pass,
# pools with $1.343 reserve would be reported as "screened"). $2.500 is
# the middle: a real screen (13/20 dropped on liquidity alone) that still
# returns cards. ENRICH_TOP_N = 20 (not 5): the best-scoring passing pool
# in this run sat at rank 11 (skor 25 vs maks 8 in top-5), so top-5-only
# enrichment throws away the best cards; cost is 1 + 20*3 = 61 calls/run,
# trivial against the Analyst limit (500.000 calls).
# Re-measure if the market regime changes; these numbers are one run,
# not a law of nature.
# ---------------------------------------------------------------------------

NSFW_WORDS = {
    "porn", "sex", "xxx", "nude", "nsfw", "erotic", "hentai",
    "onlyfans", "escort", "pussy", "dick", "cock", "fuck",
}

# Scoring bands: (lower bound inclusive, points). Evaluated top-down.
# Two bands were re-calibrated from LIVE data 2026-12-08 (20 newest pools):
#  * "liquidity": lowest rung was (5_000, 5). With MIN_RESERVE_USD now
#    2_500, a pool passing the hard filter at $2.500-$4.999 would score
#    0 liquidity points - incoherent. Lowest rung is now (2_500, 5),
#    aligned with the hard-filter floor.
#  * "trust": gt_score of fresh (<24h) tokens measured min 3.1 / max 42.9
#    (median ~20; step-1's 5 tokens maxed at 20.8). The old rungs
#    (75,15)/(60,11) are unreachable for this population, capping trust
#    at 7/15 in practice. Rungs shifted to (40,15)/(30,11)/(20,7)/(10,3)
#    - same shape, scaled to the observed fresh-pool population.
# Other bands unchanged: no live evidence they misfire (volume/activity
# do award points in the same run, e.g. LIL BOO scored 28 total).
SCORE_BANDS = {
    "liquidity": [  # source field: reserve_in_usd (USD)
        (100_000, 25), (50_000, 20), (20_000, 15), (10_000, 10), (2_500, 5),
    ],
    "volume_h24": [  # source field: volume_usd.h24 (USD)
        (500_000, 20), (100_000, 16), (25_000, 12), (5_000, 8), (1_000, 4),
    ],
    "activity": [  # source field: transactions.h24.buyers (count)
        (500, 20), (200, 16), (100, 12), (50, 8), (10, 4),
    ],
    "trust": [  # source field: gt_score (0-100, Token Info)
        (40, 15), (30, 11), (20, 7), (10, 3),
    ],
    "holders": [  # source field: holders.distribution_percentage.top_10 (%)
        # lower concentration is better -> (upper bound inclusive, points)
        (20, 10), (35, 7), (50, 4),
    ],
    "developer": [  # source field: developer_holding_percentage (%)
        # lower developer holding is better -> (upper bound, points)
        (5, 5), (10, 3), (20, 1),
    ],
    "launchpad": [  # source field: launchpad_details.graduation_percentage (%)
        (100, 5), (50, 3),
    ],
}

# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def _authority_live(value) -> bool:
    """Is a mint/freeze authority live?

    Live Token Info semantics (verified 2026-12-08 on a real pump.fun
    token): the field is a STRING. "no" means the authority is NOT
    present (revoked/disabled - safe); a wallet address string means it
    IS live (risky). None/empty also means absent.
    """
    if value is None:
        return False
    text = str(value).strip().lower()
    return text not in ("", "no", "false", "none", "null", "revoked", "disabled")


def _is_honeypot(value) -> bool:
    """True only when the token is positively flagged as a honeypot.

    Live semantics: is_honeypot is a STRING - "yes" / "no" / "unknown"
    (not a boolean). "unknown" is NOT a fail: it is recorded as a risk
    on the card instead (see format_card), because brand-new tokens
    almost always report "unknown" at first.
    """
    if value is True:
        return True
    return str(value).strip().lower() == "yes"


def _is_nsfw(value) -> bool:
    """True when the token is positively flagged NSFW.

    Live Token Info semantics (verified 2026-12-08 on 5 real tokens):
    is_nsfw is a BOOLEAN (False for clean tokens). The string form
    ("yes") is accepted too, defensively, because the sibling field
    is_honeypot IS a string ("yes"/"no"/"unknown") - a future shape
    change must not silently pass an NSFW token.
    """
    if value is True:
        return True
    return str(value).strip().lower() == "yes" if isinstance(value, str) else False


def _fnum(value, default=0.0) -> float:
    """Parse a number that may arrive as str/float/int/None."""
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _fint(value, default=0) -> int:
    """Parse an int that may arrive as str/float/int/None/garbage."""
    try:
        if value is None:
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _fnum_strict(value) -> float | None:
    """Strict numeric parse for Token Info scoring fields.

    Returns None for None, booleans, and anything that cannot be parsed
    as a finite number. Unlike _fnum it NEVER coerces garbage to 0.0:
    a malformed value (e.g. top_10 = "abc") must score as MISSING
    (0 points, evidence "tidak tersedia"), not as 0.0 - which on a
    "low is good" band would wrongly earn full points. Booleans are
    rejected explicitly because float(True) == 1.0 in Python.
    """
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _band_points(bands, value: float) -> int:
    for bound, points in bands:
        if value >= bound:
            return points
    return 0


def _band_points_low_is_good(bands, value: float) -> int:
    for bound, points in bands:
        if value <= bound:
            return points
    return 0


def pool_age_hours(pool_created_at: str | None, now: datetime | None = None) -> float | None:
    """Age of a pool in hours from its pool_created_at ISO timestamp."""
    if not pool_created_at:
        return None
    try:
        created = datetime.fromisoformat(pool_created_at.replace("Z", "+00:00"))
    except ValueError:
        return None
    now = now or datetime.now(timezone.utc)
    return (now - created).total_seconds() / 3600.0


def geckoterminal_url(pool_address: str) -> str:
    return f"https://www.geckoterminal.com/solana/pools/{pool_address}"


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------


def discover_new_pools(client: CoinGeckoClient, page: int = 1) -> list[dict]:
    """Newest Solana pools (<= MAX_AGE_HOURS old) via megafilter.

    Returns raw megafilter pool objects (JSON:API "data" items).
    """
    return client.new_solana_pools(
        max_age_hours=MAX_AGE_HOURS,
        reserve_in_usd_min=1_000,  # pre-filter noise; hard filter is $2,500
        page=page,
    )


def _rel_data(pool: dict, key: str) -> dict:
    """relationships.<key>.data, guarded against null / wrong shapes.

    JSON:API allows `"data": null` (no related resource). The naive
    `.get("data", {})` returns None in that case, and the next `.get`
    raises AttributeError. This helper returns {} for None, non-dict,
    or missing data, so callers never crash on a malformed pool.
    """
    rel = pool.get("relationships") or {}
    if not isinstance(rel, dict):
        return {}
    entry = rel.get(key) or {}
    if not isinstance(entry, dict):
        return {}
    data = entry.get("data")
    return data if isinstance(data, dict) else {}


def base_token_address(pool: dict) -> str | None:
    rel = _rel_data(pool, "base_token")
    token_id = rel.get("id", "")
    # id is expected to be a string ("solana_<mint>"); a non-string id
    # (e.g. a number from a malformed payload) must not reach .startswith().
    if not isinstance(token_id, str):
        return None
    if token_id.startswith("solana_"):
        return token_id[len("solana_"):]
    return token_id or None


def base_token_symbol(pool: dict, included: dict) -> tuple[str, str]:
    """(name, symbol) of the base token from the megafilter `included` block."""
    rel = _rel_data(pool, "base_token")
    token_id = rel.get("id", "")
    # Same non-string guard as base_token_address: an unhashable id
    # (e.g. a list) would crash dict.get with TypeError.
    token = included.get(token_id, {}) if isinstance(token_id, str) else {}
    attrs = token.get("attributes", {}) if isinstance(token, dict) else {}
    if not isinstance(attrs, dict):
        attrs = {}
    return attrs.get("name", "?"), attrs.get("symbol", "?")


def pool_key(pool: dict) -> str | None:
    """Stable dedup key for a pool: pool address, fallback to pool id.

    Never the token name/symbol: the live sample has 3 different pools
    named "lil pump ($PUMP)" and 2 named "Santacoin" - name-based dedup
    would wrongly merge distinct pools.
    """
    attrs = pool.get("attributes", {}) if isinstance(pool, dict) else {}
    address = (attrs or {}).get("address") if isinstance(attrs, dict) else None
    if address:
        return str(address)
    pool_id = pool.get("id")
    return str(pool_id) if pool_id else None


def index_included(payload: dict) -> dict:
    """Index the megafilter `included` block by resource id.

    Malformed shapes (payload not a dict, `included` not a list, items
    not dicts, ids not non-empty strings) are skipped, never crash: a
    bad row in `included` only costs that token's name/symbol lookup,
    and run_scout validates the payload shape itself before calling this.
    """
    if not isinstance(payload, dict):
        return {}
    included = payload.get("included")
    if not isinstance(included, list):
        return {}
    out: dict = {}
    for item in included:
        if not isinstance(item, dict):
            continue
        item_id = item.get("id")
        if isinstance(item_id, str) and item_id:
            out[item_id] = item
    return out


# ---------------------------------------------------------------------------
# Hard risk filters
# ---------------------------------------------------------------------------


def _safe_text(value) -> str:
    """Coerce a value to text for the NSFW check.

    str/int/float -> str(value); anything else (None, list, dict, ...)
    -> "". A non-string name/symbol must never crash " ".join with
    TypeError, and must never be silently treated as a match either.
    """
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return str(value)
    return ""


def hard_filter(pool: dict, token_info: dict | None,
                base_name: str | None = None,
                base_symbol: str | None = None) -> list[str]:
    """Return a list of fail reasons; empty list means the pool passes.

    token_info is None only when the Token Info call failed - in that case
    the security checks cannot be verified, so the pool is dropped
    (fail closed) with reason "keamanan tidak terverifikasi".

    NSFW is checked on THREE texts, not just the pool name: the pool
    name, the BASE TOKEN name/symbol from the megafilter `included`
    block, and the Token Info name/symbol. A pool name like "SOL / USDC"
    tells nothing about the token itself; the base-token name is where
    an NSFW token hides.
    """
    reasons: list[str] = []
    attrs = pool.get("attributes", {}) if isinstance(pool.get("attributes"), dict) else {}

    if not attrs.get("address"):
        # No pool address -> no GeckoTerminal link can be built. Drop
        # before any card is formatted (never emit an empty URL).
        reasons.append("alamat pool tidak ada (tidak bisa dibuat link GeckoTerminal)")

    texts = [_safe_text(attrs.get("name")), _safe_text(base_name),
             _safe_text(base_symbol)]
    if isinstance(token_info, dict):
        texts.append(_safe_text(token_info.get("name")))
        texts.append(_safe_text(token_info.get("symbol")))
    joined = " ".join(texts).lower()
    if any(word in joined for word in NSFW_WORDS):
        reasons.append("nama/simbol mengandung kata NSFW (cek nama pool + nama/simbol base token)")

    reserve = _fnum(attrs.get("reserve_in_usd"))
    if reserve < MIN_RESERVE_USD:
        reasons.append(
            f"likuiditas rendah: reserve_in_usd = ${reserve:,.0f} "
            f"< ambang ${MIN_RESERVE_USD:,.0f}"
        )

    tx_h24 = attrs.get("transactions") or {}
    if not isinstance(tx_h24, dict):
        tx_h24 = {}
    tx_h24 = tx_h24.get("h24") or {}
    if not isinstance(tx_h24, dict):
        tx_h24 = {}
    buys = _fint(tx_h24.get("buys"))
    sells = _fint(tx_h24.get("sells"))
    if buys + sells == 0:
        reasons.append("tidak ada trade sama sekali (transactions.h24.buys+sells = 0)")

    if token_info is None or not isinstance(token_info, dict):
        reasons.append(
            "keamanan tidak terverifikasi: Token Info gagal diambil, "
            "mint/freeze/honeypot tidak bisa dicek (fail closed)"
        )
        return reasons

    if _authority_live(token_info.get("mint_authority")):
        reasons.append(
            f"mint authority masih hidup: mint_authority = "
            f"{token_info.get('mint_authority')}"
        )
    if _authority_live(token_info.get("freeze_authority")):
        reasons.append(
            f"freeze authority masih hidup: freeze_authority = "
            f"{token_info.get('freeze_authority')}"
        )
    if _is_honeypot(token_info.get("is_honeypot")):
        reasons.append(f"is_honeypot = {token_info.get('is_honeypot')}")
    if _is_nsfw(token_info.get("is_nsfw")):
        reasons.append("is_nsfw = true (Token Info)")

    return reasons


# ---------------------------------------------------------------------------
# Transparent scoring 0-100
# ---------------------------------------------------------------------------


def score_pool(pool: dict, token_info: dict | None) -> dict:
    """Score a pool 0-100. Every component carries its number + source field.

    Returns {"total": int, "components": [ {name, points, max_points,
    evidence, source_field}, ... ]}.
    Components depending on Token Info score 0 with evidence
    "Token Info tidak tersedia" when token_info is None.
    A Token Info FIELD that is None (missing data, not zero) also scores
    0 with evidence "tidak tersedia" - it must never be read as 0.0 and
    earn points for a value that does not exist (live case 2026-12-08:
    developer_holding_percentage is None on some fresh tokens; reading
    it as 0% would wrongly award the full 5 developer points).
    """
    attrs = pool.get("attributes", {}) if isinstance(pool.get("attributes"), dict) else {}
    if token_info is not None and not isinstance(token_info, dict):
        token_info = None
    components = []

    reserve = _fnum(attrs.get("reserve_in_usd"))
    components.append({
        "name": "Likuiditas",
        "points": _band_points(SCORE_BANDS["liquidity"], reserve),
        "max_points": 25,
        "evidence": f"reserve_in_usd = ${reserve:,.0f}",
        "source_field": "reserve_in_usd",
    })

    volume_usd = attrs.get("volume_usd") or {}
    if not isinstance(volume_usd, dict):
        volume_usd = {}
    volume_h24 = _fnum(volume_usd.get("h24"))
    components.append({
        "name": "Volume 24j",
        "points": _band_points(SCORE_BANDS["volume_h24"], volume_h24),
        "max_points": 20,
        "evidence": f"volume_usd.h24 = ${volume_h24:,.0f}",
        "source_field": "volume_usd.h24",
    })

    tx = attrs.get("transactions") or {}
    if not isinstance(tx, dict):
        tx = {}
    tx_h24 = tx.get("h24") or {}
    if not isinstance(tx_h24, dict):
        tx_h24 = {}
    buyers = _fint(tx_h24.get("buyers"))
    buys = _fint(tx_h24.get("buys"))
    components.append({
        "name": "Aktivitas",
        "points": _band_points(SCORE_BANDS["activity"], buyers),
        "max_points": 20,
        "evidence": (
            f"transactions.h24.buyers = {buyers}, "
            f"transactions.h24.buys = {buys}"
        ),
        "source_field": "transactions.h24.buyers",
    })

    if token_info is None:
        components.append({
            "name": "Kepercayaan (GT score)",
            "points": 0, "max_points": 15,
            "evidence": "Token Info tidak tersedia",
            "source_field": "gt_score",
        })
        components.append({
            "name": "Konsentrasi holder",
            "points": 0, "max_points": 10,
            "evidence": "Token Info tidak tersedia",
            "source_field": "holders.distribution_percentage.top_10",
        })
        components.append({
            "name": "Developer holding",
            "points": 0, "max_points": 5,
            "evidence": "Token Info tidak tersedia",
            "source_field": "developer_holding_percentage",
        })
        components.append({
            "name": "Status launchpad",
            "points": 0, "max_points": 5,
            "evidence": "Token Info tidak tersedia",
            "source_field": "launchpad_details.graduation_percentage",
        })
    else:
        gt_raw = token_info.get("gt_score")
        gt_score = _fnum_strict(gt_raw)
        if gt_score is None:
            # None OR malformed (e.g. "abc"): missing, never 0.0.
            components.append({
                "name": "Kepercayaan (GT score)",
                "points": 0, "max_points": 15,
                "evidence": "gt_score tidak tersedia (Token Info)",
                "source_field": "gt_score",
            })
        else:
            details = token_info.get("gt_score_details") or {}
            if not isinstance(details, dict):
                details = {}
            detail_str = ", ".join(
                f"{k}={details[k]}" for k in
                ("pool", "transaction", "creation", "info", "holders")
                if k in details
            )
            components.append({
                "name": "Kepercayaan (GT score)",
                "points": _band_points(SCORE_BANDS["trust"], gt_score),
                "max_points": 15,
                "evidence": f"gt_score = {gt_score:g}" + (
                    f" (breakdown: {detail_str})" if detail_str else ""
                ),
                "source_field": "gt_score",
            })

        holders = token_info.get("holders") or {}
        if not isinstance(holders, dict):
            holders = {}
        dist = holders.get("distribution_percentage") or {}
        if not isinstance(dist, dict):
            dist = {}
        holders_count = holders.get("count")
        top10 = _fnum_strict(dist.get("top_10"))
        if top10 is None:
            # Data holder belum tersedia (umum di token berumur menit;
            # CoinGecko menandai data holders sebagai Beta) ATAU nilainya
            # malformed ("abc"). Keduanya = missing: jangan beri poin
            # dari angka yang tidak ada - 0 dengan bukti yang jelas.
            components.append({
                "name": "Konsentrasi holder",
                "points": 0, "max_points": 10,
                "evidence": (
                    "holders.distribution_percentage tidak tersedia "
                    "(data holder Beta CoinGecko, belum ada untuk token ini)"
                ),
                "source_field": "holders.distribution_percentage.top_10",
            })
        else:
            components.append({
                "name": "Konsentrasi holder",
                "points": _band_points_low_is_good(SCORE_BANDS["holders"], top10),
                "max_points": 10,
                "evidence": (
                    f"holders.distribution_percentage.top_10 = {top10:g}%"
                    + (f", holders.count = {holders_count}" if holders_count else "")
                    + " (data holders masih Beta, CoinGecko)"
                ),
                "source_field": "holders.distribution_percentage.top_10",
            })

        dev_raw = token_info.get("developer_holding_percentage")
        dev_pct = _fnum_strict(dev_raw)
        if dev_pct is None:
            # Missing != 0%: a fresh token whose developer holding is
            # simply not reported yet must not earn the full 5 points
            # for "0% developer holding" (live case 2026-12-08). A
            # malformed value ("abc") is missing too, never 0.0.
            components.append({
                "name": "Developer holding",
                "points": 0, "max_points": 5,
                "evidence": "developer_holding_percentage tidak tersedia (Token Info)",
                "source_field": "developer_holding_percentage",
            })
        else:
            components.append({
                "name": "Developer holding",
                "points": _band_points_low_is_good(SCORE_BANDS["developer"], dev_pct),
                "max_points": 5,
                "evidence": f"developer_holding_percentage = {dev_pct:g}%",
                "source_field": "developer_holding_percentage",
            })

        launchpad = token_info.get("launchpad_details") or {}
        if not isinstance(launchpad, dict):
            launchpad = {}
        grad_raw = launchpad.get("graduation_percentage")
        grad = _fnum_strict(grad_raw)
        if grad is None:
            components.append({
                "name": "Status launchpad",
                "points": 0, "max_points": 5,
                "evidence": (
                    "launchpad_details.graduation_percentage tidak tersedia"
                    if launchpad else
                    "tidak ada launchpad_details (bukan token launchpad / tidak ada data)"
                ),
                "source_field": "launchpad_details.graduation_percentage",
            })
        else:
            components.append({
                "name": "Status launchpad",
                "points": _band_points(SCORE_BANDS["launchpad"], grad),
                "max_points": 5,
                "evidence": f"launchpad_details.graduation_percentage = {grad:g}%",
                "source_field": "launchpad_details.graduation_percentage",
            })

    total = sum(c["points"] for c in components)
    return {"total": total, "components": components}


# ---------------------------------------------------------------------------
# Enrichment (Token Info + Pool Data per candidate)
# ---------------------------------------------------------------------------


def enrich_pool(client: CoinGeckoClient, pool: dict) -> dict:
    """Fetch Token Info (+ Pool Data + recent trades) for one candidate.

    Returns {"pool": pool, "token_info": dict|None, "pool_data": dict|None,
    "recent_trades": {"total": int, "buys": int, "sells": int} | None,
    "errors": [str, ...]}. Failures are recorded, never raised - the
    pipeline degrades to megafilter-only data for that pool.

    Recent trades (endpoint 5, path confirmed from the official
    reference docs.coingecko.com/reference/pool-trades-contract-address
    and verified live 2026-12-08): enrichment NON-FATAL. If the call
    fails, recent_trades stays None, the error is recorded, and the
    pool is still scored from megafilter + Token Info data. The trade
    count is shown on the card as evidence of real activity behind the
    reported volume - it never gates pass/fail.
    """
    result: dict = {
        "pool": pool, "token_info": None, "pool_data": None,
        "recent_trades": None, "errors": [],
    }
    attrs = pool.get("attributes", {}) if isinstance(pool.get("attributes"), dict) else {}
    pool_address = attrs.get("address")
    token_address = base_token_address(pool)

    if token_address:
        try:
            token_info = client.token_info("solana", token_address)
            if not isinstance(token_info, dict):
                raise CoinGeckoError(None, "token_info returned a non-dict")
            result["token_info"] = token_info
        except CoinGeckoError as exc:
            # Status only, never the HTTP body: the body can contain
            # request echoes and must never leak into card output.
            result["errors"].append(f"token_info: HTTP {exc.status}")
    else:
        result["errors"].append("token_info: alamat base token tidak ditemukan")

    if pool_address:
        try:
            pool_data = client.pool_data("solana", pool_address)
            if not isinstance(pool_data, dict):
                raise CoinGeckoError(None, "pool_data returned a non-dict")
            result["pool_data"] = pool_data
        except CoinGeckoError as exc:
            result["errors"].append(f"pool_data: HTTP {exc.status}")

        # Recent trades: non-fatal enrichment, never gates the pool.
        try:
            trades = client.pool_trades("solana", pool_address)
            if not isinstance(trades, list):
                raise CoinGeckoError(None, "pool_trades returned a non-list")
            buys = sells = malformed = 0
            for t in trades:
                # attributes must be a dict before .get("kind"): a
                # string/list attributes (malformed item) used to raise
                # AttributeError, which escaped `except CoinGeckoError`
                # and broke the "enrichment never raises" promise.
                # Malformed items count as neither buy nor sell.
                if not isinstance(t, dict):
                    malformed += 1
                    continue
                attrs = t.get("attributes")
                if not isinstance(attrs, dict):
                    malformed += 1
                    continue
                kind = attrs.get("kind")
                if kind == "buy":
                    buys += 1
                elif kind == "sell":
                    sells += 1
            result["recent_trades"] = {
                "total": len(trades), "buys": buys, "sells": sells,
            }
            if malformed:
                result["errors"].append(
                    f"recent_trades: {malformed} item trade malformed "
                    "(dihitung bukan buy/sell)"
                )
        except CoinGeckoError as exc:
            result["errors"].append(
                f"recent_trades: HTTP {exc.status} (non-fatal, diabaikan)"
            )

    return result


# ---------------------------------------------------------------------------
# Telegram card formatting
# ---------------------------------------------------------------------------


def format_card(pool: dict, token_info: dict | None, score: dict,
                name: str, symbol: str,
                recent_trades: dict | None = None) -> str:
    """Plain-text Telegram card for one scored pool.

    Style follows the Rick-style scan card of the existing bot: name/symbol,
    score, top reasons WITH numbers, recorded risks, GeckoTerminal link,
    CoinGecko attribution + not-financial-advice label.

    A pool without an address must never reach this function (the hard
    filter drops it first); if it does, a plain note is returned instead
    of a card with an empty GeckoTerminal URL.
    """
    attrs = pool.get("attributes", {}) if isinstance(pool.get("attributes"), dict) else {}
    pool_address = attrs.get("address", "")
    if not pool_address:
        return (
            f"🔍 {name} (${symbol})\n"
            "❌ Kartu tidak dibuat: alamat pool tidak ada, "
            "tidak bisa dibuat link GeckoTerminal."
        )
    reserve = _fnum(attrs.get("reserve_in_usd"))
    volume_usd = attrs.get("volume_usd") or {}
    if not isinstance(volume_usd, dict):
        volume_usd = {}
    volume_h24 = _fnum(volume_usd.get("h24"))
    price_change = attrs.get("price_change_percentage") or {}
    if not isinstance(price_change, dict):
        price_change = {}
    price_change_h24 = price_change.get("h24")
    created = attrs.get("pool_created_at", "?")
    age = pool_age_hours(created)
    age_str = f"{age:.1f} jam" if age is not None else "?"

    lines = [
        f"🔍 {name} (${symbol})",
        f"⭐ Skor: {score['total']}/100",
        f"💧 Likuiditas: ${reserve:,.0f}  •  📊 Vol 24j: ${volume_h24:,.0f}",
        f"🕐 Pool dibuat: {created} ({age_str} lalu)",
    ]
    if price_change_h24 is not None:
        lines.append(f"📈 Perubahan harga 24j: {price_change_h24}% (dilaporkan apa adanya)")
    if recent_trades is not None:
        lines.append(
            f"🔄 Trade 24j (CoinGecko, {recent_trades['total']} trade terakhir): "
            f"{recent_trades['buys']} beli / {recent_trades['sells']} jual"
        )

    # Top 3-5 reasons: components sorted by points earned, with numbers.
    top = sorted(score["components"], key=lambda c: c["points"], reverse=True)[:5]
    lines.append("")
    lines.append("✅ Alasan:")
    for comp in top:
        lines.append(f"  • {comp['name']}: {comp['points']}/{comp['max_points']} — {comp['evidence']}")

    # 1-2 recorded risks: lowest-scoring components with a real signal.
    weak = [c for c in score["components"] if c["points"] == 0]
    lines.append("")
    lines.append("⚠️ Risiko tercatat:")
    risks: list[str] = []
    if token_info is not None:
        honeypot = token_info.get("is_honeypot")
        if honeypot is not None and str(honeypot).strip().lower() == "unknown":
            risks.append("is_honeypot = unknown (status honeypot belum terverifikasi)")
    for comp in weak[:2]:
        risks.append(f"{comp['name']}: {comp['evidence']}")
    if risks:
        for risk in risks[:2]:
            lines.append(f"  • {risk}")
    else:
        lines.append("  • Tidak ada sinyal risiko nol dari komponen skor (bukan berarti aman).")

    lines.append("")
    lines.append(f"🔗 {geckoterminal_url(pool_address)}")
    lines.append("Data by CoinGecko API")
    lines.append("Bukan financial advice — DYOR.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Full pipeline (framework end-to-end)
# ---------------------------------------------------------------------------


def run_scout(client: CoinGeckoClient, top_n: int = ENRICH_TOP_N) -> list[dict]:
    """Discovery -> enrich -> hard filter -> score -> cards.

    Returns a list of result dicts for pools that passed the hard filters,
    sorted by score desc, each with keys: pool, name, symbol, token_info,
    score, card, filter_reasons (empty), errors.
    Pools dropped by the hard filter are returned too, with
    "passed": False and their filter reasons, so the run is auditable.
    """
    payload = client.megafilter(
        networks="solana",
        sort="pool_created_at_desc",
        pool_created_hour_max=MAX_AGE_HOURS,
        reserve_in_usd_min=1_000,
        page=1,
    )
    # Validate the payload shape FIRST, before touching it: the client
    # guarantees a dict, but run_scout must never crash on a malformed
    # response (data: null, data not a list, pool items not dicts).
    # Malformed -> CoinGeckoError (fail closed); handle_scout turns it
    # into a short error note. Non-dict pool rows are dropped, never
    # reported - a row that cannot be validated cannot be sent.
    if not isinstance(payload, dict):
        raise CoinGeckoError(
            None,
            f"malformed megafilter response: payload is "
            f"{type(payload).__name__}, not an object",
        )
    data = payload.get("data")
    if not isinstance(data, list):
        raise CoinGeckoError(
            None,
            f"malformed megafilter response: 'data' is "
            f"{type(data).__name__}, not a list",
        )
    pools = [p for p in data if isinstance(p, dict)]
    included = index_included(payload)

    results: list[dict] = []
    for pool in pools[:top_n]:
        name, symbol = base_token_symbol(pool, included)
        enriched = enrich_pool(client, pool)
        token_info = enriched["token_info"]
        reasons = hard_filter(pool, token_info, base_name=name, base_symbol=symbol)
        score = score_pool(pool, token_info)
        results.append({
            "pool": pool,
            "pool_key": pool_key(pool),
            "name": name,
            "symbol": symbol,
            "token_info": token_info,
            "score": score,
            "recent_trades": enriched["recent_trades"],
            "errors": enriched["errors"],
            "passed": not reasons,
            "filter_reasons": reasons,
            "card": format_card(pool, token_info, score, name, symbol,
                                recent_trades=enriched["recent_trades"])
            if not reasons else None,
        })

    results.sort(key=lambda r: (r["passed"], r["score"]["total"]), reverse=True)
    return results


def main() -> None:
    client = CoinGeckoClient()
    print(f"Discovery: pool Solana baru <= {MAX_AGE_HOURS} jam "
          f"(sort=pool_created_at_desc, reserve_in_usd_min=1000)")
    results = run_scout(client)
    print(f"Kandidat di-enrich: {len(results)}")
    passed = [r for r in results if r["passed"]]
    print(f"Lolos filter keras: {len(passed)}")
    print()
    for res in results:
        if res["passed"]:
            print(res["card"])
            print()
            print("-" * 60)
            print()
        else:
            print(f"❌ {res['name']} (${res['symbol']}) — GUGUR:")
            for reason in res["filter_reasons"]:
                print(f"   • {reason}")
            if res["errors"]:
                print(f"   (catatan: {'; '.join(res['errors'])})")
            print()


if __name__ == "__main__":
    main()
