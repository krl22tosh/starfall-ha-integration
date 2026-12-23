from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


def _players(data):
    return data.get("players") or []


def _frontier(data):
    return data.get("livingFrontier") or {}


def _living_systems(data):
    return data.get("livingSystems") or {}


def _economy_players(data):
    result = []
    for player in _players(data):
        civ = player.get("civ") or {}
        result.append({
            "id": player.get("id"),
            "name": player.get("name"),
            "resources": civ.get("resources") or {},
            "cities": civ.get("cities", 0),
            "population": civ.get("population", 0),
            "income": civ.get("realTimeIncome") or {},
            "net": civ.get("realTimeNet") or {},
            "feedback": civ.get("economyFeedback") or {},
        })
    return result


class StarfallSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, unique_suffix, name, value_fn, attrs_fn, suggested_object_id=None, unit=None):
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_{unique_suffix}"
        if suggested_object_id:
            self._attr_suggested_object_id = suggested_object_id
        if unit:
            self._attr_native_unit_of_measurement = unit
        self._attr_name = name
        self._value_fn = value_fn
        self._attrs_fn = attrs_fn
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.base_url)},
            "name": "STARFALL Game Server",
            "manufacturer": "STARFALL",
            "model": "Descent Protocol",
        }

    @property
    def native_value(self):
        return self._value_fn(self.coordinator.data or {})

    @property
    def extra_state_attributes(self):
        return self._attrs_fn(self.coordinator.data or {})


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]

    def game_attributes(data):
        admin = data.get("admin") or {}
        galactic = data.get("galactic") or {}
        living = _living_systems(data)
        economy = living.get("economy") or {}
        frontier = _frontier(data)
        return {
            "player_url": f"{coordinator.base_url}/player",
            "server_url": coordinator.base_url,
            "server_version": data.get("version"),
            "phase": data.get("phase"),
            "paused": data.get("paused"),
            "resolving": data.get("resolving"),
            "mode": data.get("mode"),
            "turn_based": True,
            "galaxy": data.get("galaxy", {}),
            "scenario_count": data.get("scenario_count", 0),
            "scenario_catalog": data.get("scenario_catalog", []),
            "difficulty": data.get("diff"),
            "objective": data.get("objective"),
            "players": admin.get("players", data.get("players", [])),
            "stats": admin,
            "resources": data.get("empire", {}),
            "hostile_fleets": admin.get("hostileCount", 0),
            "active_contracts": galactic.get("activeContracts", []),
            "expeditions": galactic.get("expeditions", []),
            "convoys": galactic.get("convoys", []),
            "refugees": galactic.get("refugees", []),
            "frontier_discoveries": frontier.get("discoveries", []),
            "frontier_regions": frontier.get("regions", []),
            "independent_civilizations": frontier.get("independentCivilizations", []),
            "economy_market": economy.get("market", {}),
            "economy_ledger": economy.get("ledger", []),
            "player_economies": _economy_players(data),
        }

    def frontier_attributes(data):
        frontier = _frontier(data)
        return {
            "discoveries": frontier.get("discoveries", []),
            "regions": frontier.get("regions", []),
            "history": frontier.get("history", []),
            "news": frontier.get("news", []),
            "milestones": frontier.get("milestones", {}),
            "beyond": frontier.get("beyond", {}),
            "ancient": frontier.get("ancient", {}),
            "last_updated_turn": data.get("turn", 0),
        }

    def civilization_attributes(data):
        frontier = _frontier(data)
        return {
            "civilizations": frontier.get("independentCivilizations", []),
            "last_updated_turn": data.get("turn", 0),
        }

    def economy_attributes(data):
        living = _living_systems(data)
        economy = living.get("economy") or {}
        return {
            "players": _economy_players(data),
            "market": economy.get("market", {}),
            "ledger": economy.get("ledger", []),
            "simulation": economy.get("simulation", "continuous"),
            "elapsed_seconds": economy.get("elapsed", 0),
            "last_updated_turn": data.get("turn", 0),
        }

    async_add_entities([
        StarfallSensor(
            coordinator, "game", "Game",
            lambda d: d.get("turn", 0),
            game_attributes,
            suggested_object_id="starfall_game",
        ),
        StarfallSensor(
            coordinator, "frontier_discoveries", "Frontier Discoveries",
            lambda d: len((_frontier(d).get("discoveries") or [])),
            frontier_attributes,
        ),
        StarfallSensor(
            coordinator, "independent_civilizations", "Independent Civilizations",
            lambda d: len((_frontier(d).get("independentCivilizations") or [])),
            civilization_attributes,
        ),
        StarfallSensor(
            coordinator, "economy", "Economy Credit Net",
            lambda d: round(sum(
                float((player.get("civ") or {}).get("realTimeNet", {}).get("credits", 0) or 0)
                for player in _players(d)
            ), 3),
            economy_attributes,
            unit="credits/min",
        ),
    ])
