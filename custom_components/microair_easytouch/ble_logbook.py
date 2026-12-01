"""Readable, complete Logbook messages for EasyTouch BLE status polls."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any


def _value(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def _fields(value: dict[str, Any], prefix: str = "") -> list[str]:
    """Flatten nested JSON objects while retaining every key and array."""
    fields = []
    for key, item in value.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(item, dict):
            fields.extend(_fields(item, path))
        else:
            fields.append(f"{path}={_value(item)}")
    return fields


def format_ble_poll(
    outcome: str,
    mac_address: str,
    trace: dict[str, Any],
    zones: dict[int, Any],
) -> str:
    """Show decoded key/value pairs first and retain exact bytes for review."""
    sections = [f"Outcome: {outcome}", f"Device: {mac_address}"]

    for zone, data in sorted(zones.items()):
        values = asdict(data)
        sections.append(
            f"Zone {zone + 1} parsed: "
            + "; ".join(f"{key.replace('_', ' ')}={_value(value)}" for key, value in values.items())
        )

    for channel in ("bb01", "ff01"):
        label = channel.upper()
        raw = trace.get(f"{channel}_raw")
        raw_hex = trace.get(f"{channel}_hex")
        if raw is None:
            sections.append(f"{label} response: none")
        else:
            try:
                decoded = json.loads(raw)
            except (ValueError, TypeError):
                sections.append(f"{label} undecoded text: {raw}")
            else:
                if isinstance(decoded, dict):
                    sections.append(f"{label} received: " + "; ".join(_fields(decoded)))
                else:
                    sections.append(f"{label} received: {_value(decoded)}")
        if raw_hex is not None:
            sections.append(f"{label} exact bytes (hex): {raw_hex}")

    for index, response in enumerate(trace.get("config_responses", []), start=1):
        raw = response["raw"]
        try:
            decoded = json.loads(raw)
        except (ValueError, TypeError):
            sections.append(f"Config response {index} undecoded text: {raw}")
        else:
            fields = "; ".join(_fields(decoded)) if isinstance(decoded, dict) else _value(decoded)
            sections.append(f"Config response {index}: {fields}")
        sections.append(f"Config response {index} exact bytes (hex): {response['hex']}")

    return " | ".join(sections)
