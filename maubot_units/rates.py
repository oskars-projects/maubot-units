"""Live exchange rates for fiat and crypto currencies (stdlib only).

Rates come from the free fawazahmed0/currency-api (JSON, no API key, updated
daily). It publishes one table per base currency covering both fiat currencies
and crypto coins, so a single fetch is enough for fiat<->crypto and
crypto<->crypto conversion.
"""

from __future__ import annotations

import asyncio
import json
import urllib.request

# Primary CDN plus the project's own fallback host.
RATES_URLS = (
    "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json",
    "https://latest.currency-api.pages.dev/v1/currencies/usd.json",
)


class RateFetchError(RuntimeError):
    """The exchange-rate payload could not be fetched or understood."""


def parse_rates_payload(payload: dict) -> dict[str, float]:
    """Turn a ``usd.json`` payload into ``code -> USD per 1 unit`` prices."""
    if not isinstance(payload, dict):
        raise RateFetchError("Rates payload is not an object")
    table = payload.get("usd")
    if not isinstance(table, dict) or not table:
        raise RateFetchError("Rates payload has no 'usd' table")
    prices: dict[str, float] = {"usd": 1.0}
    for code, rate in table.items():
        try:
            value = float(rate)
        except (TypeError, ValueError):
            continue
        if value > 0:
            prices[str(code).lower()] = 1.0 / value
    if len(prices) < 2:
        raise RateFetchError("Rates payload had no usable entries")
    return prices


def _fetch_sync(url: str, timeout: float) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "maubot-units"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_rates_sync(timeout: float = 20.0, urls: tuple[str, ...] = RATES_URLS) -> dict[str, float]:
    errors = []
    for url in urls:
        try:
            return parse_rates_payload(_fetch_sync(url, timeout))
        except Exception as e:  # try the next mirror
            errors.append(f"{url}: {e}")
    raise RateFetchError("; ".join(errors))


async def fetch_rates(timeout: float = 20.0, urls: tuple[str, ...] = RATES_URLS) -> dict[str, float]:
    """Fetch rates off the event loop so a slow mirror never stalls the bot."""
    return await asyncio.to_thread(fetch_rates_sync, timeout, urls)
