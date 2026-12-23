# STARFALL Home Assistant Integration 1.9.0

## STARFALL 12.16.4 compatibility

- Exposes persistent Living Frontier discoveries and region records in Home Assistant.
- Adds a dedicated Frontier Discoveries sensor with discovery history, milestones, and Beyond/ancient progression attributes.
- Adds an Independent Civilizations sensor with autonomous civilization frontier status.
- Adds an Economy Credit Net sensor and per-player economy attributes, including resource stocks, production, net rates, city breakdowns, shortages, market prices, and recent ledger entries.
- Extends the existing Game sensor with server URL/version, frontier, independent civilization, market, ledger, and per-player economy data.
- Preserves existing sensor unique IDs, services, config-entry behavior, panel URLs, and WebSocket command contract.
- Does not change GM access, routes, authentication, token behavior, or CORS.
