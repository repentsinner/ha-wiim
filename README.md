# WiiM Extras

A Home Assistant companion integration for WiiM / LinkPlay speakers. It adds
the device-topology controls the first-party [`wiim`](https://www.home-assistant.io/integrations/wiim/)
integration does not expose, and leaves playback, grouping, and audio-output
selection to that integration.

Scope:

- **Wireless subwoofer** — which main speaker a sub is paired to (move it
  between mains), pair state, and DSP (crossover, level, phase, delay).
- **Stereo pairs** — per-speaker left / right / stereo channel assignment.
  *(planned)*
- **Named groups** — create and activate persistent multi-room groups.
  *(planned)*
- **Leadtime** — per-speaker multi-room sync offset. *(planned)*

These ride on the local LinkPlay HTTP API. Some endpoints are undocumented and
were confirmed by inspection against current firmware; a firmware change can
alter them.

## Installation

This integration installs through [HACS](https://hacs.xyz/) as a custom
repository:

1. In HACS, add this repository as a custom repository of type *Integration*.
2. Install **WiiM Extras**, then restart Home Assistant.
3. Add the integration from **Settings → Devices & services → Add integration**
   and enter the subwoofer's host, plus the candidate main speakers.

The first-party `wiim` integration should be installed alongside it; WiiM
Extras supplements that integration rather than replacing it.

## Usage

Each configured subwoofer gets:

- a **select** for the paired main speaker (changing it moves the sub),
- a **sensor** reporting the current paired main,
- a **button** to unpair, and
- **number** entities for crossover, level, phase, and delay.

These work in automations and scripts like any other entity.

## License

A license has not been selected for this repository yet.
