"""Keep BLE Logbook entries readable without losing received data."""

import importlib.util
import pathlib
import unittest
from dataclasses import dataclass


ROOT = pathlib.Path(__file__).parents[1]
MODULE_PATH = ROOT / "custom_components/microair_easytouch/ble_logbook.py"
spec = importlib.util.spec_from_file_location("easytouch_ble_logbook", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(module)


@dataclass
class Zone:
    hvac_mode: str
    fan_state: str


class BLELogbookTests(unittest.TestCase):
    def test_nested_raw_fields_and_all_zones_are_readable(self):
        message = module.format_ble_poll(
            "ok", "AA:BB", {
                "bb01_raw": '{"PWR":"On","zone1":{"state":"Standby"}}',
                "bb01_hex": "7b2261223a317d",
                "ff01_raw": '{"Z_sts":{"0":[1,2],"2":[3,4]},"PRM":[5]}',
                "ff01_hex": "abcd",
                "config_responses": [
                    {"raw": '{"CFG":{"MA":[2,4]}}', "hex": "aabb"},
                    {"raw": '{"CFG":{"MA":[2,4,7]}}', "hex": "ccdd"},
                ],
            },
            {0: Zone("heat_cool", "unknown"), 2: Zone("cool", "on")},
        )
        for expected in (
            "Outcome: ok", "Zone 1 parsed:", "hvac mode=heat_cool",
            "Zone 3 parsed:", "fan state=on", "BB01 received: PWR=On",
            "zone1.state=Standby", "FF01 received: Z_sts.0=[1,2]",
            "Z_sts.2=[3,4]", "PRM=[5]", "BB01 exact bytes (hex): 7b2261223a317d",
            "FF01 exact bytes (hex): abcd",
            "Config response 1: CFG.MA=[2,4]",
            "Config response 2: CFG.MA=[2,4,7]",
        ):
            self.assertIn(expected, message)

    def test_unparseable_response_is_preserved(self):
        message = module.format_ble_poll(
            "error: timeout", "AA:BB",
            {"bb01_raw": "{broken", "bb01_hex": "7b62726f6b656e",
             "ff01_raw": None, "ff01_hex": None},
            {},
        )
        self.assertIn("BB01 undecoded text: {broken", message)
        self.assertIn("BB01 exact bytes (hex): 7b62726f6b656e", message)
        self.assertIn("FF01 response: none", message)


if __name__ == "__main__":
    unittest.main()
