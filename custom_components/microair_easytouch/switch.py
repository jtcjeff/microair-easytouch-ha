"""Per-zone "Auto heat source" switch for Micro-Air EasyTouch (BLE only).

When on, a zone with both a furnace and a heat pump heats with the heat pump
while it's warmer outside than the zone's "Heat pump cutoff", and switches to
the furnace at or below it. Off by default.
"""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_MAC_ADDRESS, DOMAIN
from .coordinator import MicroAirBLECoordinator


def auto_heat_zones(coordinator: MicroAirBLECoordinator, zone_count: int) -> list[int]:
    """Zones that can heat with both a furnace and a heat pump."""
    zones = sorted((coordinator.data or {}).keys()) or list(range(zone_count))
    return [z for z in zones if coordinator.auto_heat_eligible(z)]


def zone_device_info(entry: ConfigEntry, mac: str) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, mac)},
        name=entry.title,
        manufacturer="Micro-Air",
        model="EasyTouch RV Thermostat",
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    entry_data = hass.data[DOMAIN][entry.entry_id]
    coordinator: MicroAirBLECoordinator = entry_data["coordinator"]
    mac = entry.data[CONF_MAC_ADDRESS]
    async_add_entities(
        MicroAirAutoHeatSwitch(coordinator, entry, mac, zone)
        for zone in auto_heat_zones(coordinator, entry_data["zone_count"])
    )


class MicroAirAutoHeatSwitch(CoordinatorEntity, SwitchEntity, RestoreEntity):
    """Pick heat pump or furnace automatically from the outdoor temperature."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:thermometer-auto"

    def __init__(
        self,
        coordinator: MicroAirBLECoordinator,
        entry: ConfigEntry,
        mac: str,
        zone: int,
    ) -> None:
        super().__init__(coordinator)
        self._zone = zone
        self._attr_name = f"Zone {zone + 1} Auto heat source"
        self._attr_unique_id = f"{DOMAIN}_{mac}_zone{zone}_auto_heat_source"
        self._attr_device_info = zone_device_info(entry, mac)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state == "on":
            self.coordinator.auto_heat_enabled.setdefault(self._zone, True)

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.auto_heat_enabled.get(self._zone))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        c = self.coordinator
        return {
            "zone": self._zone + 1,
            "outdoor_temperature": c.outdoor_temp(self._zone),
            "heat_pump_cutoff": c.cutoff_for(self._zone),
            "decision": c.auto_heat_status.get(self._zone),
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_auto_heat(self._zone, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_auto_heat(self._zone, False)
