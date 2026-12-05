"""Constants for the WiiM Extras integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "wiim_extras"

# Config entry data keys.
CONF_HOST: Final = "host"  # the subwoofer's IP or hostname
CONF_MAINS: Final = "mains"  # list of candidate main speakers' hosts

# The select option shown when the sub is paired to no main.
UNPAIRED: Final = "unpaired"

# Poll cadence. Pairing rarely changes, but a short interval keeps the select
# and sensor honest when the WiiM app moves the sub out from under us.
UPDATE_INTERVAL_SECONDS: Final = 30

# Per-request ceiling for the local HTTP API, which can stall on a busy link.
REQUEST_TIMEOUT_SECONDS: Final = 10


class DspField:
    """One getSubLPF/setSubLPF DSP field exposed as a number entity.

    Ranges follow the WiiM app's own controls where known. ``phase`` and
    ``sub_delay`` are reverse-engineered, so their bounds are generous and a
    firmware that rejects a value leaves the entity unchanged.
    """

    def __init__(
        self,
        key: str,
        *,
        min_value: float,
        max_value: float,
        step: float,
        unit: str | None,
    ) -> None:
        self.key = key
        self.min_value = min_value
        self.max_value = max_value
        self.step = step
        self.unit = unit


# crossover (Hz), output level (dB), phase (degrees), delay (ms).
DSP_FIELDS: Final = (
    DspField("cross", min_value=30, max_value=250, step=1, unit="Hz"),
    DspField("level", min_value=-12, max_value=12, step=1, unit="dB"),
    DspField("phase", min_value=0, max_value=180, step=180, unit="°"),
    DspField("sub_delay", min_value=0, max_value=30, step=1, unit="ms"),
)
