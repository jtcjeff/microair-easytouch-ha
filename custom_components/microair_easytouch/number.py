"""Per-zone "Heat pump cutoff" for the automatic heat source (BLE only).

Above this outdoor temperature the zone heats with the heat pump; at or
below it, with the furnace. Only used while "Auto heat source" is on.
"""
from __future__ import annotations

from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    AUTO_HEAT_MAX_CUTOFF,
    AUTO_HEAT_MIN_CUTOFF,
    CONF_MAC_ADDRESS,
    DOMAIN,
)
from .coordinator import MicroAirBLECoordinator
from .switch import auto_heat_zones, zone_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    entry_data = hass.data[DOMAIN][entry.entry_id]
    coordinator: MicroAirBLECoordinator = entry_data["coordinator"]
    mac = entry.data[CONF_MAC_ADDRESS]
    async_add_entities(
        MicroAirHeatPumpCutoff(coordinator, entry, mac, zone)
        for zone in auto_heat_zones(coordinator, entry_data["zone_count"])
    )


class MicroAirHeatPumpCutoff(CoordinatorEntity, RestoreNumber):
    """Outdoor temperature where the zone switches from heat pump to furnace."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:thermometer-chevron-down"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = AUTO_HEAT_MIN_CUTOFF
    _attr_native_max_value = AUTO_HEAT_MAX_CUTOFF
    _attr_native_step = 1.0
    _attr_native_unit_of_measurement = UnitOfTemperature.FAHRENHEIT

    def __init__(
        self,
        coordinator: MicroAirBLECoordinator,
        entry: ConfigEntry,
        mac: str,
        zone: int,
    ) -> None:
        super().__init__(coordinator)
        self._zone = zone
        self._attr_name = f"Zone {zone + 1} Heat pump cutoff"
        self._attr_unique_id = f"{DOMAIN}_{mac}_zone{zone}_heat_pump_cutoff"
        self._attr_device_info = zone_device_info(entry, mac)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is not None and last.native_value is not None:
            value = min(max(last.native_value, AUTO_HEAT_MIN_CUTOFF), AUTO_HEAT_MAX_CUTOFF)
            self.coordinator.heat_pump_cutoff.setdefault(self._zone, value)

    @property
    def native_value(self) -> float:
        return self.coordinator.cutoff_for(self._zone)

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_heat_pump_cutoff(self._zone, value)
