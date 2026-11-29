# Gadnic RIEGAUT6: firmware settings (ESPHome)

[README](README.md) · [Flashing](flashing.md) · [Firmware settings](firmware.md) · [Advanced notes](advanced.md)


Use [`example.yaml`](example.yaml): `bk72xx` / `cb3s`, the `tuya:` component on
UART1 at **9600**, logs on UART2, the [Wi-Fi fix](#wi-fi-the-network-drop-and-its-fix),
a settable time limit per zone, all zones off at boot, and the
[`resilience`](../../common/resilience/) and
[`diagnostics`](../../common/diagnostics/) packages. Build it with any recent
ESPHome; it was tested with 2026.10.2.

## Settings

| Setting | Where | Default | What it does |
|---|---|---|---|
| `name` / `friendly_name` | substitutions | `irrigation-controller` | Hostname and Home Assistant device. Pick before the first flash: entity ids derive from it. |
| **Zone max runtime** | entity (Home Assistant / web page), default from `zone_max_runtime_minutes` | 30 min (1–240) | Every zone turns itself off after this long, however it was started. Kept across reboots; a change applies to zones started after it. |
| `resilience_timezone` | substitutions | `America/Montevideo` | Timezone for the clocks. |
| `resilience_ap_password` | substitutions (`!secret ap_password`) | — | Fallback hotspot password. |
| `resilience_api_reboot_timeout` | substitutions | `2h` | Reboot after this long without Home Assistant. |
| `resilience_ntp_server_1..3` | substitutions | an IP first | NTP servers. Keep one IP first (see [Clock](#clock)). |
| `ota_password`, `wifi_ssid`, `wifi_password` | `secrets.yaml` | — | As usual. |
| Web page | `web_server: port 80` | on, **no login** | Anyone on the network can switch zones from it. Add `auth:` if that matters. |

## Safety: time limit and boot

- **Time limit.** Each zone's `on_turn_on` starts a script that turns it off
  after *Zone max runtime*. It also fires when the MCU reports a zone on (front
  buttons, its own timers), so those are covered too. A triac that fails short
  is not covered by any software.
- **All zones off at boot.** 15 s after the Wi-Fi module boots, the example
  turns every zone off. After a power cut the MCU starts with everything off
  anyway; this covers an OTA update or a module crash, where the MCU would keep
  a running zone on and its time limit would restart from zero. The cost: an
  update during a watering run ends that run.

At boot the MCU answers the heartbeat and reports
`{"p":"krvsermlavj3lypv","v":"1.0.10","m":0}`.

## Datapoints

Mapped by switching each one and checking the terminals with a meter
(nothing connected):

| dpID | Type | What it does |
|---|---|---|
| 101–106 | switch | **Zones 1–6** |
| 110 | switch | **Zone 7** |
| 111 | switch | **Zone 8** |
| 1 | switch | **All zones on.** They come on one per second and then **stay on together**. Turning dp1 off again does *not* turn them off; switch each zone off. |
| 109 | switch | Same as dp1: all zones on |
| 107 | raw | `FF`. Probably the stock app's timers. Not touched. |
| 108 | enum | `0`. Accepted 1, 2, 3 and 9 with no visible effect, and reported each back. Unknown. |

dp1 and dp109 aren't in the example on purpose: eight 24 VAC solenoids at once
may be more than the 2 A adapter gives, and nothing needs it.

## Front panel

Every panel action is reported to ESPHome straight away:

| Buttons (circle = SELECT, ◀ = UP, ▶ = DOWN) | Effect | Reported as |
|---|---|---|
| ◀ short | Beep, a zone LED blinks (selects the zone) | nothing |
| ◀ then SELECT | That zone on; SELECT again turns it off | its zone dp on / off |
| Hold ▶ | Cancel all | every zone dp off |
| Hold ◀ ~5 s | **All 8 zones on**, one per second, staying on together (the manual says "one zone at a time"; it isn't) | each zone dp on |

Not tested: holding SELECT (Wi-Fi pairing: the MCU would ask the module to
reset Wi-Fi) and holding ◀ at power-on (MCU reset).

## LEDs and buzzer

- **Wi-Fi LED: red while an ESPHome API client (Home Assistant) is
  connected, off otherwise.** ESPHome's `tuya:` sends Wi-Fi state `0x04`
  ("cloud") only while an API client is connected and `0x03` ("router")
  otherwise, and this MCU only lights the LED for `0x04`. So until the device
  is in Home Assistant the LED stays dark, and that's fine.
- **Power LED (green) and buzzer: driven by the MCU** (the power LED goes out
  while the MCU is held in reset). No datapoint controls them.
- **Zone LEDs** follow the zones.

## Clock

The MCU keeps time on the HT1381 and asks the Wi-Fi module for the local time
(Tuya `0x1C`). With `tuya: time_id:` pointing at an SNTP clock, ESPHome answers
within seconds of boot (`Sending local time` in the log). With only Home
Assistant time, it answers once HA connects.

On this unit, NTP servers given **by name** never synced: the flow log showed DNS
queries and no NTP traffic at all. The same config with an **IP address first**
synced immediately. Hence the IP-first server list in the example.

`[E][tuya] Invalid command (0x20) received` after Wi-Fi connects is harmless:
it's the MCU asking for weather data, right after the module reports
"cloud" (see [the decompile](advanced.md#what-the-decompile-shows)).

## Wi-Fi: the network drop and its fix

**Symptom:** the CB3S associates, gets its DHCP lease, ESPHome logs
"Connected", and then within 1–25 minutes it stops answering ping, the API
and the web page. It keeps running and logging normally over serial. The AP
still lists it as connected with a strong signal, the gateway's own ping test
fails, and forcing a reconnect from the AP doesn't help. Power-cycling
sometimes gave a short window, and sometimes not even that.

**Cause:** [libretiny-eu/libretiny#316](https://github.com/libretiny-eu/libretiny/issues/316).
LibreTiny's `library-lwip/port/lwipopts.h` still sets the old
`DHCP_DOES_ARP_CHECK (0)`, but lwIP 2.2.0 uses `LWIP_DHCP_DOES_ACD_CHECK`,
which defaults on. The firmware contained `acd_*` and `dhcp_conflict_callback`.
Both LibreTiny 1.13.0 (ESPHome 2026.10.x) and 1.14.0 (2026.11.x) have it.

**Fix:** in `esphome:`

```yaml
  platformio_options:
    build_flags:
      - -DLWIP_DHCP_DOES_ACD_CHECK=0
```

Do a **clean build** (*Clean Build Files* in the dashboard); the ACD symbols
should then be gone from the ELF. **Partial result so far:** in the first hour
with the flag it was mostly reachable, but it had **one 4.5-minute outage**
(associated, not answering) that ended when it dropped and rejoined Wi-Fi on its
own, plus a few gaps of 1–8 s. Before the flag, an outage lasted until a
power-cycle. So the flag helps, but it may not be the whole fix. *Long-term run
still in progress.*

**Things that did not help:** `power_save_mode: none` (kept anyway, it's
mains powered), ESPHome 2026.10.2 instead of 2026.11.0 (the
[2026.11 BK72xx report](https://github.com/esphome/esphome/issues/22977) looked
like the same thing but isn't the whole story), and UniFi SSID settings.
*Not yet tried: 2026.11.x with the flag.*

**If a build drops it off the network**, you can't update it over Wi-Fi any
more, so it's back to serial. Keep the adapter handy when trying new builds.
