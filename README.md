# Micro-Air EasyTouch — Home Assistant Integration

A full-featured Home Assistant custom integration for **Micro-Air EasyTouch RV thermostats**, supporting both **WiFi (local HTTP)** and **Bluetooth (BLE)** connections with no cloud dependency.

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)

---

## Features

- **WiFi and Bluetooth** — choose the connection method that works best for your setup
- **Multi-zone support** — up to 3 independently controlled zones, including sparse protocol zone IDs such as physical zones 1 and 3
- **Full HVAC mode control** — Off, Cool, Heat, Auto, Heat/Cool, Dry, Fan Only
- **Equipment mode control** — Gas, Heat Pump, Auto Gas, Auto Heat Pump (Bluetooth)
- **Fan speed control** — Off, Low, Medium, High, Cycled Low/Medium/High, Full Auto
- **Auto mode setpoints** — Bluetooth uses separate heat/cool setpoints; WiFi uses a single setpoint
- **HVAC action reporting** — know when the unit is actually Heating, Cooling, or Idle
- **Temperature sensors** — per-zone current temperature
- **Reboot button** — (Bluetooth only) remotely restart the thermostat
- **Fully local** — no Micro-Air cloud account required for WiFi; no internet dependency
- **HA automations** — all entities are first-class automation targets
- **HACS compatible**

---

## Requirements

| Requirement | WiFi | Bluetooth |
|---|---|---|
| Thermostat on local network with known IP | Required | — |
| Home Assistant with Bluetooth adapter | — | Required |
| EasyTouch thermostat in Bluetooth range | — | Required |
| Micro-Air account credentials | — | Optional (some firmware versions) |

---

## Installation

### Via HACS (recommended)

1. Open HACS in Home Assistant
2. Go to **Integrations** → click the three-dot menu → **Custom repositories**
3. Add this repository URL, category **Integration**
4. Search for **Micro-Air EasyTouch** and install
5. Restart Home Assistant

### Manual

1. Copy the `custom_components/microair_easytouch/` folder into your HA `config/custom_components/` directory
2. Restart Home Assistant

---

## Setup

1. Go to **Settings → Devices & Services → Add Integration**
2. Search for **Micro-Air EasyTouch**
3. Choose your connection method:

### WiFi Setup

- Enter a name for the device
- Enter the thermostat's **local IP address** (assign a static DHCP lease in your router for best results)
- Enter the number of zones (1–3)

### Bluetooth Setup

- HA will scan for nearby EasyTouch devices and show them in a list
- Select your thermostat
- Enter your Micro-Air account email and password if prompted — **leave both blank** if your thermostat does not require credentials
- Enter the number of zones (1–3)

For a Dometic CCC2 3314082 / Micro-Air 350-series thermostat, enter the number of
configured zone slots reported by the thermostat. The integration also reads the
actual protocol zone IDs, so a system with physical zones 1 and 3 can be configured
with two zones without creating a false Zone 2.

> **Important for Bluetooth:** The EasyTouch thermostat only allows one BLE connection at a time. Close the EasyTouch mobile app completely before and during setup, and avoid using the app while HA is connected.

---

## Entities

For each zone the integration creates:

| Entity | Type | Description |
|---|---|---|
| Zone N Thermostat | `climate` | Full HVAC control — mode, fan speed, setpoint |
| Zone N Temperature | `sensor` | Current temperature reading |
| Zone N Reported Operating State | `sensor` | Reported BLE operating code as a state, recorded in History |
| Zone N Heat source | `select` | Which heat source "Heat" uses — Furnace, Heat pump / heat strip, … (only what that zone's equipment reports) *(Bluetooth only)* |
| Zone N Auto heat source | `switch` | Pick heat pump or furnace automatically from the outdoor temperature (off by default) *(Bluetooth, zones with both)* |
| Zone N Heat pump cutoff | `number` | Outdoor temperature (°F, default 40) at or below which the zone uses the furnace *(Bluetooth, zones with both)* |
| Reboot | `button` | Restart the thermostat *(Bluetooth only)* |
| System off / System on | `button` | Turn **every** zone off or on at once *(Bluetooth only)* |

### Zone off vs. system off (Bluetooth)

Setting a zone's thermostat to **Off** turns off only that zone. To shut down the whole system, press the **System off** button.

### Automatic heat source (Bluetooth)

Zones with both a furnace and a heat pump get an **Auto heat source** switch and a **Heat pump cutoff** setting. With the switch on, a zone in Heat (or Auto) uses the heat pump while it's warmer outside than the cutoff and switches to the furnace at or below it.

- It goes back to the heat pump only once it's **3°F above** the cutoff, and waits at least **15 minutes** between switches, so it doesn't flip back and forth around the cutoff.
- Outdoor temperature comes from the thermostat's outdoor sensor, or the weather temperature it reports. If there's no reading for 10 minutes, it uses the **furnace**.
- It can also be turned on from the thermostat card: pick **Auto (outdoor temp)** in the Preset list. The cutoff stays on the device page.
- Picking a heat source by hand (the Heat source select or the card's preset) turns the switch off for that zone.
- The switch's `decision` attribute shows what it chose and why.

This replaces the "Equipment Mode" select from 1.4.0: Auto Heat Pump vs Auto Gas is now chosen with the Heat source select while the zone is in Auto.

### Setpoint limits

Heat (and the low setpoint in Auto) can be set as low as **55°F**, handy for keeping the coach above freezing while you're away. Cool and Dry stop at 60°F. If the thermostat reports its own limits, those are used instead.

### Heat sources (Bluetooth)

At startup the integration asks each zone what equipment it has, and the thermostat entity only offers the modes that zone supports. The detected config is logged at INFO level (`Zone N config: ...`). If a zone reports both a furnace and a heat pump or heat strip, pick one with **Zone N Heat source**. Changing it while the zone is heating switches over right away; otherwise the choice is saved and used the next time the zone is set to Heat. If the thermostat's config can't be read, every zone offers Furnace, Heat pump and "Heat pump / heat strip" (Furnace is the default).

The same choice is a **preset** on each zone's thermostat entity, so you can put it right on the dashboard card: edit the Thermostat card → **Features** → add **Preset modes**. It can also be set from automations with `climate.set_preset_mode`.

Zones are named from their physical protocol IDs (for example, **Zone 1** and
**Zone 3**) — you can rename them in HA to match your RV layout (e.g. "Living
Area", "Bedroom").

For the tested black Micro-Air **350-series** thermostat paired with a Dometic
CCC2 **3314082**, the physical zones were Zone 1 (living room) and Zone 3
(bedroom); there was no physical Zone 2.

The BLE status serial number identifies this thermostat as a 350. Its climate
entities omit Dry mode, which is not listed in Micro-Air's 350 manual. Unknown
models retain the general mode list until their capabilities are confirmed.

---

## Connection Notes

### WiFi

- Polling interval: **30 seconds**
- Commands are sent instantly; setpoint changes are debounced by 2 seconds to handle rapid +/− presses
- The thermostat must be on the same network as your HA instance

### Bluetooth

- Polling interval: **30 seconds**
- Zone mode and setpoint changes address one zone. Global power is sent only when waking a powered-off thermostat; turning one zone off does not power down other zones.
- The operating-state sensor reports the thermostat's current operating code. A configured fan mode describes the setting, not proof that the fan is running; undocumented codes are shown as unknown with their number.
- Uses a single BLE connection per poll to query all zones at once
- If you see `BLE busy (InProgress)` in the logs, another device (e.g. the phone app) has an open connection — it will resolve automatically on the next poll cycle
- BLE range is typically 10–30 ft depending on walls and interference

---

## Troubleshooting

**Entities show "Unavailable"**
- WiFi: verify the IP address is reachable from HA (`ping <ip>` from your HA host)
- Bluetooth: ensure the thermostat is powered on and within range; check that the phone app is closed

**No temperature or mode data (Bluetooth)**
- Enable debug logging and check for JSON parse errors:
  ```yaml
  logger:
    logs:
      custom_components.microair_easytouch: debug
  ```
- Look for the raw response line starting with `← ` in the logs

**"BLE busy / InProgress" errors**
- The EasyTouch thermostat only supports one BLE connection at a time
- Force-close the MicroAir EasyTouch app on all phones/tablets
- HA will reconnect automatically on the next poll

**Auth failures (Bluetooth)**
- Try leaving the email and password fields blank during setup — many thermostat firmware versions do not enforce authentication
- If credentials are required, use the same password as your MicroAir mobile app account

---

## Protocol Details

### WiFi

- `POST http://{ip}/ShortStatus` returns XML with hex-encoded status bytes
- `POST http://{ip}/Transmission` accepts hex command strings; responds with `<X>OK</X>` on success
- Completely local — no cloud calls

### Bluetooth

- GATT service UUID: `000000FF-0000-1000-8000-00805F9B34FB`
- Auth write: `0000DD01` characteristic
- Command write: `0000EE01` characteristic (JSON)
- Response read/notify: `0000FF01` characteristic (JSON)
- Response format: `{"Z_sts": {"0": [...], "2": [...]}, "PRM": [...], "SN": "..."}` (zone keys are physical protocol IDs and may be sparse)

---

## Acknowledgements

Protocol research and BLE command structure informed by the [k3vmcd/ha-micro-air-easytouch](https://github.com/k3vmcd/ha-micro-air-easytouch) and [HRFrazier/hass_microair_climate](https://github.com/HRFrazier/hass_microair_climate) projects.

---

## License

MIT
