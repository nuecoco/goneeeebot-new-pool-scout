"""CoinGecko Pro API REST client for the Long Tail hackathon entry.

"GoneeeeBot - New Pool Scout" (CoinGecko x Superteam, track AI Agents).

Stdlib only (urllib) - no third-party dependencies to install.

Endpoints used (see CONCEPT.md section 3.2):
  1. GET /onchain/pools/megafilter            - discovery of new pools
  2. GET /onchain/networks/{network}/tokens/{address}/info
                                              - Token Info (security & trust)
  3. GET /onchain/networks/{network}/pools/{address}
                                              - Pool Data (pool detail)
  4. GET /onchain/simple/networks/{network}/token_price/{address}
                                              - live token price + 24h change
  5. GET /onchain/networks/{network}/pools/{address}/trades
                                              - recent trades (last 300 / 24h)

Megafilter query parameters - LOCKED from official sources (2026-12-08):
  * docs.coingecko.com/reference/pools-megafilter (response shape, description)
  * coingecko.com/en/api/launchpads/four-meme FAQ (official):
      "New pools: set sort=pool_created_at_desc to see the newest pools
       first. To target a launch window, add pool_created_hour_min and
       pool_created_hour_max, which filter by pool age in hours."
  * Official CoinGecko TypeScript SDK
    (@coingecko/coingecko-typescript, resources/onchain/pools/megafilter.d.mts):
    full MegafilterGetParams interface, including the complete `sort` enum
    (m5/h1/h6/h24_trending, h24_tx_count_desc, h24_volume_usd_desc,
    *_price_change_percentage_asc/desc, fdv_usd_asc/desc,
    reserve_in_usd_asc/desc, pool_created_at_desc).

  Locked parameter names used by this client:
    networks=solana                 filter by network (GeckoTerminal network id)
    sort=pool_created_at_desc       newest pools first
    pool_created_hour_max=24        pool age at most 24 hours
    pool_created_hour_min=0         pool age at least 0 hours
    reserve_in_usd_min              minimum liquidity (reserve) in USD
    fdv_usd_min                     minimum fully diluted valuation in USD
    h24_volume_usd_min              minimum 24h volume in USD
    checks                          e.g. no_honeypot (NOT supported on Solana),
                                    good_gt_score, on_coingecko, has_social
    include=base_token,quote_token,dex,network
    page                            page through results (default 1)

  NOTE: a third-party guide (cryptoskills.dev) lists `min_reserve_in_usd`
  and `min_h24_volume_usd`. Those names are NOT in the official SDK types
  and are NOT used here - the official names are reserve_in_usd_min /
  h24_volume_usd_min (see above).

Auth: header `x-cg-pro-api-key`, read from .env (COINGECKO_API_KEY).
The key value is NEVER printed, logged, or written to any file by this
module. Only its presence/length is ever reported (as a boolean).
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://pro-api.coingecko.com/api/v3"
ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")

DEFAULT_TIMEOUT = 30  # seconds

# ---------------------------------------------------------------------------
# API key handling (.env only, never printed)
# ---------------------------------------------------------------------------


def load_api_key(env_path: str = ENV_PATH) -> str:
    """Read COINGECKO_API_KEY from the local .env file.

    Raises RuntimeError if the file or the variable is missing.
    The returned value must never be printed or logged.
    """
    if not os.path.exists(env_path):
        raise RuntimeError(
            f"API key file not found: {env_path}. "
            "Create it with COINGECKO_API_KEY=<your Analyst key> (mode 600)."
        )
    with open(env_path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            if name.strip() == "COINGECKO_API_KEY":
                key = value.strip().strip('"').strip("'")
                if key:
                    return key
    raise RuntimeError(
        "COINGECKO_API_KEY not found in .env. "
        "Add a line COINGECKO_API_KEY=<your Analyst key>."
    )


class CoinGeckoError(Exception):
    """Raised when the CoinGecko API returns an error status or bad data."""

    def __init__(self, status: int | None, message: str):
        super().__init__(f"CoinGecko API error (HTTP {status}): {message}")
        self.status = status
        self.message = message


class CoinGeckoClient:
    """Minimal REST client for the CoinGecko Pro API (Analyst plan)."""

    def __init__(self, api_key: str | None = None, timeout: int = DEFAULT_TIMEOUT):
        self.api_key = api_key if api_key is not None else load_api_key()
        self.timeout = timeout

    # -- low-level ---------------------------------------------------------
    def _get(self, path: str, params: dict | None = None) -> dict:
        """GET {BASE_URL}{path}?{params} with the Pro API key header."""
        url = BASE_URL + path
        if params:
            query = urllib.parse.urlencode(
                {k: v for k, v in params.items() if v is not None}
            )
            if query:
                url = url + "?" + query
        request = urllib.request.Request(
            url,
            headers={
                "x-cg-pro-api-key": self.api_key,
                "Accept": "application/json",
            },
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:500]
            raise CoinGeckoError(exc.code, body) from exc
        except urllib.error.URLError as exc:
            raise CoinGeckoError(None, f"network error: {exc.reason}") from exc
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            # API answered 200 with a non-JSON body (proxy page, empty
            # body, truncated payload, ...). Treat as an API error, never
            # as usable data.
            raise CoinGeckoError(
                None, f"non-JSON response body (first 200 chars): {raw[:200]!r}"
            ) from exc
        if not isinstance(parsed, dict):
            raise CoinGeckoError(
                None, f"unexpected JSON shape: top level is {type(parsed).__name__}, not an object"
            )
        return parsed

    # -- shared response-shape guard ---------------------------------------
    @staticmethod
    def _attributes(payload: dict, what: str) -> dict:
        """Extract payload["data"]["attributes"] with malformed-shape guards.

        Fail closed: `data` missing/None/not-a-dict, or `attributes`
        missing/None/not-a-dict, raises CoinGeckoError instead of
        crashing the caller with AttributeError/TypeError or silently
        returning an empty dict that downstream code would treat as a
        verified-clean token.
        """
        data = payload.get("data")
        if not isinstance(data, dict):
            raise CoinGeckoError(
                None,
                f"malformed {what} response: 'data' is "
                f"{type(data).__name__}, not an object",
            )
        attrs = data.get("attributes")
        if not isinstance(attrs, dict):
            raise CoinGeckoError(
                None,
                f"malformed {what} response: 'attributes' is "
                f"{type(attrs).__name__}, not an object",
            )
        return attrs

    # -- endpoint 1: Megafilter (discovery) --------------------------------
    def megafilter(
        self,
        networks: str = "solana",
        sort: str = "pool_created_at_desc",
        pool_created_hour_max: int | None = 24,
        pool_created_hour_min: int | None = None,
        reserve_in_usd_min: float | None = None,
        fdv_usd_min: float | None = None,
        h24_volume_usd_min: float | None = None,
        checks: str | None = None,
        include: str = "base_token,quote_token,dex,network",
        page: int = 1,
    ) -> dict:
        """GET /onchain/pools/megafilter - filter pools across all networks.

        Defaults target the scout's job: newest Solana pools, at most
        24 hours old, sorted newest first.
        Returns the raw JSON:API payload ({"data": [...], "included": [...]}).
        """
        return self._get(
            "/onchain/pools/megafilter",
            params={
                "networks": networks,
                "sort": sort,
                "pool_created_hour_max": pool_created_hour_max,
                "pool_created_hour_min": pool_created_hour_min,
                "reserve_in_usd_min": reserve_in_usd_min,
                "fdv_usd_min": fdv_usd_min,
                "h24_volume_usd_min": h24_volume_usd_min,
                "checks": checks,
                "include": include,
                "page": page,
            },
        )

    def new_solana_pools(
        self,
        max_age_hours: int = 24,
        reserve_in_usd_min: float | None = 1000,
        fdv_usd_min: float | None = None,
        h24_volume_usd_min: float | None = None,
        page: int = 1,
    ) -> list[dict]:
        """Convenience wrapper: newest Solana pools <= max_age_hours old.

        Returns the list of pool objects (the "data" array of the payload).
        """
        payload = self.megafilter(
            networks="solana",
            sort="pool_created_at_desc",
            pool_created_hour_max=max_age_hours,
            reserve_in_usd_min=reserve_in_usd_min,
            fdv_usd_min=fdv_usd_min,
            h24_volume_usd_min=h24_volume_usd_min,
            page=page,
        )
        data = payload.get("data")
        if not isinstance(data, list):
            raise CoinGeckoError(
                None,
                f"malformed megafilter response: 'data' is "
                f"{type(data).__name__}, not a list",
            )
        return data

    # -- endpoint 2: Token Info --------------------------------------------
    def token_info(self, network: str, token_address: str) -> dict:
        """GET /onchain/networks/{network}/tokens/{address}/info.

        Security & trust fields: gt_score + gt_score_details, holders
        (count, distribution_percentage), mint_authority, freeze_authority,
        is_honeypot, is_nsfw, developer_holding_percentage,
        launchpad_details.graduation_percentage, gt_verified.
        Returns the "attributes" object of the payload.
        """
        payload = self._get(f"/onchain/networks/{network}/tokens/{token_address}/info")
        return self._attributes(payload, "token_info")

    # -- endpoint 3: Pool Data ---------------------------------------------
    def pool_data(self, network: str, pool_address: str) -> dict:
        """GET /onchain/networks/{network}/pools/{address}.

        Pool detail: base_token_price_usd, pool_created_at, fdv_usd,
        market_cap_usd, reserve_in_usd, volume_usd, transactions,
        locked_liquidity_percentage, launchpad_details.
        Returns the "attributes" object of the payload.
        """
        payload = self._get(f"/onchain/networks/{network}/pools/{pool_address}")
        return self._attributes(payload, "pool_data")

    # -- endpoint 5: Recent Trades by Pool Address -------------------------
    def pool_trades(
        self,
        network: str,
        pool_address: str,
        per_page: int = 300,
    ) -> list[dict]:
        """GET /onchain/networks/{network}/pools/{pool_address}/trades.

        Path CONFIRMED from the official reference
        (docs.coingecko.com/reference/pool-trades-contract-address,
        verified live 2026-12-08): returns the last 300 trades of the
        past 24h by default; `trading_period`/`cursor`/`per_page` need
        Analyst plan and above (we hold Analyst). Each item is a JSON:API
        object whose attributes carry kind ("buy"/"sell"), volume_in_usd,
        block_timestamp, tx_hash.
        Returns the raw "data" list (empty list when the pool has no
        trades in the window). Malformed shape raises CoinGeckoError.
        """
        payload = self._get(
            f"/onchain/networks/{network}/pools/{pool_address}/trades",
            params={"per_page": per_page},
        )
        data = payload.get("data")
        if not isinstance(data, list):
            raise CoinGeckoError(
                None,
                f"malformed pool_trades response: 'data' is "
                f"{type(data).__name__}, not a list",
            )
        return data

    # -- endpoint 4: Token Price -------------------------------------------
    def token_price(
        self,
        network: str,
        token_address: str,
        include_24hr_price_change: bool = True,
    ) -> dict:
        """GET /onchain/simple/networks/{network}/token_price/{address}.

        Live price in USD (+ 24h change when requested).
        Returns {"<address>": {"usd": ..., "usd_24h_change": ...}}.
        """
        params = {}
        if include_24hr_price_change:
            params["include_24hr_price_change"] = "true"
        return self._get(
            f"/onchain/simple/networks/{network}/token_price/{token_address}",
            params=params,
        )
