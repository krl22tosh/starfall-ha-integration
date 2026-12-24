# STARFALL Home Assistant Integration

Integration version 1.10.1 connects Home Assistant to STARFALL using the game server URL only. No STARFALL administrator token is requested, stored, or sent.

## Installation

1. Copy `custom_components/starfall` into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.
3. Open **Settings → Devices & services → Add integration** and select **STARFALL**.
4. Enter the STARFALL server URL, for example `http://your-starfall-host:8090`.
5. The integration creates the STARFALL game sensor, Game Master sidebar panel, and separate Player launcher panel.

## Turn-start notifications

When STARFALL advances to a new round, the integration fires one Home Assistant event for each player:

- Event: `starfall_player_turn_started`
- `turn`: new round number
- `player_id`: stable STARFALL player ID
- `player_name`: display name
- `ready`: whether that player is already marked ready
- `server_url`: configured STARFALL server URL

The integration establishes its initial turn as a baseline, so it does not send a notification just because Home Assistant starts or reloads. Repeated coordinator polls do not repeat the event. Create a Home Assistant automation using this event and route it to the mobile notification service assigned to the matching `player_id`. The integration deliberately does not assume which phone belongs to which player.

Example automation trigger:

```yaml
trigger:
  - platform: event
    event_type: starfall_player_turn_started
```

Add a condition or choose action using `trigger.event.data.player_id` to send the alert to the correct player's device.

## Access model

The STARFALL server's Game Master HTTP and Socket.IO controls are intentionally open without a STARFALL application token, as requested. The Home Assistant sidebar panel is still registered with Home Assistant's native administrator-role requirement, and the map WebSocket command still checks the logged-in Home Assistant user's administrator role. Those are Home Assistant permissions, not a STARFALL token.

**Network warning:** Anyone who can reach the STARFALL server can use its Game Master controls, including pausing, restarting, changing settings, creating a new galaxy, and deleting players. Keep the server on a trusted LAN or VPN and do not expose port 8090 directly to the public internet.

## Home Assistant light integration

The optional light-show feature still uses a Home Assistant long-lived access token to call Home Assistant's own REST API. That token is unrelated to the removed STARFALL administrator token and remains necessary if you enable the light show.

## Existing services

- `starfall.gm_action`: pause/resume, advance, restart, quick/standard campaign, difficulty, Signal turn, timer, traitor, surge, Leviathan, spawn, supply grant, objective and scene controls.
- `starfall.new_galaxy`: start a new campaign from a named scenario using its canonical seed. Optional `seed` and `randomize_contents` override the canonical contents.
- `starfall.delete_player`: remove a player from the current campaign.
- `starfall.refresh`: request an immediate state refresh.

The Game Master map websocket remains admin-only. The player sidebar panel is available without administrator privileges; the GM sidebar remains administrator-only. No STARFALL bearer token is required.
