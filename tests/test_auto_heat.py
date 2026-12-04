"""Automatic heat source: heat pump above the outdoor cutoff, furnace below."""
import sys
from unittest.mock import AsyncMock, MagicMock

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))

from custom_components.microair_easytouch.const import AUTO_HEAT_MIN_DWELL
from custom_components.microair_easytouch.coordinator import (
    MicroAirBLECoordinator, parse_zone_config,
)
from custom_components.microair_easytouch.number import MicroAirHeatPumpCutoff
from custom_components.microair_easytouch.select import MicroAirHeatSourceSelect
from custom_components.microair_easytouch.switch import (
    MicroAirAutoHeatSwitch, auto_heat_zones,
)


def info(mode):
    return [68, 76, 74, 70, 72, 45, 0, 128, 128, 128, mode, 128, 75, 255, 0, 4]


def ble(hass):
    c = MicroAirBLECoordinator(hass, "AA:BB", "", "", "t", zone_count=2)
    c._send_command = AsyncMock(return_value=True)
    c.async_request_refresh = AsyncMock()
    # zone 0: furnace + heat pump; zone 1: cool only
    c.zone_configs[0] = parse_zone_config(0, {"CFG": {"MA": [2, 4, 5, 10, 11]}})
    c.zone_configs[1] = parse_zone_config(1, {"CFG": {"MA": [1, 2]}})
    return c


def status(c, mode, outdoor, mode1=2):
    c.data = c._parse_all_zones({
        "Z_sts": {"0": info(mode), "1": info(mode1)}, "PRM": [0, 15, outdoor, 80],
    })
    return c.data


def sent_modes(c):
    return [call.args[0]["Changes"]["mode"] for call in c._send_command.await_args_list]


async def test_off_by_default_does_nothing(hass):
    c = ble(hass)
    await c.async_apply_auto_heat(status(c, 4, 60), now=0)
    assert c._send_command.await_count == 0


async def test_switches_to_heat_pump_when_warm_and_furnace_when_cold(hass):
    c = ble(hass)
    c.auto_heat_enabled[0] = True
    await c.async_apply_auto_heat(status(c, 4, 50), now=0)       # furnace, 50°F
    assert sent_modes(c) == [5]
    await c.async_apply_auto_heat(status(c, 5, 39), now=AUTO_HEAT_MIN_DWELL + 1)
    assert sent_modes(c) == [5, 4]                                # heat pump, 39°F
    assert "39°F" in c.auto_heat_status[0]


async def test_hysteresis_keeps_furnace_until_cutoff_plus_3(hass):
    c = ble(hass)
    c.auto_heat_enabled[0] = True
    await c.async_apply_auto_heat(status(c, 4, 42), now=0)
    assert c._send_command.await_count == 0                       # 42 < 43
    await c.async_apply_auto_heat(status(c, 4, 43), now=1)
    assert sent_modes(c) == [5]
    # on the heat pump, exactly at the cutoff → furnace
    c2 = ble(hass); c2.auto_heat_enabled[0] = True
    await c2.async_apply_auto_heat(status(c2, 5, 40), now=0)
    assert sent_modes(c2) == [4]


async def test_minimum_time_between_switches(hass):
    c = ble(hass)
    c.auto_heat_enabled[0] = True
    await c.async_apply_auto_heat(status(c, 4, 60), now=0)
    await c.async_apply_auto_heat(status(c, 5, 20), now=60)       # too soon
    assert sent_modes(c) == [5]
    await c.async_apply_auto_heat(status(c, 5, 20), now=AUTO_HEAT_MIN_DWELL)
    assert sent_modes(c) == [5, 4]


async def test_no_outdoor_reading_falls_back_to_furnace_after_stale(hass):
    from custom_components.microair_easytouch.const import AUTO_HEAT_STALE_AFTER
    c = ble(hass)
    c.auto_heat_enabled[0] = True
    await c.async_apply_auto_heat(status(c, 5, 50), now=0)        # fine on heat pump
    assert c._send_command.await_count == 0
    data = c._parse_all_zones({"Z_sts": {"0": info(5), "1": info(2)}, "PRM": []})
    c.data = data
    await c.async_apply_auto_heat(data, now=60)                   # brief gap → keep
    assert c._send_command.await_count == 0
    await c.async_apply_auto_heat(data, now=AUTO_HEAT_STALE_AFTER + 1)
    assert sent_modes(c) == [4]
    assert "no outdoor temperature" in c.auto_heat_status[0]


async def test_auto_mode_picks_auto_heat_pump_or_auto_furnace(hass):
    c = ble(hass)
    c.auto_heat_enabled[0] = True
    await c.async_apply_auto_heat(status(c, 10, 30), now=0)
    assert sent_modes(c) == [11]


async def test_leaves_cooling_and_cool_only_zones_alone(hass):
    c = ble(hass)
    c.auto_heat_enabled[0] = c.auto_heat_enabled[1] = True
    await c.async_apply_auto_heat(status(c, 2, 20, mode1=2), now=0)
    assert c._send_command.await_count == 0


async def test_heat_command_uses_auto_choice(hass):
    from homeassistant.components.climate import HVACMode
    c = ble(hass)
    c.auto_heat_enabled[0] = True
    status(c, 0, 25)
    await c.async_set_hvac_mode(HVACMode.HEAT, zone=0)
    assert sent_modes(c) == [4]
    status(c, 0, 55)
    await c.async_set_hvac_mode(HVACMode.HEAT, zone=0)
    assert sent_modes(c) == [4, 5]


async def test_manual_pick_turns_auto_off(hass):
    c = ble(hass)
    c.auto_heat_enabled[0] = True
    status(c, 4, 55)
    sel = MicroAirHeatSourceSelect(c, MagicMock(title="t"), "AA:BB", 0)
    await sel.async_select_option("Furnace")
    assert c.auto_heat_enabled[0] is False


async def test_entities_only_for_zones_with_both_sources(hass):
    c = ble(hass)
    status(c, 4, 50)
    assert auto_heat_zones(c, 2) == [0]
    sw = MicroAirAutoHeatSwitch(c, MagicMock(title="t"), "AA:BB", 0)
    num = MicroAirHeatPumpCutoff(c, MagicMock(title="t"), "AA:BB", 0)
    assert sw.is_on is False and num.native_value == 40
    c.async_update_listeners = MagicMock()
    await num.async_set_native_value(35)
    await sw.async_turn_on()
    assert c.cutoff_for(0) == 35 and sw.is_on
    assert sent_modes(c) == [5]                                   # 50 > 35 → heat pump
    assert sw.extra_state_attributes["outdoor_temperature"] == 50


async def test_auto_on_card_preset_but_not_in_select(hass):
    from custom_components.microair_easytouch.climate import MicroAirClimate
    from custom_components.microair_easytouch.const import CONN_TYPE_BLE
    c = ble(hass)
    status(c, 4, 55)
    card = MicroAirClimate(c, MagicMock(title="t"), "id", CONN_TYPE_BLE, 0)
    sel = MicroAirHeatSourceSelect(c, MagicMock(title="t"), "AA:BB", 0)
    assert card.preset_modes == ["Furnace", "Heat pump", "Auto (outdoor temp)"]
    assert "Auto (outdoor temp)" not in sel.options
    # Picking Auto on the card turns automatic switching on and applies it
    await card.async_set_preset_mode("Auto (outdoor temp)")
    assert c.auto_heat_enabled[0] is True
    assert card.preset_mode == "Auto (outdoor temp)"
    assert sel.current_option == "Furnace"       # the select shows what's running
    assert sent_modes(c) == [5]                  # 55°F → heat pump
    # Picking a source on the card turns it back off
    await card.async_set_preset_mode("Furnace")
    assert c.auto_heat_enabled[0] is False
    # Cool-only zone: no Auto preset
    cool = MicroAirClimate(c, MagicMock(title="t"), "id", CONN_TYPE_BLE, 1)
    assert cool.preset_modes is None


async def test_350_without_config_offers_furnace_and_heat_pump_only(hass):
    c = MicroAirBLECoordinator(hass, "AA:BB", "", "", "t", zone_count=1)
    c.model_number = "350"
    assert c.available_heat_modes(0) == [4, 5]
    assert c.heat_source_options(0) == ["Furnace", "Heat pump", "Auto (outdoor temp)"]
