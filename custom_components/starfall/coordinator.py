from __future__ import annotations

from datetime import timedelta
import logging

from aiohttp import ClientError, ClientTimeout
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_URL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class StarfallCoordinator(DataUpdateCoordinator):
    def __init__(self, hass: HomeAssistant, entry):
        self.hass = hass
        self.base_url = entry.data[CONF_URL].rstrip("/")
        self.session = async_get_clientsession(hass)
        self._last_observed_turn: int | None = None
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )

    def _emit_turn_events(self, state: dict) -> None:
        """Emit one Home Assistant event for each player when a new round begins."""
        try:
            turn = int(state.get("turn", 0))
        except (TypeError, ValueError):
            return

        previous_turn = self._last_observed_turn
        self._last_observed_turn = turn
        # The initial coordinator refresh is a baseline, not a new turn.
        # A strict increase also prevents duplicate events on ordinary polls.
        if previous_turn is None or turn <= previous_turn:
            return

        players = (state.get("admin") or {}).get("players") or state.get("players") or []
        for player in players:
            if not isinstance(player, dict):
                continue
            player_id = player.get("id")
            if player_id is None:
                continue
            self.hass.bus.async_fire(
                f"{DOMAIN}_player_turn_started",
                {
                    "turn": turn,
                    "player_id": str(player_id),
                    "player_name": str(player.get("name") or player_id),
                    "ready": bool(player.get("ready", False)),
                    "server_url": self.base_url,
                },
            )

    async def _async_update_data(self):
        try:
            async with self.session.get(
                f"{self.base_url}/api/admin/state",
                timeout=ClientTimeout(total=8),
            ) as response:
                response.raise_for_status()
                payload = await response.json()
                state = payload["state"]
            try:
                async with self.session.get(
                    f"{self.base_url}/api/admin/galaxy/options",
                    timeout=ClientTimeout(total=8),
                ) as response:
                    response.raise_for_status()
                    options = await response.json()
                state["scenario_catalog"] = options.get("maps", [])
            except (ClientError, TimeoutError, ValueError) as err:
                _LOGGER.warning("STARFALL scenario catalog is temporarily unavailable: %s", err)
                state["scenario_catalog"] = []
            state["scenario_count"] = len(state["scenario_catalog"])
            try:
                async with self.session.get(
                    f"{self.base_url}/healthz",
                    timeout=ClientTimeout(total=5),
                ) as response:
                    response.raise_for_status()
                    health = await response.json()
                state["version"] = health.get("version")
                state["health"] = health
            except (ClientError, TimeoutError, ValueError):
                # Health metadata is optional; a working state API remains usable.
                state.setdefault("version", None)
            self._emit_turn_events(state)
            return state
        except (ClientError, TimeoutError, KeyError, ValueError) as err:
            raise UpdateFailed(f"STARFALL server unavailable: {err}") from err

    async def action(self, action: str, text: str | None = None):
        body = {"action": action}
        if text is not None:
            body["text"] = text
        async with self.session.post(
            f"{self.base_url}/api/admin/action",
            json=body,
            timeout=ClientTimeout(total=12),
        ) as response:
            payload = await response.json()
            if response.status >= 400 or not payload.get("ok"):
                raise RuntimeError(payload.get("error", "STARFALL command failed"))
        await self.async_request_refresh()
        return payload

    async def new_galaxy(self, map_id: str, seed: int | None = None, randomize_contents: bool = False):
        body = {"mapId": map_id, "randomizeContents": bool(randomize_contents)}
        if seed is not None:
            body["seed"] = int(seed)
        async with self.session.post(
            f"{self.base_url}/api/admin/galaxy/new",
            json=body,
            timeout=ClientTimeout(total=30),
        ) as response:
            payload = await response.json()
            if response.status >= 400 or not payload.get("ok"):
                raise RuntimeError(payload.get("error", "Could not generate STARFALL galaxy"))
        await self.async_request_refresh()
        return payload

    async def delete_player(self, player_id: str):
        async with self.session.delete(
            f"{self.base_url}/api/admin/players/{player_id}",
            timeout=ClientTimeout(total=12),
        ) as response:
            payload = await response.json()
            if response.status >= 400 or not payload.get("ok"):
                raise RuntimeError(payload.get("error", "Could not delete player"))
        await self.async_request_refresh()
        return payload
