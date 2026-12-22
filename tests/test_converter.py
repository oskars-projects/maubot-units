"""Tests for the conversion core and the plugin command/passive handlers."""

import asyncio

import pytest
from mautrix.types import MessageType

from maubot_units import UnitsBot
from maubot_units.converter import ConversionError, convert, set_currency_rates
from maubot_units.rates import RateFetchError, parse_rates_payload


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("5 km to mi", "5 km = 3.106856 mi"),
        ("5km->mi", "5 km = 3.106856 mi"),
        ("10 kg to lb", "10 kg = 22.046226 lb"),
        ("10 kg lb", "10 kg = 22.046226 lb"),
        ("100 °C to °F", "100 °C = 212 °F"),
        ("32 °F to °C", "32 °F = 0 °C"),
        ("0 °C to K", "0 °C = 273.15 K"),
        ("10 m/s to km/h", "10 m/s = 36 km/h"),
        ("1 gal to l", "1 gal = 3.785412 l"),
        ("1 GiB to MB", "1 GiB = 1,073.74 MB"),
        ("1 inch in cm", "1 in = 2.54 cm"),
        ("5 ft to m", "5 ft = 1.524 m"),
        ("1 atm to bar", "1 atm = 1.01325 bar"),
        ("1 kWh to kJ", "1 kWh = 3,600 kJ"),
        ("90 deg to rad", "90 deg = 1.570796 rad"),
        ("1.5 hours to min", "1.5 h = 90 min"),
        ("-40 °F to °C", "-40 °F = -40 °C"),
        ("2000 m to km", "2,000 m = 2 km"),
        ("1,000 m to km", "1,000 m = 1 km"),
    ],
)
def test_convert_directed(text, expected):
    assert convert(text) == expected


def test_alternatives_without_target():
    out = convert("5 km")
    assert out.startswith("5 km = ")
    assert "mi" in out and "m" in out
    assert out.count("·") == 2  # default max_alternatives=3


def test_max_alternatives_respected():
    out = convert("10 kg", max_alternatives=2)
    assert out.count("·") == 1


def test_not_a_conversion():
    assert convert("2 days ago I moved house") is None
    assert convert("just some text") is None
    assert convert("") is None
    assert convert("5 flurbles to mi") is None


def test_unknown_target_raises():
    with pytest.raises(ConversionError, match="Unknown unit"):
        convert("5 km to flurbles")


def test_dimension_mismatch_raises():
    with pytest.raises(ConversionError, match="Cannot convert"):
        convert("5 km to kg")


# --- currency / crypto conversions with injected rates ---

@pytest.fixture
def currency_rates():
    set_currency_rates(
        {
            "usd": 1.0,
            "eur": 1.10,
            "gbp": 1.25,
            "jpy": 0.0065,
            "btc": 60000.0,
            "eth": 3000.0,
            "cup": 0.04,
        }
    )
    yield
    set_currency_rates(None)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("100 USD to EUR", "100 USD = 90.909091 EUR"),
        ("100 usd in eur", "100 USD = 90.909091 EUR"),
        ("1 BTC to USD", "1 BTC = 60,000 USD"),
        ("0.5 ETH to BTC", "0.5 ETH = 0.025 BTC"),
        ("1 BTC to ETH", "1 BTC = 20 ETH"),
        ("1000 USD in BTC", "1,000 USD = 0.016667 BTC"),
        ("100 EUR to BTC", "100 EUR = 0.001833 BTC"),
        ("100 EUR to JPY", "100 EUR = 16,923.08 JPY"),
    ],
)
def test_currency_convert(currency_rates, text, expected):
    assert convert(text) == expected


def test_currency_alternatives_without_target(currency_rates):
    out = convert("1 BTC")
    assert out == "1 BTC = 60,000 USD · 54,545.45 EUR · 48,000 GBP"


def test_currency_unknown_target_when_rates_loaded(currency_rates):
    with pytest.raises(ConversionError, match="Unknown unit"):
        convert("5 USD to XYZ")


def test_currency_unavailable_without_rates():
    set_currency_rates(None)
    assert convert("100 USD to EUR") is None


def test_static_units_win_over_currency_code(currency_rates):
    # "cup" is a volume unit and also a currency code; the volume unit wins.
    assert convert("1 cup to ml") == "1 cup = 236.588236 ml"


def test_currency_cross_dimension_rejected(currency_rates):
    with pytest.raises(ConversionError, match="Cannot convert"):
        convert("5 USD to kg")


def test_parse_rates_payload():
    prices = parse_rates_payload({"date": "2026-12-22", "usd": {"eur": 2.0, "btc": 0.00002}})
    assert prices["usd"] == 1.0
    assert prices["eur"] == pytest.approx(0.5)
    assert prices["btc"] == pytest.approx(50000.0)


@pytest.mark.parametrize("payload", [None, {}, {"usd": {}}, {"usd": "nope"}])
def test_parse_rates_payload_rejects_garbage(payload):
    with pytest.raises(RateFetchError):
        parse_rates_payload(payload)


# --- plugin handler tests with a fake MessageEvent ---

class FakeContent:
    def __init__(self, body):
        self.body = body
        self.msgtype = MessageType.TEXT


class FakeClient:
    mxid = "@units:frkl.dev"


class FakeEvent:
    def __init__(self, body):
        self.content = FakeContent(body)
        self.sender = "@markus:frkl.dev"
        self.client = FakeClient()
        self.replies = []

    async def reply(self, text, **kwargs):
        self.replies.append(text)
        return "evt"


def _make_plugin(passive_enabled=True, max_alternatives=3, currency_enabled=False):
    """Instantiate UnitsBot without maubot's runtime, using only its config."""
    plugin = UnitsBot.__new__(UnitsBot)
    plugin.config = {
        "passive_enabled": passive_enabled,
        "max_alternatives": max_alternatives,
        "currency_enabled": currency_enabled,
    }
    return plugin


def test_command_dispatch_convert():
    plugin = _make_plugin()
    evt = FakeEvent("!u 5 km to mi")
    asyncio.run(plugin.convert_cmd(evt))
    assert evt.replies == ["5 km = 3.106856 mi"]


def test_command_dispatch_long_name_and_alias():
    plugin = _make_plugin()
    for body in ("!convert 10 kg to lb", "!units 10 kg to lb"):
        evt = FakeEvent(body)
        asyncio.run(plugin.convert_cmd(evt))
        assert evt.replies == ["10 kg = 22.046226 lb"]


def test_command_shows_help_without_args():
    plugin = _make_plugin()
    evt = FakeEvent("!u")
    asyncio.run(plugin.convert_cmd(evt))
    assert evt.replies and "Unit conversion" in evt.replies[0]


def test_command_reports_bad_input():
    plugin = _make_plugin()
    evt = FakeEvent("!u banana")
    asyncio.run(plugin.convert_cmd(evt))
    assert evt.replies and "Couldn't parse" in evt.replies[0]


def test_command_reports_unknown_unit():
    plugin = _make_plugin()
    evt = FakeEvent("!u 5 km to flurbles")
    asyncio.run(plugin.convert_cmd(evt))
    assert evt.replies and "Unknown unit" in evt.replies[0]


def test_command_ignores_other_commands():
    plugin = _make_plugin()
    evt = FakeEvent("!new 5 km to mi")
    asyncio.run(plugin.convert_cmd(evt))
    assert evt.replies == []


def test_passive_replies_when_enabled():
    plugin = _make_plugin(passive_enabled=True)
    evt = FakeEvent("5 km to mi")
    asyncio.run(plugin.passive_convert(evt))
    assert evt.replies == ["5 km = 3.106856 mi"]


def test_passive_silent_when_disabled():
    plugin = _make_plugin(passive_enabled=False)
    evt = FakeEvent("5 km to mi")
    asyncio.run(plugin.passive_convert(evt))
    assert evt.replies == []


def test_passive_silent_for_non_conversion():
    plugin = _make_plugin()
    for body in ("2 days ago I moved house", "5 km to kg", "5 banana to mi"):
        evt = FakeEvent(body)
        asyncio.run(plugin.passive_convert(evt))
        assert evt.replies == [], body


def test_passive_silent_for_command_prefixed_message():
    plugin = _make_plugin()
    evt = FakeEvent("!5 km to mi")
    asyncio.run(plugin.passive_convert(evt))
    assert evt.replies == []


def test_command_and_passive_convert_currency(currency_rates):
    plugin = _make_plugin(currency_enabled=True)
    evt = FakeEvent("!u 100 USD to EUR")
    asyncio.run(plugin.convert_cmd(evt))
    assert evt.replies == ["100 USD = 90.909091 EUR"]

    evt = FakeEvent("0.5 BTC to ETH")
    asyncio.run(plugin.passive_convert(evt))
    assert evt.replies == ["0.5 BTC = 10 ETH"]


def test_command_hints_when_rates_not_loaded():
    set_currency_rates(None)
    plugin = _make_plugin(currency_enabled=True)
    evt = FakeEvent("!u 100 USD to EUR")
    asyncio.run(plugin.convert_cmd(evt))
    assert evt.replies and "Exchange rates aren't loaded yet" in evt.replies[0]
