# maubot-units

A maubot Matrix plugin for unit conversion in rooms (plugin id `net.frkl.maubot.units`).
See `README.md` for usage, layout and install steps.

- Load the `maubot-plugins` skill before changing plugin code or building `.mbp` files.
- Conversion logic lives in `maubot_units/converter.py` and is stdlib only; keep it that way so the plugin has no dependencies beyond maubot.
- Run tests with `.venv/bin/python -m pytest -q` (dev deps: `maubot`, `pytest`, `pytest-asyncio` in `.venv`), and rebuild with `.venv/bin/mbc build` after changes.
- Keep `README.md` usage examples in sync with actual converter output; `base-config.yaml` documents the instance config defaults.
- `net.frkl.maubot.units-v0.1.0.mbp` is a build artifact (gitignored) — rebuild rather than hand-editing it.
