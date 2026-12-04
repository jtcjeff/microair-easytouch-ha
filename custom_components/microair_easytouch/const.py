"""Constants for the Micro-Air EasyTouch integration."""
from __future__ import annotations

from datetime import timedelta

DOMAIN = "microair_easytouch"

# Platforms
PLATFORMS_WIFI = ["climate", "sensor"]
PLATFORMS_BLE = ["climate", "sensor", "button", "select", "switch", "number"]

# Config entry keys
CONF_CONNECTION_TYPE = "connection_type"
CONF_IP_ADDRESS = "ip_address"
CONF_DEVICE_NAME = "device_name"
CONF_MAC_ADDRESS = "mac_address"
CONF_EMAIL = "email"
CONF_PASSWORD = "password"
CONF_ZONE_COUNT = "zone_count"

DEFAULT_ZONE_COUNT = 1
MAX_ZONE_COUNT = 3

# Connection types
CONN_TYPE_WIFI = "wifi"
CONN_TYPE_BLE = "bluetooth"

# Update intervals
WIFI_UPDATE_INTERVAL = timedelta(seconds=30)
BLE_UPDATE_INTERVAL = timedelta(seconds=30)

# Setpoint debounce delay (seconds) — wait before pushing to device
SETPOINT_DEBOUNCE_SECONDS = 2.0

# ── BLE GATT UUIDs ──────────────────────────────────────────────────────────
BLE_SERVICE_UUID       = "000000FF-0000-1000-8000-00805F9B34FB"
BLE_STATUS_ONLY_UUID   = "0000BB01-0000-1000-8000-00805F9B34FB"  # fast status notify/read
BLE_PASSWORD_CMD_UUID  = "0000DD01-0000-1000-8000-00805F9B34FB"
BLE_JSON_CMD_UUID      = "0000EE01-0000-1000-8000-00805F9B34FB"
BLE_JSON_RETURN_UUID   = "0000FF01-0000-1000-8000-00805F9B34FB"

# BLE retry settings
BLE_MAX_AUTH_ATTEMPTS = 3
BLE_CONNECT_TIMEOUT = 20  # seconds
BLE_READ_TIMEOUT = 10  # seconds

# ── BLE HVAC Mode mappings ───────────────────────────────────────────────────
# mode_num (info[10]) → HA HVACMode
BLE_HVAC_HA_TO_DEVICE = {
    "off":       0,
    "fan_only":  1,
    "cool":      2,
    "heat":      4,
    "dry":       6,
    "auto":      11,
    "heat_cool": 11,
}

# current_mode_num (info[15]) — includes transitional states
BLE_CURRENT_MODE_MAP = {
    0:  "off",
    1:  "fan",
    2:  "cool",
    3:  "cool_on",   # compressor starting
    4:  "heat",
    5:  "heat_on",   # heat starting
    7:  "heat",      # electric heat (seen in some firmware)
    # EasyTouch 350-series firmware 1.0.7.0 current-mode values, confirmed
    # against the simultaneous BB01 zone state on device 350006233.
    32: "off",          # BB01: Standby
    33: "operating",    # BB01: Operating (equipment action unspecified)
    35: "cool",
    36: "heat",
    37: "heat",
    # Device 350006233, firmware 1.0.7.0: BB01 reports Standby for 48
    # and Heating for 60.  The active heat source is not encoded here.
    48: "off",
    60: "heat",
    64: "cycle_delay",
    65: "cycle_delay",
    96: "cycle_delay",
    97: "cycle_delay",
    11: "auto",
}

# mode_num → HA HVACMode (set mode, not current action)
# Mode 0 is "Zone Off" — it turns off just this zone. The separate `power`
# key in a Change command is SYSTEM-WIDE and turns off every zone.
# Heat modes (from the EasyTouch app's mode table + live bench captures):
#   3 = both heat sources, 4 = furnace / gas / Aqua-Hot,
#   5 = heat pump, 7 = electric heat (heat pump OR heat strip, per zone board)
# Auto variants: 8 = auto, 9 = auto + heat strip, 10 = auto + heat pump,
#   11 = auto + furnace
BLE_MODE_NUM_TO_HA = {
    0:  "off",
    1:  "fan_only",
    2:  "cool",
    3:  "heat",
    4:  "heat",
    5:  "heat",
    6:  "dry",
    7:  "heat",
    8:  "auto",
    9:  "auto",
    10: "auto",
    11: "auto",
}

BLE_MODE_ZONE_OFF = 0
BLE_HEAT_MODE_NUMS = (3, 4, 5, 7)
BLE_AUTO_MODE_NUMS = (8, 9, 10, 11)


def ble_model_from_serial(serial: object) -> str | None:
    """Recognize model prefixes confirmed by the thermostat's serial number."""
    value = str(serial or "")
    return "350" if value.startswith("350") else None


def ble_mode_to_ha(mode_num: int, model: str | None) -> str:
    """Mode 10 is Heat/Cool on a 350, and Auto on other model families."""
    if model == "350" and mode_num == 10:
        return "heat_cool"
    return BLE_MODE_NUM_TO_HA.get(mode_num, "off")


def ble_supported_hvac_modes(model: str | None) -> list[str]:
    """Return model-specific fallback modes when zone config is unavailable."""
    modes = ["off", "fan_only", "cool", "heat", "auto", "dry"]
    if model == "350":
        modes.remove("dry")
        modes.insert(4, "heat_cool")
    return modes


# Direct equipment selection; separate from the per-zone Heat source choice.
BLE_EQUIPMENT_MODE_NUM_TO_NAME = {
    0: "off", 1: "fan_only", 2: "cool", 4: "gas", 5: "heat_pump",
    10: "auto_heat_pump", 11: "auto_gas",
}
BLE_EQUIPMENT_MODE_NAME_TO_DEVICE = {
    name: number for number, name in BLE_EQUIPMENT_MODE_NUM_TO_NAME.items()
}
BLE_EQUIPMENT_MODE_LABELS = {
    "off": "Off", "fan_only": "Fan Only", "cool": "Cool", "gas": "Gas",
    "heat_pump": "Heat Pump", "auto_gas": "Auto Gas",
    "auto_heat_pump": "Auto Heat Pump",
}

# Heat source option keys (used by the per-zone "Heat source" select)
HEAT_SOURCE_BY_MODE = {
    4: "furnace",
    5: "heat_pump",
    7: "electric_heat",
    3: "both",
}
MODE_BY_HEAT_SOURCE = {v: k for k, v in HEAT_SOURCE_BY_MODE.items()}
HEAT_SOURCE_LABELS = {
    "furnace":       "Furnace",
    "heat_pump":     "Heat pump",
    "electric_heat": "Heat pump / heat strip",
    "both":          "Both heat sources",
}
# Used when the thermostat doesn't report its configuration: offer furnace
# first (the default), then heat pump (mode 5) and electric heat (mode 7) —
# boards differ in which number drives the heat pump.
DEFAULT_HEAT_MODE = 4
FALLBACK_HEAT_MODES = (4, 5, 7)
# The 350 series is confirmed to use 5 for its heat pump (PR #5 captures)
FALLBACK_HEAT_MODES_350 = (4, 5)
# Heat source option that turns on automatic switching by outdoor temperature
HEAT_SOURCE_AUTO_LABEL = "Auto (outdoor temp)"

# ── Automatic heat source (heat pump above an outdoor cutoff, furnace below) ─
BLE_MODE_FURNACE = 4
BLE_HEAT_PUMP_MODE_NUMS = (5, 7)
BLE_MODE_AUTO_HEAT_PUMP = 10
BLE_MODE_AUTO_FURNACE = 11
AUTO_HEAT_DEFAULT_CUTOFF = 40.0      # °F — heat pump above, furnace at/below
AUTO_HEAT_MIN_CUTOFF = 20.0
AUTO_HEAT_MAX_CUTOFF = 60.0
AUTO_HEAT_HYSTERESIS = 3.0           # °F above the cutoff before going back to the heat pump
AUTO_HEAT_MIN_DWELL = 15 * 60        # seconds between automatic switches
AUTO_HEAT_STALE_AFTER = 10 * 60      # seconds an outdoor reading stays usable
OUTDOOR_TEMP_VALID_RANGE = (-40.0, 130.0)

# ── BLE response array indices (info = Z_sts["zone_key"]) ──────────────────
BLE_IDX_AUTO_HEAT_SP   = 0
BLE_IDX_AUTO_COOL_SP   = 1
BLE_IDX_COOL_SP        = 2
BLE_IDX_HEAT_SP        = 3
BLE_IDX_DRY_SP         = 4
BLE_IDX_FAN_ONLY_MODE  = 6
BLE_IDX_COOL_FAN_MODE  = 7
BLE_IDX_AUTO_FAN_MODE  = 9
BLE_IDX_MODE_NUM       = 10
BLE_IDX_HEAT_FAN_MODE  = 11
BLE_IDX_TEMPERATURE    = 12
BLE_IDX_OUTSIDE_TEMP   = 13  # Per-zone outdoor sensor on EasyTouch 350
BLE_IDX_CURRENT_MODE   = 15
BLE_IDX_PRM_WEATHER_TEMP = 2  # Shared cloud weather temperature

# BLE Fan mode mappings
BLE_FAN_MODES_FULL = {
    "off":       0,
    "low":       1,    # manualL
    "medium":    2,    # manualM
    "high":      3,    # manualH
    # Confirmed from the user's Auto HP and Auto Gas fan matrix.
    "cycled_low":  65,
    # Confirmed from the user's Cool + Cycled Medium capture.
    "cycled_medium": 66,
    # Confirmed from the user's Cool + Cycled High capture.
    "cycled_high": 67,
    "auto":      128,
}
BLE_FAN_MODES_FAN_ONLY = {
    "off":    0,
    "low":    1,
    "medium": 2,
    "high":   3,
}
BLE_FAN_MODE_FAN_ONLY_DEVICE_TO_HA = {
    0: "off",
    1: "low",
    2: "medium",
    3: "high",
}
BLE_FAN_MODE_DEVICE_TO_HA = {
    0:   "off",
    1:   "low",
    2:   "medium",
    3:   "high",
    65:  "cycled_low",
    66:  "cycled_medium",
    67:  "cycled_high",
    128: "auto",
}

# Earlier EasyTouch families use 2 for High and 66 for Cycled High;
# the captured 350 firmware uses those values for Medium instead.
BLE_FAN_MODE_STANDARD_DEVICE_TO_HA = {
    0: "off", 1: "low", 2: "high", 65: "low", 66: "high", 128: "auto",
}
BLE_FAN_MODES_STANDARD_DEVICE = {
    "off": 0, "low": 1, "high": 2,
    "cycled_low": 65, "cycled_high": 66, "auto": 128,
}
BLE_FAN_MODES_STANDARD_FAN_ONLY = {"off": 0, "low": 1, "high": 2}

# ── WiFi HVAC Mode mappings ──────────────────────────────────────────────────
# Status byte values at data0[11:13] (hex → HA mode)
WIFI_CONTROL_MODE_MAP = {
    0x00: "off",
    0x20: "dry",   # 32
    0x30: "auto",  # 48
    0x40: "heat",  # 64
    0x50: "cool",  # 80
}

# WiFi Fan mode nibble at data0[15:16]
# 0-3 are manual speeds (the same values sent by the set-fan command below);
# 8-10 are auto with the speed it is currently running at.
WIFI_FAN_STATE_MAP = {
    0:  ("off",    "off"),    # (fan_mode, fan_state)
    1:  ("low",    "low"),
    2:  ("medium", "medium"),
    3:  ("high",   "high"),
    8:  ("auto",   "low"),
    9:  ("auto",   "medium"),
    10: ("auto",   "high"),
}

# WiFi command hex strings — 'xx' is replaced with the device's 2-char network ID
WIFI_CMD_HVAC_OFF   = "17F0xx000401000000"
WIFI_CMD_HVAC_DRY   = "17F0xx000402000000"
WIFI_CMD_HVAC_AUTO  = "17F0xx000403000000"
WIFI_CMD_HVAC_HEAT  = "17F0xx000404000000"
WIFI_CMD_HVAC_COOL  = "17F0xx000405000000"

# Fan mode commands: append fan value nibble (0-3) as single hex char
WIFI_CMD_FAN_PREFIX  = "17F0xx00040{fan}0000"

# Setpoint command: append setpoint as 2-char hex at end
WIFI_CMD_SETPOINT_PREFIX = "17F0xx0004000000"

WIFI_HVAC_HA_TO_CMD = {
    "off":  WIFI_CMD_HVAC_OFF,
    "dry":  WIFI_CMD_HVAC_DRY,
    "auto": WIFI_CMD_HVAC_AUTO,
    "heat_cool": WIFI_CMD_HVAC_AUTO,
    "heat": WIFI_CMD_HVAC_HEAT,
    "cool": WIFI_CMD_HVAC_COOL,
}

# WiFi fan nibble values for set-fan commands
WIFI_FAN_MODE_TO_NIBBLE = {
    "off":    0,
    "low":    1,
    "medium": 2,
    "high":   3,
    "auto":   8,
}

# ── Shared HA mode string constants ─────────────────────────────────────────
# These mirror homeassistant.components.climate.HVACMode string values
# so we can use them in mappings before importing HA constants.
HA_OFF       = "off"
HA_HEAT      = "heat"
HA_COOL      = "cool"
HA_AUTO      = "auto"
HA_DRY       = "dry"
HA_FAN_ONLY  = "fan_only"
HA_HEAT_COOL = "heat_cool"
