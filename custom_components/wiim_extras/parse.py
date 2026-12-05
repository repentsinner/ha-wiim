"""Parsers for the LinkPlay HTTP API responses the subwoofer logic reads.

Pure functions, free of Home Assistant and network dependencies so they can
be unit-tested in isolation. Each one tolerates a malformed or empty body by
returning a neutral value, because the device answers over a flaky local
link and an undocumented endpoint can change shape between firmware builds.

``getStatusEx`` is standard LinkPlay JSON. ``getSubLPF`` carries the DSP
fields that ``setSubLPF`` writes. ``subwooferGetPairInfo`` has no documented
schema, so pairing is found by scanning the body for the subwoofer's UUID.
"""

from __future__ import annotations

import json
from typing import Any

# DSP fields setSubLPF writes, so getSubLPF is read back through the same set.
LPF_FIELDS = ("status", "cross", "phase", "level", "main_filter", "sub_filter", "sub_delay")


def _loads(text: str) -> dict[str, Any]:
    """Returns the body parsed as a JSON object, or an empty dict."""
    try:
        value = json.loads(text)
    except (ValueError, TypeError):
        return {}
    return value if isinstance(value, dict) else {}


def parse_status_ex(text: str) -> dict[str, str | None]:
    """Returns the device UUID and name from a ``getStatusEx`` body.

    A missing field, or a body that is not JSON, yields ``None`` for that
    field so a caller can tell "absent" from a real value.
    """
    data = _loads(text)
    return {"uuid": data.get("uuid"), "name": data.get("DeviceName")}


def is_paired_to(pair_info: str, sub_uuid: str) -> bool:
    """Returns whether a ``subwooferGetPairInfo`` body names this subwoofer.

    The main speaker that owns the sub lists the sub's UUID in its pair
    info. Matching is a case-insensitive substring test over the raw body,
    which survives a schema change the way a field lookup would not. A blank
    ``sub_uuid`` never matches.
    """
    if not sub_uuid or not pair_info:
        return False
    return sub_uuid.lower() in pair_info.lower()


def parse_lpf(text: str) -> dict[str, int]:
    """Returns the integer DSP fields present in a ``getSubLPF`` body.

    A field whose value is absent or non-integer is dropped, so the result
    holds only values a number entity can display and write back.
    """
    data = _loads(text)
    out: dict[str, int] = {}
    for field in LPF_FIELDS:
        if field not in data:
            continue
        try:
            out[field] = int(data[field])
        except (ValueError, TypeError):
            continue
    return out


def command_succeeded(text: str) -> bool:
    """Returns whether a write command's response reports success.

    WiiM answers a bare ``OK`` to many commands and a JSON ``status`` to
    others; a pairing failure comes back as ``{"status":"Failed"}``.
    """
    if not text:
        return False
    stripped = text.strip()
    if stripped.upper() == "OK":
        return True
    data = _loads(stripped)
    return str(data.get("status", "")).upper() == "OK"
