"""gateway_id: the gateway's physical address from nodeinfo.json, 6 hex digits."""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from duotecno.controller import PyDuotecno  # noqa: E402

CASES = [
    (None, None),
    ({}, None),
    ({"physicalAddress": "0x1b1021"}, "1b1021"),
    ({"physicalAddress": "0x185649"}, "185649"),
    ({"physicalAddress": "0x00ab"}, "0000ab"),
    ({"physicalAddress": "garbage"}, None),
    ({"physicalAddress": "0x0"}, None),
    ({"physicalAddress": "0x1000000"}, None),
]

for info, expected in CASES:
    c = PyDuotecno()
    c.gateway_info = info
    got = c.gateway_id
    print("PASS" if got == expected else "FAIL", info, "->", got)
    assert got == expected
