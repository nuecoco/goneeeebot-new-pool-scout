#!/usr/bin/env python3
"""Offline unit tests for the step-2 fix round (Codex findings 1-9).

Stdlib only. No network, no Telegram. Run:
    python3 test_fix_round.py
Exit code 0 = all tests pass. Each test prints its number + result.
"""
import os
import sys

# Works from a fresh clone anywhere: scout modules sit next to this file.
# The bot-dependent checks (findings 3 and 9c-9e) additionally need the
# existing bot folder as a sibling of this repo (../telegram-cryptonite/bot);
# when it is absent they are skipped, not failed.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
_BOT_DIR = os.path.join(os.path.dirname(_HERE), "telegram-cryptonite", "bot")
if os.path.isdir(_BOT_DIR):
    sys.path.insert(0, _BOT_DIR)

import scout
from coingecko_client import CoinGeckoError

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS {name}" + (f" — {detail}" if detail else ""))
    else:
        FAIL += 1
        print(f"FAIL {name}" + (f" — {detail}" if detail else ""))


class FakeClient:
    """Stand-in for CoinGeckoClient; methods return canned data."""

    def __init__(self, mega=None, token_info=None, pool_data=None, trades=None):
        self._mega = mega
        self._ti = token_info
        self._pd = pool_data
        self._trades = trades

    def megafilter(self, **kw):
        return self._mega

    def token_info(self, network, address):
        return self._ti

    def pool_data(self, network, address):
        return self._pd

    def pool_trades(self, network, address):
        return self._trades


SAFE_TOKEN_INFO = {
    "mint_authority": "no", "freeze_authority": "no",
    "is_honeypot": "no", "is_nsfw": False, "gt_score": 25,
    "holders": {"count": 100, "distribution_percentage": {"top_10": 15}},
    "developer_holding_percentage": 2,
    "launchpad_details": {"graduation_percentage": 60},
}


def good_pool(address="PoolAddr1111111111111111111111111111111"):
    return {
        "id": "solana_" + address,
        "attributes": {
            "address": address,
            "name": "SOL / Test",
            "reserve_in_usd": 50000,
            "volume_usd": {"h24": 100000},
            "transactions": {"h24": {"buys": 50, "sells": 40, "buyers": 60}},
            "pool_created_at": "2026-12-08T10:00:00Z",
        },
        "relationships": {
            "base_token": {"data": {"id": "solana_TokenMint11111111111111111111111111"}}
        },
    }


# --- Finding 1: malformed megafilter payload -------------------------------
try:
    scout.run_scout(FakeClient(mega={"data": None, "included": []}))
    check("1a data:null raises", False, "no exception raised")
except CoinGeckoError as exc:
    check("1a data:null raises CoinGeckoError", True, str(exc)[:80])
except Exception as exc:  # noqa: BLE001
    check("1a data:null raises CoinGeckoError", False, f"wrong exc: {type(exc).__name__}")

try:
    scout.run_scout(FakeClient(mega={"data": "notalist", "included": []}))
    check("1b data:str raises", False, "no exception raised")
except CoinGeckoError:
    check("1b data:str raises CoinGeckoError", True)
except Exception as exc:  # noqa: BLE001
    check("1b data:str raises CoinGeckoError", False, f"wrong exc: {type(exc).__name__}")

try:
    scout.run_scout(FakeClient(mega="notadict"))
    check("1c payload:str raises", False, "no exception raised")
except CoinGeckoError:
    check("1c payload:str raises CoinGeckoError", True)
except Exception as exc:  # noqa: BLE001
    check("1c payload:str raises CoinGeckoError", False, f"wrong exc: {type(exc).__name__}")

try:
    # Non-dict pool rows + malformed included items: skipped, never crash.
    pool = good_pool()
    payload = {"data": ["garbage", 42, pool, None],
               "included": ["junk", {"id": 123}, {"id": "solana_TokenMint11111111111111111111111111",
                                                   "attributes": {"name": "T", "symbol": "T"}}]}
    results = scout.run_scout(FakeClient(mega=payload, token_info=dict(SAFE_TOKEN_INFO),
                                         pool_data={}, trades=[]))
    check("1d non-dict rows skipped, run completes",
          len(results) == 1 and results[0]["passed"] is True,
          f"results={len(results)}")
except Exception as exc:  # noqa: BLE001
    check("1d non-dict rows skipped, run completes", False,
          f"{type(exc).__name__}: {exc}")

check("1e index_included malformed -> {}",
      scout.index_included({"included": "nope"}) == {}
      and scout.index_included(None) == {}
      and scout.index_included({"included": [None, {"id": 5}, {"id": "a", "x": 1}]}) == {"a": {"id": "a", "x": 1}})

# --- Finding 2: trade attributes as string/list ----------------------------
try:
    pool = good_pool()
    trades = [
        {"attributes": {"kind": "buy"}},
        {"attributes": "buy"},            # string attributes (old crash)
        {"attributes": ["buy"]},          # list attributes (old crash)
        {"attributes": None},
        "notadict",
        {"attributes": {"kind": "sell"}},
        {"attributes": {"kind": "weird"}},
    ]
    enriched = scout.enrich_pool(
        FakeClient(token_info=dict(SAFE_TOKEN_INFO), pool_data={}, trades=trades), pool)
    rt = enriched["recent_trades"]
    check("2 trade attrs malformed: no raise, buys/sells counted",
          rt == {"total": 7, "buys": 1, "sells": 1}, f"recent_trades={rt}")
    check("2b malformed trades recorded in errors",
          any("malformed" in e for e in enriched["errors"]),
          f"errors={enriched['errors']}")
except Exception as exc:  # noqa: BLE001
    check("2 trade attrs malformed", False, f"{type(exc).__name__}: {exc}")

# --- Finding 3: first card oversize (via bot.handle_scout, monkeypatched) --
try:
    import bot as botmod  # noqa: E402
except ImportError:
    botmod = None
    print("SKIP 3/9c-9e bot-dependent checks (bot folder not in this clone)")

if botmod is not None:
    orig_run = botmod._scout.run_scout
    orig_load = botmod._load_scout_state
    orig_save = botmod._save_scout_state
    try:
        huge_card = "X" * 5000
        small_card = "Y" * 100
        fake_results = [
            {"passed": True, "pool_key": "AAA", "name": "Huge", "symbol": "H",
             "score": {"total": 90}, "card": huge_card},
            {"passed": True, "pool_key": "BBB", "name": "Small", "symbol": "S",
             "score": {"total": 80}, "card": small_card},
        ]
        botmod._scout.run_scout = lambda client: list(fake_results)
        botmod._load_scout_state = lambda: {}
        saved = {}
        botmod._save_scout_state = lambda rep: saved.update(rep)
        reply = botmod.handle_scout()
        check("3a oversize first card: reply <= 4096",
              len(reply) <= 4096, f"len={len(reply)}")
        check("3b oversize card dropped, small card sent",
              ("X" * 100) not in reply and ("Y" * 100) in reply)
        check("3c oversize noted in reply", "melebihi batas" in reply, reply[:120])
        check("3d only sent pool marked reported",
              saved == {"BBB": {"name": "Small", "symbol": "S", "score": 80}},
              f"saved={saved}")

        # Both cards oversize -> short note, nothing sent, nothing reported.
        botmod._scout.run_scout = lambda client: [
            {"passed": True, "pool_key": "AAA", "name": "Huge", "symbol": "H",
             "score": {"total": 90}, "card": "X" * 5000}]
        saved.clear()
        reply = botmod.handle_scout()
        check("3e all cards oversize: short note <= 4096, nothing reported",
              len(reply) <= 4096 and "X" * 100 not in reply and saved == {},
              f"len={len(reply)} saved={saved}")
    finally:
        botmod._scout.run_scout = orig_run
        botmod._load_scout_state = orig_load
        botmod._save_scout_state = orig_save

# --- Finding 4: malformed Token Info numbers score as MISSING -------------
pool = good_pool()
ti = dict(SAFE_TOKEN_INFO)
ti["holders"] = {"count": 100, "distribution_percentage": {"top_10": "abc"}}
ti["developer_holding_percentage"] = "abc"
ti["gt_score"] = "abc"
ti["launchpad_details"] = {"graduation_percentage": "abc"}
scored = scout.score_pool(pool, ti)
by_name = {c["name"]: c for c in scored["components"]}
check("4a top_10='abc' -> 0 pts, evidence 'tidak tersedia'",
      by_name["Konsentrasi holder"]["points"] == 0
      and "tidak tersedia" in by_name["Konsentrasi holder"]["evidence"],
      str(by_name["Konsentrasi holder"]))
check("4b dev='abc' -> 0 pts (not full 5)",
      by_name["Developer holding"]["points"] == 0, str(by_name["Developer holding"]))
check("4c gt_score='abc' -> 0 pts",
      by_name["Kepercayaan (GT score)"]["points"] == 0)
check("4d graduation='abc' -> 0 pts",
      by_name["Status launchpad"]["points"] == 0)
check("4e bool is missing too",
      scout._fnum_strict(True) is None and scout._fnum_strict(False) is None
      and scout._fnum_strict("12.5") == 12.5 and scout._fnum_strict(None) is None)
# Sanity: valid numbers still score (regression guard).
ti2 = dict(SAFE_TOKEN_INFO)
scored2 = scout.score_pool(pool, ti2)
by2 = {c["name"]: c for c in scored2["components"]}
check("4f valid numbers still score",
      by2["Konsentrasi holder"]["points"] == 10
      and by2["Developer holding"]["points"] == 5
      and by2["Kepercayaan (GT score)"]["points"] == 7
      and by2["Status launchpad"]["points"] == 3,
      f"total={scored2['total']}")

# --- Finding 5: relationship id non-string ---------------------------------
check("5a id=123 -> None, no crash",
      scout.base_token_address({"relationships": {"base_token": {"data": {"id": 123}}}}) is None)
check("5b id=['x'] -> None, no crash",
      scout.base_token_address({"relationships": {"base_token": {"data": {"id": ["x"]}}}}) is None)
check("5c id='solana_ABC' still works",
      scout.base_token_address({"relationships": {"base_token": {"data": {"id": "solana_ABC"}}}}) == "ABC")
check("5d base_token_symbol id non-string -> ('?','?'), no crash",
      scout.base_token_symbol({"relationships": {"base_token": {"data": {"id": ["x"]}}}}, {}) == ("?", "?"))

# --- Finding 6: non-string name/symbol in NSFW check -----------------------
try:
    pool = good_pool()
    pool["attributes"]["name"] = ["not", "a", "string"]
    reasons = scout.hard_filter(pool, dict(SAFE_TOKEN_INFO),
                                base_name=12345, base_symbol={"x": 1})
    check("6 non-string names: no crash, pool passes NSFW",
          reasons == [], f"reasons={reasons}")
except Exception as exc:  # noqa: BLE001
    check("6 non-string names", False, f"{type(exc).__name__}: {exc}")
# NSFW still caught when the bad value is a real string.
pool = good_pool()
pool["attributes"]["name"] = "Totally porn coin"
reasons = scout.hard_filter(pool, dict(SAFE_TOKEN_INFO))
check("6b NSFW string still caught",
      any("NSFW" in r for r in reasons), f"reasons={reasons}")

# --- Finding 7: errors carry status only, no HTTP body ---------------------
class ErrClient(FakeClient):
    def token_info(self, network, address):
        raise CoinGeckoError(429, '{"status":{"error_code":429,"error_message":"SECRET-BODY-XYZ"}}')

    def pool_data(self, network, address):
        raise CoinGeckoError(500, "internal boom SECRET-BODY-XYZ")


enriched = scout.enrich_pool(ErrClient(trades=[]), good_pool())
check("7 error strings are status-only, no body leak",
      enriched["errors"] == ["token_info: HTTP 429", "pool_data: HTTP 500"]
      and not any("SECRET-BODY-XYZ" in e for e in enriched["errors"]),
      f"errors={enriched['errors']}")

# --- Finding 9: keyless pool fails hard filter; batch dedup -----------------
keyless = {"attributes": {}}  # no address, no id
check("9a pool_key None for address-less + id-less pool",
      scout.pool_key(keyless) is None)
reasons = scout.hard_filter(keyless, dict(SAFE_TOKEN_INFO))
check("9b keyless pool fails hard filter (address reason)",
      any("alamat pool tidak ada" in r for r in reasons), f"reasons={reasons}")
try:
    if botmod is None:
        raise ImportError("bot folder not in this clone")
    botmod._scout.run_scout = lambda client: [
        {"passed": True, "pool_key": "DUP", "name": "One", "symbol": "O",
         "score": {"total": 70}, "card": "CARD-ONE"},
        {"passed": True, "pool_key": "DUP", "name": "Two", "symbol": "T",
         "score": {"total": 60}, "card": "CARD-TWO"},
        {"passed": True, "pool_key": None, "name": "Keyless", "symbol": "K",
         "score": {"total": 99}, "card": "CARD-KEYLESS"},
    ]
    botmod._load_scout_state = lambda: {}
    saved = {}
    botmod._save_scout_state = lambda rep: saved.update(rep)
    reply = botmod.handle_scout()
    check("9c duplicate address sent once (batch dedup before top 5)",
          reply.count("CARD-ONE") == 1 and "CARD-TWO" not in reply,
          f"reply len={len(reply)}")
    check("9d keyless pool never sent",
          "CARD-KEYLESS" not in reply and None not in saved and "" not in saved)
    check("9e only first of duplicate pair reported",
          saved == {"DUP": {"name": "One", "symbol": "O", "score": 70}}, f"saved={saved}")
except ImportError:
    pass  # already reported as SKIP above
finally:
    if botmod is not None:
        botmod._scout.run_scout = orig_run
        botmod._load_scout_state = orig_load
        botmod._save_scout_state = orig_save

print(f"\n{PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
