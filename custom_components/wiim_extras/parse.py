"""Interpreters for the decoded LinkPlay responses the subwoofer logic reads.

The ``wiim`` library's ``WiimApiEndpoint`` performs the HTTP request and JSON
decode; these functions take the dict it returns and pull out the subwoofer
domain values. They hold no Home Assistant, network or library types, so they
unit-test in isolation.

``getStatusEx`` is standard LinkPlay JSON. ``getSubLPF`` carries the DSP
fields ``setSubLPF`` writes. ``subwooferGetPairInfo`` has no documented
schema, so ownership is found by scanning the decoded body for the
subwoofer's UUID rather than reading a fixed key path.
"""

from __future__ import annotations

import json
from typing import Any

# DSP fields setSubLPF writes, so getSubLPF reads back through the same set.
LPF_FIELDS = (
    "status",
    "cross",
    "phase",
    "level",
    "main_filter",
    "sub_filter",
    "sub_delay",
)


def parse_status_ex(data: dict[str, Any]) -> dict[str, str | None]:
    """Returns the device UUID and name from a decoded ``getStatusEx``.

    A missing field yields ``None`` so a caller can tell absent from a real
    value.
    """
    uuid = data.get("uuid")
    name = data.get("DeviceName")
    return {
        "uuid": str(uuid) if uuid else None,
        "name": str(name) if name else None,
    }


def is_paired_to(pair_info: dict[str, Any], sub_uuid: str) -> bool:
    """Returns whether a decoded ``subwooferGetPairInfo`` names this subwoofer.

    The main that owns the sub carries the sub's UUID somewhere in its pair
    info. Matching serializes the body and tests for the UUID
    case-insensitively, which survives a schema change a fixed key path would
    not. A blank ``sub_uuid`` never matches.
    """
    if not sub_uuid:
        return False
    return sub_uuid.lower() in json.dumps(pair_info).lower()


def parse_lpf(data: dict[str, Any]) -> dict[str, int]:
    """Returns the integer DSP fields present in a decoded ``getSubLPF``.

    The firmware sends each value as an int, a float or a string; a known
    field coerces to int and a value that will not coerce is dropped, so the
    result holds only values a number entity can display and write back.
    """
    out: dict[str, int] = {}
    for field in LPF_FIELDS:
        if field not in data:
            continue
        try:
            out[field] = int(float(data[field]))
        except TypeError, ValueError:
            continue
    return out
