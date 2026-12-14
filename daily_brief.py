#!/usr/bin/env python3
"""Daily brief for "GoneeeeBot - New Pool Scout" (Long Tail hackathon).

CoinGecko x Superteam, track AI Agents. Step 3 (part 1 of 2: brief + cron).

Runs the scout pipeline (scout.run_scout), takes the pools that passed the
hard filters and have NOT been reported yet (dedup by pool address in
scout_state.json - same file/format as bot.py handle_scout), and builds a
daily brief of Telegram cards for the CryptoNite channel.

Card formatting is REUSED from scout.py (run_scout returns each pool's
card, built by scout.format_card) - this script never re-implements the
card format. Each card already carries its score, reasons with numbers,
recorded risks, GeckoTerminal link, "Data by CoinGecko API" and
"Bukan financial advice".

Modes:
  --dry-run   print the brief to stdout, send NOTHING, touch NO state.
              This is the default when no mode flag is given.
  --send      send the brief to the CryptoNite channel (-1001914192456)
              via the telegram.py CLI helper, then mark reported ONLY the
              pools whose card was actually in a successfully sent
              message. If sending one message fails, sending stops and the
              pools in that message (and later ones) stay unreported.

Message budget (design note, step 2): ~3 cards per message (a card runs
~900 chars), chunking budget 3,500 chars per message, with a final
4,096-char hard guard (Telegram's limit). The header reserve (300) covers
the header, so a normally chunked message stays <= 3,500 chars in total.
A single card up to 3,696 chars gets its own message (up to the 4,096
guard); a single card longer than that cannot fit in one Telegram message
even alone, so it is dropped, never truncated, and never promised a later
delivery. Pools popped by the 4,096 guard stay unreported and are picked
up by the next run (if still <= 24h old).

Delivery is at-least-once, not exactly-once: a pool is marked reported
after Telegram accepts its message (message_id received). If the process
is killed after Telegram accepts a message but before the state file is
saved, that message's pools stay unreported and may be sent once more on
the next run. A corrupt state file fails the run closed (exit 2, nothing
sent) instead of silently resetting dedup.

Stdlib only. The CoinGecko key comes from .env via coingecko_client and
is NEVER printed or logged by this script.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scout as _scout  # noqa: E402
from coingecko_client import CoinGeckoClient, CoinGeckoError  # noqa: E402

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "scout_state.json")
# Send helper: local default, overridable for a fresh clone elsewhere
# (TELEGRAM_CLI=/path/to/telegram.py). --dry-run never calls it.
TELEGRAM_CLI = os.environ.get(
    "TELEGRAM_CLI",
    "/home/hatch/workspace/custom-connectors/custom.telegram/bin/telegram.py",
)
CHANNEL_ID = "-1001914192456"  # CryptoNite @CallFragment
CHANNEL_NAME = "@CallFragment"

MAX_CARDS_PER_MESSAGE = 3
MAX_MESSAGE_CHARS = 3_500
TELEGRAM_LIMIT = 4_096
SEPARATOR = "\n\n" + "─" * 30 + "\n\n"
# Header reserve: the header is short (~200 chars with the "(i/N)" part);
# 300 covers it plus the "\n" join, so a normally chunked message stays
# <= 3,500 chars in total. NOTE_RESERVE leaves room for the "…dan N pool
# lainnya" note appended to the last message (<= ~90 chars).
HEADER_RESERVE = 300
NOTE_RESERVE = 100

WIB = timezone(timedelta(hours=7))


# ---------------------------------------------------------------------------
# Dedup state (same file/format as bot.py handle_scout)
# ---------------------------------------------------------------------------


def _load_scout_state() -> dict:
    """{"reported": {pool_address: {name, symbol, score}}} or {}.

    Missing file means first run: {}. But a file that EXISTS and is
    unreadable or malformed FAILS CLOSED (raises ValueError): silently
    resetting to {} would make every already-reported pool look fresh
    and resend it. The caller must abort without sending.
    """
    try:
        with open(STATE_FILE) as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"scout_state.json tidak bisa dibaca: {exc}") from exc
    reported = data.get("reported") if isinstance(data, dict) else None
    if not isinstance(reported, dict):
        raise ValueError(
            "scout_state.json malformed: 'reported' bukan dict")
    return reported


def _save_scout_state(reported: dict) -> None:
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump({"reported": reported}, fh)
    os.replace(tmp, STATE_FILE)


# ---------------------------------------------------------------------------
# Brief assembly
# ---------------------------------------------------------------------------


def _brief_header(date_str: str, total_fresh: int, top_score: int,
                  part: str = "") -> str:
    return (
        f"🔍 New Pool Scout — Daily Brief, {date_str}{part}\n"
        f"{total_fresh} pool Solana baru (≤24 jam) lolos filter keras, "
        f"skor tertinggi {top_score}/100:\n"
    )


def build_messages(fresh: list[dict], date_str: str) -> list[dict]:
    """Split fresh passing pools into sendable messages.

    Returns [{"text": str, "results": [res, ...]}, ...]. Two kinds of
    unsent pools, kept strictly apart:
      * guard-popped: a card dropped by the 4,096-char guard. It stays
        unreported and IS retryable next run; the note on the last
        message counts only these pools.
      * oversize-dropped: a single card longer than
        TELEGRAM_LIMIT - HEADER_RESERVE - NOTE_RESERVE (3,696 chars).
        It cannot fit in one Telegram message even alone, so it is
        dropped, never truncated, and never promised a later delivery.
    Pools that do not fit in any chunk are left out entirely - the
    caller never marks them reported.
    """
    if not fresh:
        return []
    top_score = max(r["score"]["total"] for r in fresh)

    # Pass 1: chunk by count (<= 3 cards) and by the 3,500-char budget.
    chunks: list[list[dict]] = []
    current: list[dict] = []
    current_len = HEADER_RESERVE
    dropped_oversize = 0
    for res in fresh:
        card = res["card"] or ""
        if len(card) > TELEGRAM_LIMIT - HEADER_RESERVE - NOTE_RESERVE:
            # Single card alone exceeds what one Telegram message can
            # ever hold (card + header + note > 4,096): drop, never
            # truncate, never promise it later.
            dropped_oversize += 1
            print(f"SKIP kartu terlalu besar untuk satu pesan Telegram: "
                  f"{res['name']} (${res['symbol']}) {len(card)} karakter "
                  "— tidak bisa dikirim utuh, tetap unreported.",
                  flush=True)
            continue
        chunk_text = (SEPARATOR + card) if current else card
        if current and (len(current) >= MAX_CARDS_PER_MESSAGE
                        or current_len + len(chunk_text) > MAX_MESSAGE_CHARS):
            chunks.append(current)
            current = []
            current_len = HEADER_RESERVE
            chunk_text = card
        current.append(res)
        current_len += len(chunk_text)
    if current:
        chunks.append(current)
    if dropped_oversize:
        print(f"{dropped_oversize} kartu lolos dibuang karena melebihi "
              "batas satu pesan Telegram — tidak dijanjikan di brief "
              "berikutnya.", flush=True)

    # Pass 2: hard 4,096-char guard per chunk, on the FINAL text shape
    # (header + body) with NOTE_RESERVE room left for the note. Popped
    # cards stay unreported and are retryable next run.
    total_chunks = len(chunks)
    final_chunks: list[list[dict]] = []
    popped = 0
    for i, chunk in enumerate(chunks):
        part = f" ({i + 1}/{total_chunks})" if total_chunks > 1 else ""
        header = _brief_header(date_str, len(fresh), top_score, part)
        body = SEPARATOR.join(r["card"] or "" for r in chunk)
        text_len = len(header) + 1 + len(body)
        while chunk and text_len > TELEGRAM_LIMIT - NOTE_RESERVE:
            dropped = chunk.pop()
            popped += 1
            print(f"SKIP kartu agar pesan muat di 4096 karakter: "
                  f"{dropped['name']} (${dropped['symbol']}) — tetap "
                  "unreported.", flush=True)
            body = SEPARATOR.join(r["card"] or "" for r in chunk)
            text_len = len(header) + 1 + len(body)
        if chunk:
            final_chunks.append(chunk)
    if not final_chunks:
        return []

    # Pass 3: assemble. The note on the last message counts ONLY the
    # guard-popped (retryable) pools — never the oversize-dropped ones.
    messages: list[dict] = []
    total_final = len(final_chunks)
    for i, chunk in enumerate(final_chunks):
        part = f" ({i + 1}/{total_final})" if total_final > 1 else ""
        header = _brief_header(date_str, len(fresh), top_score, part)
        body = SEPARATOR.join(r["card"] or "" for r in chunk)
        note = ""
        if i == total_final - 1 and popped > 0:
            note = (f"\n\n…dan {popped} pool lolos lainnya belum "
                    "terkirim — akan dikirim di brief berikutnya.")
        messages.append({"text": header + "\n" + body + note,
                         "results": chunk})
    return messages


def _exc_summary(exc: Exception) -> str:
    """One-line exception summary for logs. A CoinGeckoError carries the
    raw HTTP body (up to 500 chars) in its message — log only the HTTP
    status, never the body. Other errors carry no secret: the CoinGecko
    key travels in a request header, never in a URL or message.
    """
    if isinstance(exc, CoinGeckoError):
        return f"CoinGecko API error (HTTP {exc.status})"
    return f"{type(exc).__name__}: {exc}"


# ---------------------------------------------------------------------------
# Sending (telegram.py CLI helper - the established send path)
# ---------------------------------------------------------------------------


def send_message(text: str) -> int | None:
    """Send one message to the channel via the telegram.py CLI.

    Returns the Telegram message_id on success, None on failure.
    The CLI prints the sendMessage result JSON; only the message_id is
    kept. No token or key ever passes through here.
    """
    try:
        proc = subprocess.run(
            [sys.executable, TELEGRAM_CLI, "send",
             "--chat", CHANNEL_ID, "--text", text],
            capture_output=True, text=True, timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"GAGAL kirim: {type(exc).__name__} ({exc})", flush=True)
        return None
    if proc.returncode != 0:
        print(f"GAGAL kirim: telegram.py exit {proc.returncode}: "
              f"{proc.stderr.strip()[:300]}", flush=True)
        return None
    try:
        result = json.loads(proc.stdout)
    except ValueError:
        print("GAGAL kirim: output telegram.py bukan JSON: "
              f"{proc.stdout[:200]!r}", flush=True)
        return None
    if not result.get("ok"):
        print(f"GAGAL kirim: Telegram menjawab ok=false: "
              f"{str(result)[:300]}", flush=True)
        return None
    return result.get("result", {}).get("message_id")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Brief harian New Pool Scout ke channel CryptoNite.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true",
                      help="cetak brief ke stdout, TANPA posting, "
                           "TANPA mengubah scout_state.json")
    mode.add_argument("--send", action="store_true",
                      help="kirim brief ke channel CryptoNite, lalu "
                           "tandai reported hanya pool yang terkirim")
    args = parser.parse_args()
    do_send = bool(args.send)  # default (no flag) = dry-run, safe

    now_wib = datetime.now(WIB)
    date_str = now_wib.strftime("%d %b %Y")
    print(f"[{now_wib.strftime('%Y-%m-%d %H:%M:%S')} WIB] daily_brief "
          f"mode={'send' if do_send else 'dry-run'}", flush=True)

    # One retry on a transient failure: the first dry-run of this script
    # died on a raw TimeoutError from a single slow API read (~30 s in).
    # A daily cron that gives up on one slow read would skip the whole
    # day's brief. Retry once after 30 s; a second failure still fails
    # closed (exit 2, nothing sent, no state touched). The retry lives
    # here, not in scout.py, so /scout behaviour is untouched.
    results = None
    last_exc: Exception | None = None
    for attempt in (1, 2):
        try:
            client = CoinGeckoClient()
            results = _scout.run_scout(client)
            break
        except Exception as exc:  # noqa: BLE001 - retried once, then reported
            last_exc = exc
            print(f"Percobaan {attempt}/2 gagal: {_exc_summary(exc)}",
                  flush=True)
            if attempt == 1:
                print("Menunggu 30 dtk lalu coba sekali lagi...",
                      flush=True)
                import time as _time
                _time.sleep(30)
    if results is None:
        print(f"GAGAL: scout tidak jalan setelah 2 percobaan: "
              f"{_exc_summary(last_exc)}", flush=True)
        return 2

    passed = [r for r in results if r["passed"]]
    try:
        reported = _load_scout_state()
    except ValueError as exc:
        # Corrupt state fails closed: nothing is sent, nothing is
        # marked. Resetting dedup silently would resend everything.
        print(f"GAGAL: {exc} — tidak ada yang dikirim.", flush=True)
        return 2

    # Dedup: already reported (by pool address), and within this batch.
    seen_keys: set[str] = set()
    fresh: list[dict] = []
    for res in passed:
        key = res.get("pool_key")
        if not key or key in reported or key in seen_keys:
            continue
        seen_keys.add(key)
        fresh.append(res)
    fresh.sort(key=lambda r: r["score"]["total"], reverse=True)

    print(f"Kandidat di-enrich: {len(results)} | lolos filter keras: "
          f"{len(passed)} | sudah dilaporkan sebelumnya: "
          f"{len(passed) - len(fresh)} | pool baru untuk brief: {len(fresh)}",
          flush=True)
    if not fresh:
        print("Tidak ada pool baru untuk brief — tidak ada pesan yang "
              "dikirim.", flush=True)
        return 0

    messages = build_messages(fresh, date_str)
    if not messages:
        print("Tidak ada pesan yang muat dalam budget — tidak ada yang "
              "dikirim, semua pool tetap unreported.", flush=True)
        return 0
    total_cards = sum(len(m["results"]) for m in messages)
    print(f"Pesan brief: {len(messages)} (maks {MAX_CARDS_PER_MESSAGE} "
          f"kartu/pesan, maks {MAX_MESSAGE_CHARS} karakter/pesan) | "
          f"kartu terkirim/rencana: {total_cards}/{len(fresh)}",
          flush=True)

    if not do_send:
        for i, msg in enumerate(messages, 1):
            print(f"\n===== PESAN {i}/{len(messages)} "
                  f"({len(msg['text'])} karakter, "
                  f"{len(msg['results'])} kartu) =====", flush=True)
            print(msg["text"], flush=True)
            print("===== AKHIR PESAN =====", flush=True)
        print("\n[DRY-RUN] Tidak ada posting ke channel; "
              "scout_state.json tidak diubah.", flush=True)
        return 0

    # --send: send chunk by chunk; mark reported ONLY the pools in a
    # message that was actually sent. Stop at the first failed send.
    sent_cards = 0
    for i, msg in enumerate(messages, 1):
        message_id = send_message(msg["text"])
        if message_id is None:
            print(f"Pesan {i}/{len(messages)} GAGAL dikirim — berhenti. "
                  f"Pool di pesan ini tetap unreported.", flush=True)
            return 1
        for res in msg["results"]:
            key = res.get("pool_key")
            if key:
                reported[key] = {"name": res["name"],
                                 "symbol": res["symbol"],
                                 "score": res["score"]["total"]}
        try:
            _save_scout_state(reported)
        except OSError as exc:
            print(f"PERINGATAN: state gagal disimpan setelah pesan "
                  f"{message_id}: {exc} — pool di pesan ini mungkin "
                  f"terkirim ulang di run berikutnya.", flush=True)
        sent_cards += len(msg["results"])
        print(f"Pesan {i}/{len(messages)} terkirim "
              f"(message_id={message_id}, {len(msg['results'])} kartu).",
              flush=True)

    print(f"[SEND] Selesai: {len(messages)} pesan, {sent_cards} kartu "
          f"terkirim ke {CHANNEL_NAME}; {len(fresh) - sent_cards} pool "
          f"lolos tetap unreported untuk run berikutnya.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
