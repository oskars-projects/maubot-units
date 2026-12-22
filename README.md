# maubot-units

A small [maubot](https://github.com/maubot/maubot) plugin that converts units in Matrix rooms.
Stdlib only — no extra dependencies beyond maubot itself.

Plugin id: `net.frkl.maubot.units`

## Usage

Commands (aliases `!convert`, `!u`, `!units`):

```
!u 5 km to mi          → 5 km = 3.106856 mi
!convert 100 °C to °F  → 100 °C = 212 °F
!u 10 kg               → 10 kg = 22.046226 lb · 10,000 g · 352.739619 oz
!u 100 USD to EUR      → 100 USD = 93.584341 EUR
!u 0.5 BTC to USD      → 0.5 BTC = 22,369.16 USD
!u 1 ETH to BTC        → 1 ETH = 0.032614 BTC
!u                     → help
```

The separator can be `to`, `in`, `into`, `as`, `->`, `→` or `=`. A bare
`<number> <unit> <unit>` also works (`!u 10 kg lb`).

**Passive mode** (on by default): a message that is *entirely* a conversion,
like `5 km to mi` or `1 GiB in MB`, is answered without a command prefix.
Set `passive_enabled: false` in the plugin instance config to require commands.
Anything that is not a pure conversion (`2 days ago I moved house`) is ignored.

Supported dimensions: length, mass, volume, area, time, speed, temperature,
pressure, energy, power, data size, angle, currencies and crypto.

Notes:

- Currencies and crypto use the 3-letter codes (`USD`, `EUR`, `GBP`, `JPY`,
  `BTC`, `ETH`, `SOL`, `USDT`, …). Fiat↔fiat, fiat↔crypto and crypto↔crypto
  all work. Live rates are fetched from
  [fawazahmed0/currency-api](https://github.com/fawazahmed0/exchange-api)
  (no API key, ~340 codes) on startup and refreshed every
  `currency_refresh_hours` (default 6). Set `currency_enabled: false` to turn
  the feature off. If rates are unavailable, currency codes are not recognised.
- `cup` stays the volume unit (the Cuban peso code CUP is shadowed).
- Volume `gal`/`gal_imp`, `pt`, `cup`, `floz`, `tbsp`, `tsp` are US measures;
  `gal_imp` is the imperial gallon.
- Data `kB/MB/GB/TB` are decimal (1 MB = 1,000,000 bytes), `KiB/MiB/GiB/TiB`
  are binary. `B`/`byte` = 8 bits.
- Decimals use a dot; commas are accepted as thousands separators.
- Multi-word units (`sq ft`, `fl oz`) are not parsed — use the single-token
  aliases (`sqft`, `floz`).

## Layout

```
maubot.yaml              plugin manifest
base-config.yaml         default instance config
maubot_units/
  __init__.py            UnitsBot: commands + passive handler + config
  converter.py           unit table, parser, formatter (stdlib only)
  rates.py               live fiat/crypto exchange-rate fetch (stdlib only)
tests/test_converter.py  tests for the core and the handler pipeline
```

## Develop

```bash
uv venv
uv pip install maubot pytest pytest-asyncio
.venv/bin/python -m pytest -q
.venv/bin/mbc build          # writes net.frkl.maubot.units-<version>.mbp
```

## Install in maubot

Upload the built `.mbp` in the maubot admin panel (Plugins → upload), then
create a plugin instance for the bot and set its config if needed.
Or, with `mbc` configured against the instance:

```bash
.venv/bin/mbc build --upload
```

The bot needs to be invited to the rooms where it should answer.

## Releases

Pushing a tag `v<version>` (matching `version` in `maubot.yaml`) runs the
Release workflow: tests, `mbc build`, and a GitHub release with the `.mbp`
attached as a downloadable asset.
