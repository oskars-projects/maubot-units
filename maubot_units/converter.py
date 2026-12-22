"""Offline unit conversion for the maubot-units plugin.

Only the Python standard library is used, so the plugin runs in any maubot
instance without extra dependencies.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


class ConversionError(ValueError):
    """The input was understood as a conversion, but it is not valid."""


@dataclass(frozen=True)
class Unit:
    symbol: str  # canonical display symbol
    dimension: str  # physical dimension, e.g. "length"
    factor: float  # value_in_base = value * factor + offset
    offset: float = 0.0


DIMENSION_NAMES = {
    "length": "length",
    "mass": "mass",
    "volume": "volume",
    "area": "area",
    "time": "time",
    "speed": "speed",
    "temperature": "temperature",
    "pressure": "pressure",
    "energy": "energy",
    "power": "power",
    "data": "data size",
    "angle": "angle",
    "currency": "currency",
}

# Preferred units shown when the message names no target unit, per dimension.
PREFERRED = {
    "length": ["km", "mi", "m", "ft"],
    "mass": ["kg", "lb", "g", "oz"],
    "volume": ["l", "gal", "ml", "pt"],
    "area": ["m²", "ft²", "ha", "acre"],
    "time": ["h", "min", "s", "d"],
    "speed": ["km/h", "mph", "m/s"],
    "temperature": ["°C", "°F", "K"],
    "pressure": ["bar", "psi", "kPa"],
    "energy": ["kWh", "kJ", "kcal"],
    "power": ["kW", "hp", "W"],
    "data": ["MB", "GB", "MiB"],
    "angle": ["deg", "rad"],
    "currency": ["USD", "EUR", "GBP", "BTC"],
}

_UNITS: list[tuple[Unit, tuple[str, ...]]] = []


def _add(symbol: str, dimension: str, factor: float, aliases: tuple[str, ...] = (), offset: float = 0.0) -> None:
    _UNITS.append((Unit(symbol, dimension, factor, offset), aliases))


# --- length (base: metre) ---
_add("m", "length", 1.0, ("metre", "meter", "metres", "meters"))
_add("km", "length", 1000.0, ("kilometre", "kilometer", "kilometres", "kilometers"))
_add("cm", "length", 0.01, ("centimetre", "centimeter", "centimetres", "centimeters"))
_add("mm", "length", 0.001, ("millimetre", "millimeter", "millimetres", "millimeters"))
_add("mi", "length", 1609.344, ("mile", "miles"))
_add("yd", "length", 0.9144, ("yard", "yards"))
_add("ft", "length", 0.3048, ("foot", "feet"))
_add("in", "length", 0.0254, ("inch", "inches"))
_add("nmi", "length", 1852.0, ("nauticalmile", "nauticalmiles"))

# --- mass (base: gram) ---
_add("g", "mass", 1.0, ("gram", "grams"))
_add("kg", "mass", 1000.0, ("kilogram", "kilograms"))
_add("mg", "mass", 0.001, ("milligram", "milligrams"))
_add("t", "mass", 1_000_000.0, ("tonne", "tonnes", "metricton"))
_add("lb", "mass", 453.59237, ("lbs", "pound", "pounds"))
_add("oz", "mass", 28.349523125, ("ounce", "ounces"))
_add("st", "mass", 6350.29318, ("stone", "stones"))

# --- volume (base: litre) ---
_add("l", "volume", 1.0, ("litre", "liter", "litres", "liters"))
_add("ml", "volume", 0.001, ("millilitre", "milliliter", "millilitres", "milliliters"))
_add("cl", "volume", 0.01, ("centilitre", "centiliter"))
_add("dl", "volume", 0.1, ("decilitre", "deciliter"))
_add("m³", "volume", 1000.0, ("m3", "cubicmetre", "cubicmeter"))
_add("gal", "volume", 3.785411784, ("gallon", "gallons", "usgal"))
_add("gal_imp", "volume", 4.54609, ("impgal", "imperialgallon", "ukgal"))
_add("qt", "volume", 0.946352946, ("quart", "quarts"))
_add("pt", "volume", 0.473176473, ("pint", "pints"))
_add("cup", "volume", 0.2365882365, ("cups",))
_add("floz", "volume", 0.0295735295625, ("fluidounce", "fluidounces"))
_add("tbsp", "volume", 0.01478676478125, ("tablespoon", "tablespoons"))
_add("tsp", "volume", 0.00492892159375, ("teaspoon", "teaspoons"))

# --- area (base: square metre) ---
_add("m²", "area", 1.0, ("m2", "sqm", "squaremetre", "squaremeter"))
_add("km²", "area", 1_000_000.0, ("km2", "sqkm"))
_add("cm²", "area", 0.0001, ("cm2",))
_add("ha", "area", 10_000.0, ("hectare", "hectares"))
_add("acre", "area", 4046.8564224, ("acres",))
_add("ft²", "area", 0.09290304, ("ft2", "sqft", "squarefoot", "squarefeet"))
_add("mi²", "area", 2_589_988.110336, ("mi2", "sqmi"))

# --- time (base: second) ---
_add("s", "time", 1.0, ("sec", "secs", "second", "seconds"))
_add("ms", "time", 0.001, ("millisecond", "milliseconds"))
_add("min", "time", 60.0, ("mins", "minute", "minutes"))
_add("h", "time", 3600.0, ("hr", "hrs", "hour", "hours"))
_add("d", "time", 86400.0, ("day", "days"))
_add("week", "time", 604800.0, ("weeks", "wk", "wks"))
_add("year", "time", 31_557_600.0, ("years", "yr", "yrs"))

# --- speed (base: metre per second) ---
_add("m/s", "speed", 1.0, ("mps", "metrepersecond", "meterspersecond"))
_add("km/h", "speed", 1 / 3.6, ("kmh", "kph", "kmhr", "kmperhour", "kmh-1"))
_add("mph", "speed", 0.44704, ("mi/h", "milesperhour"))
_add("kn", "speed", 0.5144444444444445, ("kt", "knot", "knots"))
_add("ft/s", "speed", 0.3048, ("fps",))

# --- temperature (base: kelvin) ---
_add("°C", "temperature", 1.0, ("°c", "c", "celsius", "degc"), offset=273.15)
_add("°F", "temperature", 5 / 9, ("°f", "f", "fahrenheit", "degf"), offset=273.15 - 32 * 5 / 9)
_add("K", "temperature", 1.0, ("k", "kelvin"), offset=0.0)

# --- pressure (base: pascal) ---
_add("Pa", "pressure", 1.0, ("pa", "pascal", "pascals"))
_add("kPa", "pressure", 1000.0, ("kpa",))
_add("hPa", "pressure", 100.0, ("hpa", "mbar", "mb"))
_add("bar", "pressure", 100_000.0, ("bars",))
_add("atm", "pressure", 101_325.0, ("atmosphere", "atmospheres"))
_add("psi", "pressure", 6894.757293168)
_add("torr", "pressure", 133.322368421, ("mmHg", "mmhg"))

# --- energy (base: joule) ---
_add("J", "energy", 1.0, ("j", "joule", "joules"))
_add("kJ", "energy", 1000.0, ("kj", "kilojoule", "kilojoules"))
_add("cal", "energy", 4.184, ("calorie", "calories"))
_add("kcal", "energy", 4184.0, ("kilocalorie", "kilocalories"))
_add("Wh", "energy", 3600.0, ("wh", "watthour", "watthours"))
_add("kWh", "energy", 3_600_000.0, ("kwh", "kilowatthour", "kilowatthours"))
_add("eV", "energy", 1.602176634e-19, ("ev", "electronvolt"))
_add("BTU", "energy", 1055.05585262, ("btu",))

# --- power (base: watt) ---
_add("W", "power", 1.0, ("w", "watt", "watts"))
_add("kW", "power", 1000.0, ("kw", "kilowatt", "kilowatts"))
_add("hp", "power", 745.6998715822702, ("horsepower",))

# --- data size (base: bit); decimal SI prefixes unless an "i" is present ---
_add("bit", "data", 1.0, ("bits",))
_add("B", "data", 8.0, ("b", "byte", "bytes"))
_add("kB", "data", 8_000.0, ("kb", "kilobyte", "kilobytes"))
_add("MB", "data", 8_000_000.0, ("mb", "megabyte", "megabytes"))
_add("GB", "data", 8_000_000_000.0, ("gb", "gigabyte", "gigabytes"))
_add("TB", "data", 8_000_000_000_000.0, ("tb", "terabyte", "terabytes"))
_add("KiB", "data", 8 * 1024.0, ("kib", "kibibyte", "kibibytes"))
_add("MiB", "data", 8 * 1024.0**2, ("mib", "mebibyte", "mebibytes"))
_add("GiB", "data", 8 * 1024.0**3, ("gib", "gibibyte", "gibibytes"))
_add("TiB", "data", 8 * 1024.0**4, ("tib", "tebibyte", "tebibytes"))
_add("kbit", "data", 1_000.0, ("kbit", "kilobit", "kilobits"))
_add("Mbit", "data", 1_000_000.0, ("mbit", "megabit", "megabits"))
_add("Gbit", "data", 1_000_000_000.0, ("gbit", "gigabit", "gigabits"))

# --- angle (base: radian) ---
_add("rad", "angle", 1.0, ("radian", "radians"))
_add("deg", "angle", 0.017453292519943295, ("degree", "degrees", "°"))
_add("turn", "angle", 6.283185307179586, ("turns", "rev", "revs", "revolution", "revolutions"))

# Case-insensitive alias index. Exact symbol and lowercased aliases both map in.
ALIASES: dict[str, Unit] = {}
for _unit, _aliases in _UNITS:
    ALIASES[_unit.symbol.lower()] = _unit
    for _alias in _aliases:
        ALIASES[_alias.lower()] = _unit

_BY_SYMBOL: dict[str, Unit] = {}
for _unit, _aliases in _UNITS:
    _BY_SYMBOL[_unit.symbol] = _unit

# Dynamic currency/crypto units, keyed by lowercased code. Their factor is the
# value of one unit in USD (base currency), filled in by set_currency_rates().
_CURRENCY_UNITS: dict[str, Unit] = {}


def set_currency_rates(prices_usd: dict[str, float] | None) -> None:
    """Install ``code -> USD per 1 unit`` prices; ``None`` disables currencies."""
    global _CURRENCY_UNITS
    units: dict[str, Unit] = {}
    for code, price in (prices_usd or {}).items():
        key = str(code).strip().lower()
        if not key:
            continue
        try:
            factor = float(price)
        except (TypeError, ValueError):
            continue
        if factor <= 0:
            continue
        units[key] = Unit(key.upper(), "currency", factor)
    _CURRENCY_UNITS = units


def currency_rates_loaded() -> bool:
    return bool(_CURRENCY_UNITS)


def lookup_unit(token: str) -> Unit | None:
    """Look up a unit token, case-insensitively and tolerating a trailing dot."""
    tok = token.strip().rstrip(".").lower()
    if not tok:
        return None
    unit = ALIASES.get(tok)
    if unit is not None:
        return unit
    return _CURRENCY_UNITS.get(tok)


_NUMBER = r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?"
_NUMBER_RE = re.compile(rf"^({_NUMBER})\s*(.+)$")


def _parse_number(raw: str) -> float:
    return float(raw.replace(",", ""))


def parse_number(text: str) -> tuple[float, str] | None:
    """Split a leading number off the text. Returns (value, rest) or None."""
    m = _NUMBER_RE.match(text.strip())
    if not m:
        return None
    return _parse_number(m.group(1)), m.group(2).strip()


def _split_target(rest: str) -> tuple[str, str | None]:
    # Normalise arrow-ish separators, then word separators.
    rest = re.sub(r"\s*(?:->|=>|→|=)\s*", " to ", rest)
    rest = re.sub(r"\s+", " ", rest).strip()
    parts = re.split(r"\s+(?:to|in|into|as)\s+", rest, maxsplit=1, flags=re.IGNORECASE)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    tokens = rest.split(" ")
    if len(tokens) == 1:
        return tokens[0], None
    if len(tokens) == 2:
        return tokens[0], tokens[1]
    raise ConversionError("Too many words — try e.g. `5 km to mi`.")


def format_number(value: float) -> str:
    """Compact human formatting: up to 6 significant-ish digits, no noise."""
    if value != value or value in (float("inf"), float("-inf")):
        return str(value)
    if value == 0:
        return "0"
    magnitude = abs(value)
    if magnitude >= 1e3:
        s = f"{value:,.2f}".rstrip("0").rstrip(".")
        return s if s != "-0" else "0"
    if magnitude >= 1e-4:
        s = f"{value:.6f}".rstrip("0").rstrip(".")
        return s if s != "-0" else "0"
    return f"{value:.6g}"


def convert_value(value: float, src: Unit, dst: Unit) -> float:
    if src.dimension != dst.dimension:
        raise ConversionError(
            f"Cannot convert {src.symbol} ({DIMENSION_NAMES[src.dimension]}) "
            f"to {dst.symbol} ({DIMENSION_NAMES[dst.dimension]})."
        )
    base = value * src.factor + src.offset
    return (base - dst.offset) / dst.factor


def _format_result(value: float, src: Unit, dst: Unit) -> str:
    result = convert_value(value, src, dst)
    return f"{format_number(value)} {src.symbol} = {format_number(result)} {dst.symbol}"


def convert(text: str, max_alternatives: int = 3) -> str | None:
    """Convert a string like ``5 km to mi``.

    Returns a reply string, or ``None`` when the text is not a conversion
    request at all (no number, unknown source unit, extra words). Raises
    ``ConversionError`` when the request is understood but invalid (unknown
    target unit, incompatible dimensions).
    """
    if not text or not text.strip():
        return None
    parsed = parse_number(text)
    if parsed is None:
        return None
    value, rest = parsed
    if not rest:
        return None
    try:
        src_token, dst_token = _split_target(rest)
    except ConversionError:
        return None
    src = lookup_unit(src_token)
    if src is None:
        return None
    if dst_token is not None:
        dst = lookup_unit(dst_token)
        if dst is None:
            raise ConversionError(f"Unknown unit: {dst_token}")
        return _format_result(value, src, dst)

    # No target unit given: show a few common units of the same dimension.
    candidates = []
    for sym in PREFERRED.get(src.dimension, []):
        cand = lookup_unit(sym)
        if cand is not None and cand is not src:
            candidates.append(cand)
    candidates = candidates[: max(1, int(max_alternatives))]
    if not candidates:
        return None
    parts = [f"{format_number(convert_value(value, src, cand))} {cand.symbol}" for cand in candidates]
    return f"{format_number(value)} {src.symbol} = " + " · ".join(parts)
