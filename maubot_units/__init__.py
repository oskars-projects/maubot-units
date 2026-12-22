"""maubot plugin: unit conversion in Matrix rooms.

Commands:
    !convert 5 km to mi   (aliases: !u, !units)
    !u 5 km               (lists a few common units)

Optional passive mode: bare messages like "5 km to mi" are answered without a
command prefix. Controlled by ``passive_enabled`` in the instance config.

Fiat currencies and crypto are converted with live exchange rates fetched on
startup and refreshed periodically (``currency_enabled`` /
``currency_refresh_hours``).
"""

from __future__ import annotations

import asyncio
from typing import Type

from maubot import MessageEvent, Plugin
from maubot.handlers import command
from mautrix.util.config import BaseProxyConfig, ConfigUpdateHelper

from . import rates as rate_source
from .converter import ConversionError, convert, currency_rates_loaded, set_currency_rates

HELP_TEXT = (
    "**Unit conversion**\n"
    "- `!convert 5 km to mi` — convert between two units\n"
    "- `!u 10 kg` — show a few common conversions\n"
    "- `!u 100 USD to EUR` / `!u 0.5 BTC to USD` — fiat and crypto (live rates)\n"
    "- aliases: `!u`, `!units`\n"
    "Supported: length, mass, volume, area, time, speed, temperature, pressure, "
    "energy, power, data size, angle, currencies and crypto."
)


class Config(BaseProxyConfig):
    def do_update(self, helper: ConfigUpdateHelper) -> None:
        helper.copy("passive_enabled")
        helper.copy("max_alternatives")
        helper.copy("currency_enabled")
        helper.copy("currency_refresh_hours")


class UnitsBot(Plugin):
    async def start(self) -> None:
        self.config.load_and_update()
        self._rates_task: asyncio.Task | None = None
        if self.config["currency_enabled"]:
            self._rates_task = asyncio.create_task(self._refresh_rates_loop())
        else:
            set_currency_rates(None)

    async def stop(self) -> None:
        task = getattr(self, "_rates_task", None)
        if task is not None:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            self._rates_task = None

    async def _refresh_rates_loop(self) -> None:
        while True:
            try:
                prices = await rate_source.fetch_rates()
                set_currency_rates(prices)
                self.log.info("Loaded exchange rates for %d currencies", len(prices))
            except asyncio.CancelledError:
                raise
            except Exception as e:
                self.log.warning("Failed to fetch exchange rates: %s", e)
            try:
                hours = float(self.config["currency_refresh_hours"])
            except (KeyError, TypeError, ValueError):
                hours = 6.0
            await asyncio.sleep(max(1.0, hours) * 3600)

    @classmethod
    def get_config_class(cls) -> Type[BaseProxyConfig]:
        return Config

    async def _answer(self, evt: MessageEvent, text: str, passive: bool) -> None:
        try:
            answer = convert(text, max_alternatives=self.config["max_alternatives"])
        except ConversionError as e:
            if not passive:
                await evt.reply(f"⚠️ {e}")
            return
        if answer is None:
            if not passive:
                hint = "Couldn't parse that. Try `5 km to mi`, or `10 kg` for a few common units."
                try:
                    currency_enabled = bool(self.config["currency_enabled"])
                except KeyError:
                    currency_enabled = False
                if currency_enabled and not currency_rates_loaded():
                    hint += " Exchange rates aren't loaded yet — try again in a moment."
                await evt.reply(hint)
            return
        await evt.reply(answer)

    @command.new(
        name="convert",
        aliases=("u", "units"),
        help="Convert between units, e.g. !u 5 km to mi",
        require_subcommand=False,
    )
    @command.argument("expr", pass_raw=True, required=False)
    async def convert_cmd(self, evt: MessageEvent, expr: str = "") -> None:
        if not expr or not expr.strip():
            await evt.reply(HELP_TEXT)
            return
        await self._answer(evt, expr, passive=False)

    @command.passive(r"^[-+]?\d+(?:,\d{3})*(?:\.\d+)?(?:[eE][-+]?\d+)?\s*[^\s\d].*$", case_insensitive=True)
    async def passive_convert(self, evt: MessageEvent, match) -> None:
        if not self.config["passive_enabled"]:
            return
        body = (evt.content.body or "").strip()
        if body.startswith("!"):
            return
        await self._answer(evt, body, passive=True)
