"""LinkPlay HTTP API command builders for the WiiM wireless subwoofer.

Pure string logic, free of Home Assistant and network dependencies so it can be
unit-tested in isolation. The first-party `wiim` integration does not expose
subwoofer topology, so these commands drive it over the local HTTP API at
``https://<host>/httpapi.asp?command=<command>``.

Verified against WiiM firmware Linkplay.5.2.x. Direction matters:

- ``subwooferPair`` is sent to the **subwoofer**; its JSON describes the **main**
  speaker to pair to.
- ``subwooferForget`` and ``subwooferGetPairInfo`` are sent to the **main**
  speaker.

Some of these endpoints are undocumented; a firmware change can alter them.
"""

from __future__ import annotations

import json

PAIR = "multiroom:subwooferPair:"
FORGET = "multiroom:subwooferForget:"
GET_PAIR_INFO = "multiroom:subwooferGetPairInfo"
GET_LPF = "getSubLPF"
SET_LPF = "setSubLPF:"

# Java URLEncoder.encode(s, "UTF-8") leaves these literal; space becomes '+';
# every other byte becomes %XX over its UTF-8 encoding.
_SAFE = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789*-._"
)


def encode_param(value: str) -> str:
    """Returns ``value`` encoded as ``java.net.URLEncoder.encode(value, "UTF-8")``.

    The app encodes the JSON argument this way before appending it to the
    command, so a byte-faithful match is required for the device to parse it.
    """
    out: list[str] = []
    for byte in value.encode("utf-8"):
        char = chr(byte)
        if char in _SAFE:
            out.append(char)
        elif char == " ":
            out.append("+")
        else:
            out.append(f"%{byte:02X}")
    return "".join(out)


def normalize_uuid(value: str) -> str:
    """Returns the device UUID normalized the way the app normalizes it.

    Empty input returns empty. A ``UUID:``-prefixed, hyphenated form is stripped
    to its bare hex. Any value longer than 24 characters is truncated to 24.
    """
    if not value:
        return ""
    if len(value) <= 24:
        return value
    if value.upper().startswith("UUID:"):
        stripped = value.upper().replace("UUID:", "").replace("-", "")
        return stripped[:24]
    return value[:24]


def pair_command(main_ip: str, main_name: str, main_uuid: str, kind: str = "wireless") -> str:
    """Returns the ``subwooferPair`` command to send to the subwoofer.

    The JSON describes the main speaker the sub pairs to. Field order matches
    the app's Gson serialization (ip, name, type, uuid), compact without spaces.
    """
    payload = json.dumps(
        {
            "ip": main_ip,
            "name": main_name,
            "type": kind,
            "uuid": normalize_uuid(main_uuid),
        },
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return f"{PAIR}{encode_param(payload)}"


def forget_command(sub_uuid: str) -> str:
    """Returns the ``subwooferForget`` command to send to the main speaker.

    The argument is ``{"uuid": "<sub uuid>"}`` with a space after the colon,
    matching the app's hand-built string rather than Gson output.
    """
    payload = f'{{"uuid": "{normalize_uuid(sub_uuid)}"}}'
    return f"{FORGET}{encode_param(payload)}"


def get_pair_info_command() -> str:
    """Returns the ``subwooferGetPairInfo`` query, sent to the main speaker."""
    return GET_PAIR_INFO


def get_lpf_command() -> str:
    """Returns the ``getSubLPF`` query for the sub's crossover and output DSP."""
    return GET_LPF


def set_lpf_command(field: str, value: object) -> str:
    """Returns a ``setSubLPF`` command for one DSP field.

    ``field`` is one of status, cross, phase, level, main_filter, sub_filter,
    sub_delay.
    """
    return f"{SET_LPF}{field}:{value}"


def command_url(host: str, command: str) -> str:
    """Returns the full HTTPS httpapi URL carrying ``command`` for ``host``."""
    return f"https://{host}/httpapi.asp?command={command}"
