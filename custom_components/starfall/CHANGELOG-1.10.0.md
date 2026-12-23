# STARFALL Home Assistant Integration 1.10.0

## Turn-start events

- Emits `starfall_player_turn_started` once for each player when the server's turn number advances.
- Event data includes `turn`, `player_id`, `player_name`, `ready`, and `server_url`.
- Does not emit an event on initial startup or repeat events during normal polling.
- Lets Home Assistant automations route notifications to the phone or device assigned to that player.
- Does not hard-code mobile notification services or require changes/recompilation to the Android clients.

## Compatibility

- Preserves existing sensor unique IDs, services, config-entry behavior, panel URLs, and WebSocket command contract.
- Does not change the STARFALL server, campaign save format, game clients, or Docker volumes.
