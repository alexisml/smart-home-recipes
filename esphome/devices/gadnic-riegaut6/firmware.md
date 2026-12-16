# Gadnic RIEGAUT6: firmware settings (ESPHome)

[README](README.md) · [Flashing](flashing.md) · [Firmware settings](firmware.md) · [Advanced notes](advanced.md)


The core package, [`gadnic-riegaut6.yaml`](gadnic-riegaut6.yaml), has
`bk72xx` / `cb3s`, the `tuya:` component on UART1 at **9600**, logs on UART2,
the [Wi-Fi fix](#wi-fi-the-network-drop-and-its-fix), the 8 zones, a settable
time limit per zone, all zones off at boot, "one zone at a time" and a
"Watering" sensor. [`extended.yaml`](extended.yaml) adds
[history, a schedule, alerts, daily budgets and a timed run](#extended-package). Your config adds Wi-Fi,
the API, OTA, the web page and the [`resilience`](../../common/resilience/)
and [`diagnostics`](../../common/diagnostics/) packages, as in
[`example.yaml`](example.yaml) / [`example-extended.yaml`](example-extended.yaml).
Build it with any recent ESPHome; it was tested with 2026.10.2.

## Settings

| Setting | Where | Default | What it does |
|---|---|---|---|
| `name` / `friendly_name` | substitutions | `irrigation-controller` | Hostname and Home Assistant device. Pick before the first flash: entity ids derive from it. |
| **Zone max runtime** | entity (Home Assistant / web page), default from `gadnic_zone_max_runtime_minutes` | 60 min (1–240) | Every zone turns itself off after this long, however it was started. Kept across reboots; a change applies to zones started after it. |
| **One zone at a time** | entity | on | Turning a zone on turns the others off. The panel's "run all" then ends with only the last zone on. |
| `gadnic_time_id` | substitutions | `resilience_time` | The clock that answers the MCU's time request (see [Clock](#clock)). |
| Entity names | substitutions (`gadnic_*_name`, listed at the top of each package) | English | Rename anything, e.g. for a non-English Home Assistant. Pick them before adding the device to Home Assistant: entity ids derive from them. |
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
- **All zones off at boot.** 15 s after the Wi-Fi module boots, the package
  turns every zone off. After a power cut the MCU starts with everything off
  anyway; this covers an OTA update or a module crash, where the MCU would keep
  a running zone on and its time limit would restart from zero. The cost: an
  update during a watering run ends that run.

- **Every OFF is checked.** ESPHome's `tuya:` component sends each command
  once: after start-up it doesn't retry when the MCU doesn't answer, and it
  skips an OFF when the MCU's last report already says off (which happens
  when an OFF follows an ON before the MCU has echoed the ON). Either way a
  valve could stay open while ESPHome shows it off and its time limit is
  stopped. So the package keeps the MCU's own report for each zone and, 2 s
  after any OFF (and twice more), forces the OFF out again if the MCU still
  reports the zone on. If it's still on after that, **Valve not closing**
  (`device_class: problem`) turns on, an ERROR is logged, and OFF is re-sent
  every 30 s until the MCU reports the zone closed. Turning that zone on again
  clears it; the next OFF is checked afresh, so a valve that really won't
  close shows up again within about 8 s. *Compiled, not yet seen
  on the device.*
- **Watering** (`device_class: running`) is on while any valve is on, whatever
  started it.

At boot the MCU answers the heartbeat and reports
`{"p":"krvsermlavj3lypv","v":"1.0.10","m":0}`.

## Extended package

[`extended.yaml`](extended.yaml) loads the core and adds:

- **History**, kept across reboots and written to flash only when it changes:
  per zone *Last watering* (start time) and *Last duration* (minutes); for the
  controller *Last watering* (the newest of any zone) and *Last limit cut*
  (e.g. "Zone 3 29/11 07:30", the last run a limit cut short: the max runtime,
  or a daily cap spent mid-run or lowered under a running zone). A start the
  caps refused isn't a cut, and neither is a `water_zone` run or a schedule
  pass that the max runtime stops at its planned end (within 2 s); a
  `water_zone` run asked longer than the max runtime is. Times go
  through a float, so they round to about 2 minutes. A run cut short by a power
  loss isn't recorded.
- **Schedule** (*experimental: compiled and its settings checked on the
  device, but it has never run a real watering*). Off until *Schedule enabled* is turned on:

  | Entity | Default | What it does |
  |---|---|---|
  | *Schedule enabled* | off | Master on/off. |
  | *Schedule only if HA is away* | on | On: a backup that runs only when Home Assistant has been gone for *Schedule HA away (h)* (24 h). Off: the normal schedule. |
  | *Schedule every (days)* / *Schedule start* | 2 d / 06:00 | When. It runs in a 30-minute window after the start time, if no zone has started (from any source) in the last N days. Watering by hand or from HA postpones it. |
  | *Schedule passes* / *Schedule pause between zones* | 1 / 0 min | The zone list runs this many times, each zone getting its minutes ÷ passes, so zones soak while the others run. |
  | *Schedule* (per zone) | `gadnic_zone_schedule_minutes` (30) | Minutes for that zone per run; 0 skips it. |
  | *Schedule running* | — | On while a run is going. Turn it on to run now (ignoring time, days and HA); off to stop and close all zones. |

  A run uses the normal zone switches, so the max runtime, the one-zone lock
  and the history all apply.
- **Over-limit alert.** The max runtime is a safety net, not a cap to plan
  around, so a pass longer than it isn't split; it's flagged. Whenever a zone's
  minutes, the passes or the max runtime change (and at boot), a zone whose
  minutes per pass exceed the max runtime gets an ERROR in the log, *Schedule
  over limit* (`device_class: problem`) turns on, and a Home Assistant
  notification names the zones. It clears itself once fixed. The notification
  needs **Allow the device to perform Home Assistant actions** on in the
  device's ESPHome integration options; texts are in `gadnic_alert_*`.
- **Daily budgets** (*compiled, not yet run on the device*). A guard
  against a runaway automation that keeps restarting zones: each run passes
  the max runtime, but together they wouldn't stop. Two caps, each off until
  set above 0; whichever runs out first stops a zone.

  | Entity | Default | What it does |
  |---|---|---|
  | *Zone max minutes per day* | `gadnic_zone_daily_max_minutes` (0 = off) | The most minutes any one zone may run in a day, however it's started (HA, `water_zone`, the web page, the front buttons, the schedule). Set it to one normal watering of your longest zone plus a margin. |
  | *Total max minutes per day* | `gadnic_total_daily_max_minutes` (0 = off) | The most minutes of watering in a day over all zones together. Set it to a normal day's watering of all zones plus a margin. |
  | *Minutes today* (per zone) / *Total minutes today* | — | Minutes used today, per zone and in total. Counted with the caps off too. |
  | *Zone daily budget spent* | — | `device_class: problem`. On while some zone has used its own cap. |
  | *Total daily budget spent* | — | `device_class: problem`. On while the total cap is used up: every zone stays closed until the next day. |
  | *Reset today's minutes* | — | Button (config). Sets every zone's and the total's minutes today to 0 and takes the clock's date as today. For a wrong count or a date stuck after a bad clock sync. It gives the zones their full caps back, so use it on purpose. |

  Two sensors rather than one with a reason, so an automation or a dashboard
  can tell "one zone is done for today" from "everything is done for today"
  without parsing text.

  How it counts:
  - **Every started minute counts**, to the zone and to the total: the first
    as the zone opens, each next one 2 s into it. A run of 1 s costs a
    minute, a run of exactly 10 minutes costs 10 (the 2 s let it close
    first), 10 min 30 s costs 11. A reboot can't hide a minute already
    started, so after a reboot the count can be up to a minute high, never
    low.
  - **A spent zone doesn't open.** In the extended package each zone's
    *Valve* in Home Assistant and on the web page is a template switch in
    front of the (now internal) tuya switch, with the same name on the same
    zone sub-device, so the Home Assistant entity doesn't change. The tuya
    switch is renamed "<Valve> MCU": the web page looks switches up by name,
    internal ones included, so with the same name it would reach the tuya
    switch first and skip the check. (A hand-typed web address with the
    "MCU" name still reaches it, as the web server doesn't check `internal`;
    the page has no login anyway, see *Web page* above.) It checks
    the caps before anything is sent: a refused start from Home Assistant,
    the web page, `water_zone` or the on-device schedule never reaches the
    MCU, the valve doesn't open, and *One zone at a time* doesn't close the
    other zones.
  - **The MCU's own starts are caught after the fact.** The front buttons and
    the MCU's stored programs open the valve at the MCU first; ESPHome only
    hears about it from the MCU's report. Then the zone's `on_turn_on`
    turns it straight back off (forcing the OFF out), so the valve is open
    for about the time of that round trip (well under a second, *not yet
    measured*). *One zone at a time* has already closed the other zones by
    then, and the OFF is checked like any other (see *Every OFF is checked*).
  - **A running zone is turned off when its cap runs out.** Any change to
    either cap (even setting it to the same value) closes every running zone
    that has used all of its cap. A zone in its last allowed minute counts
    as having used it all, so it closes then, up to a minute early.
  - **Reboots and power cuts:** the counters are kept across reboots. They
    reach flash at most once a minute while a zone runs, plus once as each
    run's first minute is charged. So a power cut can lose up to one minute
    charged in the last 60 s (never a run's first minute). The valves close
    on a power cut anyway.
  - **Midnight:** the counters go back to 0 within a minute of local midnight
    (or at the first zone start after it). A run that crosses midnight is
    split: the minutes after midnight count for the new day. The max runtime
    still caps that run.
  - **No clock:** without a valid time (no NTP and no Home Assistant since
    boot) nothing resets, so the counters keep counting into the day they
    belong to: less water, never more. With no date stored yet (first clock
    after a fresh flash, or *Reset today's minutes* pressed without a clock),
    the first valid date is taken as the counters' day without resetting
    them, so minutes counted before it still count.
  - **Clock jumps:** a clock up to a day behind the counters' day is
    ignored. A jump of more than a day either way (the device was off for
    days, or a bad sync gave a wrong date, or corrected one) is only taken
    once the clock has said so for an hour; then that date becomes today and
    the counters reset. So a single bad sync can't store a far-future date
    that would block resets for years, and in the worst case *Reset today's
    minutes* puts things right by hand.
  - **The cost of that hour:** after more than a day without power, the
    counters from the last day the device was on still count for the first
    hour. If a cap was used up that day, zones stay refused for that hour,
    and an on-device schedule whose 30-minute start window falls inside it
    (for example the "HA is away" backup) is skipped that day and tried
    again on its next day. That's kept on purpose: a long outage and a bad
    clock sync look the same from here (a big jump at the first sync), and
    the hour is what stops a bad sync from resetting the caps. *Reset
    today's minutes* ends the wait by hand.

  **Does the total cap add anything?** The max runtime limits one run; the
  per-zone cap limits how many runs a zone gets in a day, so with N zones
  wired a runaway automation can water for at most N × the per-zone cap.
  The total cap lowers that to its own value. That's worth it when:
  - many zones are wired (8 × a per-zone cap is a lot of water), or
  - the zones need very different times: the per-zone cap must fit the
    longest zone, so a short zone could run that long too; the total cap
    keeps the day near what you actually water, or
  - the water source is shared and limited (one tank, one pump), so the
    day's sum is what matters.

  With two zones and similar times it adds little: the worst case drops from
  2 × the per-zone cap to the total cap. It also has a cost: a long extra run
  by hand on one zone can use up the total and leave the other zone dry that
  day. Leave it at 0 if that trade isn't worth it.
- **Settings conflict** (*compiled, not yet run on the device*). *Settings
  conflict* (`device_class: problem`) turns on, and *Settings conflict
  reason* says why, when these values contradict each other:

  | Condition | Why it's flagged |
  |---|---|
  | Total cap > 0, per-zone cap > 0, and the total cap is below the per-zone cap | No zone can ever reach its own cap. |
  | *Schedule enabled* on, and a zone's schedule minutes, as charged (passes × each pass rounded up to a whole minute, each pass cut at the max runtime), exceed the per-zone cap | That zone's scheduled watering will be cut short. |
  | *Schedule enabled* on, and the whole schedule run, as charged, exceeds the total cap | The last zones of the run will be cut or skipped. |

  The schedule checks apply both to the normal schedule and to the "only if
  HA is away" backup: it's the same run. They don't know about watering
  from elsewhere the same day, which shares the caps. It only warns: it
  never changes a setting or blocks watering. Checked at boot and whenever
  the max runtime, a cap, a zone's schedule minutes, the passes or *Schedule
  enabled* change. A max runtime longer than a cap isn't flagged: the max
  runtime is a per-run safety net, normally longer than a day's cap, and the
  cap just ends that run first. A pass longer than the max runtime has its own alert
  (*Schedule over limit*, above). The reason lines are printf texts in
  `gadnic_conflict_*`; keep them short (Home Assistant cuts a text at 255
  characters).
- **Timed run** (*compiled, not yet run on the device*). The `water_zone`
  action opens a zone and the device itself closes it, so the run ends on time
  even if Home Assistant restarts or goes away mid-run. In Home Assistant it's
  the action `esphome.<name>_water_zone`:

  ```yaml
  action: esphome.irrigation_controller_water_zone
  data:
    zone: 1       # 1-8
    minutes: 10   # 0 turns the zone off
  ```

  - A run asked longer than *Zone max runtime* is ended by it (logged as a
    warning, and recorded in *Last limit cut*).
  - A zone with a cap spent (its own or the total) isn't opened; one with
    less left than asked opens and stops when the first cap runs out.
  - If the zone is already on, the timer starts now, but the max runtime
    still counts from when the zone first turned on.
  - Turning the zone off any other way cancels the timer, so a later plain
    turn-on runs until the max runtime as usual.
- Needs the [`resilience`](../../common/resilience/) package: the schedule uses
  its clock and its "Home Assistant down" counter, and the daily budget its
  clock.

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
| 107 | raw | **The MCU's own schedule table** (up to 10 programs). `FF` = none stored. Read-only in the package as *MCU schedules (raw)*. See [below](#dp107-the-mcus-schedules). |
| 108 | enum | **The weather the Tuya cloud last sent.** `0` without the cloud. Accepted 1, 2, 3 and 9 and reported each back, with no visible effect. Read-only in the package as *MCU weather*. See [below](#dp108-weather). |

dp1 and dp109 aren't in the package on purpose: eight 24 VAC solenoids at once
may be more than the 2 A adapter gives, and nothing needs it.

dp107 and dp108 were identified from
[tuya-local's SH07 config](https://github.com/make-all/tuya-local/blob/main/custom_components/tuya_local/devices/sh07_sprinkler_controller.yaml),
which lists this unit's product key (`krvsermlavj3lypv`) with the same zone
map, and from two of its issues with real values. In Tuya's cloud the device is
model `SH07X_GM`, category `sfkzq`.

### dp107: the MCU's schedules

The stock app's programs are stored and run **by the MCU** with its own
clock, not by the Wi-Fi module. So a program written here would keep watering
even with no Wi-Fi at all. The package's time limit and history would still
see those runs, because the MCU reports each zone turning on.

Layout, from [tuya-local #2143](https://github.com/make-all/tuya-local/issues/2143)
and a sample on this product key in
[#5897](https://github.com/make-all/tuya-local/issues/5897) (decoded and
checked):

```
FF                                   start of the table
FF nn  en  HH MM  days  cyc  soak  wx  (zone min)...   one program
```

| Field | Meaning |
|---|---|
| `nn` | Program number, 1–10 |
| `en` | `01` enabled, `00` disabled |
| `HH MM` | Start time, hours and minutes as bytes |
| `days` | Weekday bitmask. `FE` = every day; `AA` = Sun/Tue/Thu/Sat, which suggests bits 1–7 = Sun–Sat (*unconfirmed*) |
| `cyc`, `soak` | Cycle and soak minutes |
| `wx` | Smart weather: `01` = skip on rainy or snowy days (from dp108) |
| `zone min` | Zone number (1–8, so zone 7 is `07`, not its dp) and its minutes; repeats until the next `FF` |

For example `FF 02 01 01 0F 2A 0C 06 01 02 0C 03 0C …` is program 2,
enabled, 01:15, days `2A`, cycle 12, soak 6, smart weather on, then zones 2
and 3 for 12 min each, and so on.

*Not tried here:* writing a program to dp107 from ESPHome.

### dp108: weather

Set by the Tuya cloud (sunny / cloudy / rainy / snowy) for the smart-weather
skip; a cloud-connected unit reported `cloudy`. Without the cloud nobody sends
it, so it stays `0`. The index order is *unconfirmed* (likely 0 sunny,
1 cloudy, 2 rainy, 3 snowy). The MCU's `0x20` weather request (see
[Clock](#clock)) is probably how it asks for this.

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
