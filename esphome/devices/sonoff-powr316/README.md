# Sonoff POW Origin (POWR316): pump guard

ESPHome for the Sonoff POWR316, set up to meter and protect a water pump. The
protection runs on the device: it keeps working without Home Assistant or
Wi-Fi.

Made for a house pump behind a pressure switch; confirmed on one unit. The
dry-run, over-current and long-run cuts have not fired on a real fault yet
(see [What's not confirmed](#whats-not-confirmed)).

## Features

- **Readings**: power, current, voltage, power factor, energy (works in the
  Energy dashboard), energy today. 10 s averages to HA; the protection reads
  1 s averages.
- **Running, starts and run time**: "Running", starts today, starts in the
  last hour, run time today, length of the last run.
- **Dry-run cut**: running but drawing less than a threshold for N seconds
  opens the relay. **Off until you calibrate it.** Optional auto-retry.
- **Over-current**: an alert above a current for 3 s; optionally also a cut.
- **Long run**: an alert after N minutes non-stop; optionally also a cut.
- **Short-cycling**: an alert when starts in the last hour reach a limit.
- **Cuts latch and survive reboots**: a pump cut for running dry stays cut
  after a power blip. Rearm with a short press on the button, the Rearm
  button in HA, or by turning Power on.
- **Manual OFF is remembered**: turned off by hand, it stays off across
  restarts. Otherwise it boots ON.
- **History**: a "Last cut" text (time, reason, W, A) and a "Cut" event
  entity HA automations can trigger on.
- **Optional HA note**: a notification in HA's bell on each cut, cleared on
  rearm (`powr316_ha_notification`).
- **Button**: short press = ON / rearm. Hold 1 s or more = OFF.
- **LEDs**: red on = relay closed, red blinking = cut latched; blue = ESPHome
  status.

## Before you start: the relay

The POWR316 has an ordinary relay: **powered off, rebooting or broken, it is
open and the pump gets no power.** Software can only close it quickly at
boot (about 0.1 s after the firmware starts). If the pump must run even when
the guard fails, this is the wrong device.

Sonoff rates the POWR316 at 16 A resistive and gives no motor rating. Here
the relay is not the pump's on/off switch: the pressure switch is. The relay
stays closed and only opens for a cut, at low current. Size the breaker and
wiring by Sonoff's manual (C20 A at most upstream, 1.0 to 4.0 mm² wire).

## Wiring

```
supply ── POWR316 ── pressure switch ── pump (and its capacitor box)
```

Terminals, left to right on the POWR316: L out, L in, N, N. Mains work:
breaker off, and if you are not sure, an electrician.

## Flash

The stock firmware can't be replaced over the air. The first flash is over
serial, with the case open and **mains disconnected the whole time**.

1. Remove the back screws. Find the 4 pads: 3V3, RX, TX, GND (check the
   silkscreen). Solder a header or hold pogo pins.
2. A USB-serial adapter set to **3.3 V**: adapter TX to RX, adapter RX to
   TX, GND, 3V3.
3. Hold the button while connecting power; release after about 2 s. The
   ESP32 now waits for a flash.
4. Flash from the folder with your config: `esphome run your-pump.yaml`
   and pick the serial port.
5. **It may boot-loop on the adapter** (`rst:0x1 (POWERON_RESET)` about
   0.1 s into setup, once a second). This family of Sonoff ESP32 boards is
   known for it: the adapter's 3.3 V can't supply Wi-Fi start. It doesn't
   mean the flash failed. Disconnect, close the case, boot it on mains.
6. The first boot on mains may come up in ESPHome's safe mode (only Wi-Fi
   and OTA, relay open), because of the loop. It leaves safe mode by itself
   after a few minutes, or at once when you flash it again over Wi-Fi.
7. Later changes go over Wi-Fi.

## Calibrate

The dry-run cut needs your pump's numbers. With the defaults it is off
(`powr316_dry_w: "0"`).

1. In HA, enable "Power 1 s" (diagnostic, disabled by default).
2. Open a tap and let the pump run a minute: note the power while water
   flows.
3. Close the tap: the pressure rises and the pump runs a little less until
   the pressure switch stops it. Note that power and how many seconds it
   lasts.
4. Set **Dry run: threshold** well under the lowest of those (leave room
   for low mains voltage), and **Dry run: seconds** longer than the run-on
   after a close.
5. Set **Over-current: threshold** above the normal current and under the
   pump's own thermal protection, if it has one.

One 0.5 HP house pump, for scale: about 750 W and 3.3 A while water flowed,
about 720 W for 14 s after a tap closed, power factor 0.98 (a
capacitor-run motor). It was set to cut under 600 W for 30 s and alert
over 4.5 A. Your pump will differ.

How much a pump draws when it really runs dry was not measured. It is
usually clearly less than when pumping, but check yours if you can do it
safely.

## Settings

Substitutions (set in your config; see `example.yaml`):

| Substitution | Default | What |
|---|---|---|
| `powr316_timezone` | `UTC` | for the daily counters and the time of a cut |
| `powr316_ha_notification` | `false` | the note in HA's bell; tick "Allow the device to perform Home Assistant actions" on its ESPHome entry first |
| `powr316_running_w` .. `powr316_long_run_min` | see the package | start values of the settings below |
| `powr316_overcurrent_cut_default`, `powr316_long_run_cut_default` | `RESTORE_DEFAULT_OFF` | whether those cuts start on |
| `powr316_*_name`, `powr316_reason_*`, `powr316_note_*` | English | entity names and texts |

Settings in HA (config entities; they survive reboots):

| Entity | Default | What |
|---|---|---|
| Running: threshold | 50 W | above this the pump counts as running |
| Dry run: threshold | 0 W (off) | running under this ... |
| Dry run: seconds | 30 s | ... for this long cuts it. The first 5 s of a start are ignored |
| Dry run: retry (min) | 0 (never) | turn it back on after this long, at most 3 times in a row |
| Starts per hour: alert | 12 | "Short-cycling" from this many starts in the last hour |
| Over-current: threshold | 10 A | "Over-current" after 3 s above this |
| Over-current: cut | off | also cut on over-current |
| Long run: alert (min) | 60 | "Long run" after this long non-stop |
| Long run: cut | off | also cut on a long run |

## Entities

| Entity | Type | Notes |
|---|---|---|
| Power | switch | the relay. OFF by hand is remembered; ON rearms a cut |
| Rearm | button | clears a cut and turns the relay on |
| Running | binary sensor | |
| Power, Current, Voltage, Power factor | sensors | 10 s averages |
| Power 1 s | sensor | diagnostic, disabled by default; for calibration |
| Energy, Energy today | sensors | kWh |
| Run time today, Last run | sensors | minutes; seconds |
| Starts today, Starts last hour | sensors | |
| Dry-run cut, Over-current cut, Long-run cut | binary sensors (problem) | on while that cut is latched |
| Over-current, Long run, Short-cycling | binary sensors (problem) | alerts |
| Last cut | text sensor | time, reason, W, A |
| Cut | event | types `dry_run`, `long_run`, `over_current` |

Pins, for reference: GPIO0 button, GPIO5 blue LED, GPIO13 relay, GPIO16
CSE7766 (4800 baud, even parity), GPIO18 red LED.

## What's not confirmed

On one unit, on mains, behind a pressure switch:

- **Confirmed**: flashing, the boot loop on the adapter and booting on
  mains, readings during normal runs, the button, the relay, manual OFF
  kept across a restart, booting ON with nothing saved.
- **Not yet seen**: any real cut (dry run, over-current, long run), the
  auto-retry, the HA note and the Cut event firing. A test cut was armed
  but the pump didn't start during the window.

Reports welcome.

## Credits

- Pinout: the [esphome-devices](https://devices.esphome.io/) page for the
  Sonoff POWR316 and the [Tasmota template](https://templates.blakadder.com/sonoff_POWR316.html).
- Boot loop on serial power: the Home Assistant community thread
  ["Bootloop workaround for flashing Sonoff TH Elite ... with ESPHome"](https://community.home-assistant.io/t/bootloop-workaround-for-flashing-sonoff-th-elite-thr316d-thr320d-and-maybe-others-with-esphome-for-the-first-time/498868)
  and the notes on the POW Elite esphome-devices pages.
- [ESPHome](https://esphome.io): `cse7766`, `duty_time`, `total_daily_energy`.
