# Gadnic RIEGAUT6: 8-zone Wi-Fi irrigation controller (teardown + ESPHome)

**Status: working on one unit.** ESPHome runs on the Wi-Fi module, all 8 zones
are mapped and checked with a meter on the terminals, and the front buttons sync
back. Use [`example.yaml`](example.yaml). Two things are required that aren't
obvious: a **build flag** that stops it dropping off the network (see
[Wi-Fi](#wi-fi-the-network-drop-and-its-fix)), and a **zone time limit**, because
the MCU happily runs all 8 valves at once.

This page records what is inside the unit, the stock firmware (dumped, and
the app decompiled), and how the CB3S was flashed **without desoldering it**.
Anything marked *unconfirmed* hasn't been checked with a meter, a datasheet or
on the running device.


## The product

- Sold as **Gadnic RIEGAUT6** ("Programador de riego"). The board is silkscreened
  `SH_07X`, which matches an OEM controller sold as **SH-07X**: for example
  Diivoo SH-07X ([eBay](https://www.ebay.com/itm/394978566224)) and Forrinx
  SH-07-X ([Made-in-China](https://www.made-in-china.com/showroom/doreen-ssg/product-detailIvbEukoOrdWn/China-Forrinx-Sh-07-X-APP-Water-Valve-Timer-Control-Alexa-Google-Home-Voice-Control-WiFi-Sprinkler-Controller.html)).
  The screenshots in the Gadnic manual come from a Forrinx account. An
  **SH-07X PRO** variant adds master valve and rain/freeze sensor terminals
  ([manual](https://manuals.plus/yangguang/sh-07x-pro-smart-wifi-sprinkler-controller-manual),
  FCC ID 2AR3P-SH-07XPRO, Shenzhen Shenan Yangguang Electronics). The same case
  is also sold under other names as a generic "Tuya 8-zone sprinkler controller".
- Manual (Spanish, PDF):
  [gadnic.com.ar/descargas/RIEGAUT6.pdf](https://www.gadnic.com.ar/descargas/RIEGAUT6.pdf)
- **Stock app:** Smart Life / Tuya. It pairs as "Smart Watering Timer" and needs
  the Tuya cloud.
- **Power:** an included AC-to-AC adapter, 230 V 50 Hz in, **24 VAC 2000 mA** out,
  into a barrel jack on the board.
- **Outputs:** 8 zones for standard **24 VAC** irrigation solenoids, one valve
  per terminal. Not for DC valves: the outputs are triacs (see below).
- **Front:** power LED, Wi-Fi LED, 8 zone LEDs, buzzer, and three buttons: SELECT
  (circle, top), UP (left arrow), DOWN (right arrow).
- **Rated** -10 to 55 °C, 10–90 % RH, non-condensing. Indoor case, no IP rating.

What the stock firmware does, from the manual:

| Action | Buttons |
|---|---|
| Select a zone | Short press UP or DOWN (the zone LED blinks) |
| Zone on / off | SELECT |
| Run all zones | Hold UP about 5 s |
| Cancel all zones | Hold DOWN |
| Wi-Fi pairing mode | Hold SELECT until the Wi-Fi LED blinks fast |
| Reset | Hold UP while powering on, until 2 beeps |

App features: up to 10 timers, cycle and soak, a "Smart Weather" rain skip from
the cloud. **Only one zone runs at a time.**

## Inside

![Board](images/board.jpg)

PCB silkscreen: **`SH_07X_DS_1348C50_V1`**.

| Ref | Part | Notes |
|---|---|---|
| U15 | **Tuya CB3S** Wi-Fi module (Beken **BK7231N**) | ![CB3S module](images/wifi-module.jpg) |
| U14 | **Nations N32G452CCL7** MCU (Arm Cortex-M4F), LQFP-48 | A separate microcontroller next to the Wi-Fi module. Marking: `N32G452 / CCL7 / TBD48002` (the last line looks like a lot code). |
| U13 + X1 + BT1 | **Holtek HT1381** (marked `HT1381 / Y6T07HG1`), 32.768 kHz-style crystal, **CR1220** coin cell | A **battery-backed real-time clock** (serial timekeeper, DS1302-style), so the MCU can keep time and schedules without Wi-Fi. |
| U5–U12 | **8 × ST T405Q-600** triacs | One per zone, 4 A / 600 V. Plenty of margin for a 0.3 A valve. |
| S1–S3 | Tactile buttons | Pressed by the front pad |
| — | Buzzer (marked THDZ) | Centre of the board |
| DC1 | Barrel jack | 24 VAC in from the adapter |
| RV1 + yellow disc (marked `X72 XF250`) | Input protection | Blue disc at RV1 and a large yellow disc across the AC input. Probably a varistor and a PTC fuse. *Unconfirmed.* |
| U3, D2, D3 | Rectifier area next to RV1 | Turns the 24 VAC into DC for the buck converter. *Unconfirmed.* |
| U1 + L1 ("101") + SS310 | **XLSEMI XL7046** buck converter, 100 µH inductor, SS310 Schottky, 100 µF 50 V caps | Makes the low-voltage rail from the rectified 24 VAC (220 µF 16 V on its output) |
| U2, U4 | Small regulators next to the 220 µF 10 V caps | Likely the 3.3 V rail(s) for the CB3S and the MCU. Markings not read. |
| CON1 (3-pin) | Unpopulated header right next to the CB3S | **GND, TX1, RX1** (square pad = GND, then TX1 = CB3S pin 16 / P11, then RX1 = pin 15 / P10). The CB3S flashing header. Checked with a multimeter. |
| CON2 (2-pin) | Unpopulated header below CON1 | **GND, TX2** (square pad = GND, then CB3S pin 11 / P0 / TX2): the Beken log output. Checked with a multimeter. |
| J2 | 4 holes, labelled **V K O G** on the front (near RV1, the blue disc) and **GND, SWDK, SWCLK, VCC** on the back | **SWD** for the N32G452. Front V = VCC, K = SWCLK, O = SWDIO (the back's "SWDK"), G = GND. |
| J5 | 4 holes between the terminal blocks, next to C16. The front shows **G T R** (by J3), the back shows **GND, TX, RX, VCC** | A **UART** breakout with **no continuity to the CB3S's TX1/RX1**, so probably the MCU's own debug/factory port. Not needed for flashing. |

Terminal block (push-in, left to right): **COM, COM, Z1–Z8, ACIN, ACIN**. The
ACIN pair is a second way to feed the 24 VAC, as an alternative to the barrel
jack. It is **not** a sensor input.

Near the coin cell there is a printed batch label: `SA-24`, a code, and `243`
(perhaps the production week).

### More photos

| | |
|---|---|
| ![Back of the board](images/back.jpg) Back: J5 UART (left, between the terminal blocks) and J2 SWD (right, under the front's V K O G) | ![Terminal block](images/terminals.jpg) Terminals: COM, COM, Z1–Z8, ACIN, ACIN |
| ![J5 UART header](images/back-j5-uart.jpg) J5: GND, TX, RX, VCC | ![J2 SWD header](images/back-j2-swd.jpg) J2: GND, SWDK, SWCLK, VCC |
| ![CB3S and CON1/CON2](images/cb3s-headers.jpg) CB3S with CON1/CON2 next to it | ![MCU, RTC and battery](images/mcu-rtc-battery.jpg) N32G452, HT1381 and CR1220 |
| ![Power supply](images/power-supply.jpg) Input protection, rectifier and XL7046 buck | ![Triacs and buttons](images/triacs-buttons.jpg) T405Q-600 triacs U8–U12 and buttons S2/S3 |

## What this means for ESPHome

This is **not** the TY-W-8L / TY-W-6L board that
[gnacho/esphome-tuya-8zone-valve](https://github.com/gnacho/esphome-tuya-8zone-valve)
supports. On that board the Wi-Fi chip drives the zones directly through shift
registers. Here a separate MCU (with what looks like its own clock) sits between
the Wi-Fi module and the triacs.

That points to a **TuyaMCU** design: the CB3S only talks serial to the MCU, and
the MCU runs the zones, buttons, LEDs and buzzer.

A matching board is documented on Elektroda:
[4/6/8 channel WiFi Smart Garden irrigation controller with TuyaMCU](https://www.elektroda.com/rtvforum/topic3991977.html)
(July 2023, the 4-channel version). It has the same **CB3S + Nations N32G452**
pair, and reports:

- **Zones are TuyaMCU dpIDs 101, 102, 103, 104** on the 4-channel unit, found
  with [TuyaMCU Analyzer](https://github.com/openshwprojects/TuyaMCUAnalyzer).
  This 8-zone unit reports 101–106 and 109–111 instead (see below).
- The author **had to desolder the CB3S** and power it from an external 3.3 V
  to flash it, because the MCU disturbed the UART. They resoldered it
  afterwards.
- They ran OpenBeken with the TuyaMCU driver, and added a 30-minute auto-off per
  zone in case Wi-Fi or MQTT drops.


## Flashing ESPHome without desoldering

This worked on this unit, but **it is fiddly: expect several failed attempts.**
The hard part is holding the MCU in reset by hand (pin 7 below) for the whole
write. Read the whole section first.

### The two problems

1. **The MCU shares the CB3S's flashing UART.** The N32G452's TX drives the
   CB3S's RX1. While the MCU runs, it talks over the bootloader and nothing
   links. Holding the MCU in **reset** (its NRST pin to GND) silences it.
2. **This CB3S's bootloader (`BK7231N_1_0_1`, "Unknown bootloader CRC
   0xB7BFA0CE") misbehaves**, as in
   [ltchiptool #29](https://github.com/libretiny-eu/ltchiptool/issues/29):
   - With P24 floating at reset, it *sometimes* reads the flash ID as `00 00 00`.
     ltchiptool then thinks the flash is 1 byte and refuses to read or write.
     **Pulling P24 low at reset** gives the real ID, `EB 60 15` (2 MiB). On a
     later session the ID read fine without P24, so try without it first.
   - The normal 4 KiB write packet makes it go silent. Small packets work.

### Where the pins are

![CEN, P24 and CON1 GND](images/flash-cen-p24.jpg)

![N32G452 pin 7 (NRST) and pin 9 (VDDA)](images/flash-mcu-nrst.jpg)

| Signal | Where | Use |
|---|---|---|
| GND, TX1, RX1 | **CON1** (square pad = GND) | Adapter GND / RX / TX. Adapter RX goes to TX1, adapter TX to RX1. |
| CEN | CB3S **pin 1** (top-left) | GND jumper: holds the CB3S off; pull it to boot into download mode |
| P24 | CB3S **pin 6** (left side) | **Optional.** GND jumper parked for the whole run, only if the flash ID reads `00 00 00` and writes fail |
| NRST | N32G452 **pin 7** (LQFP-48, count down the left side from the dot corner) | Hold to GND for the whole run (silences the MCU) |
| VDDA | N32G452 **pin 9** | **3.3 V. Never short it.** Pins 6 (OSC_OUT) and 8 (VSSA, ground) are harmless if bridged. |

The N32G452 follows the STM32F103 LQFP-48 pinout (5/6 OSC, 7 NRST, 8 VSSA,
9 VDDA). The crystal sits next to that side, which matches.

### Steps

1. Power the board from its own 24 VAC. Don't feed 3.3 V from the adapter:
   the adapter alone can't power both chips, and back-powering through TX/RX
   gave a "1 B flash" link with garbage. Unplug the adapter before applying
   24 VAC, then plug it back in.
2. Park a GND jumper on **CEN** (and on **P24** too, if a previous try showed
   `flash ID read: 00 00 00` and failed).
3. Start the tool (see below) with a long timeout (`-t 300`).
4. Hold **pin 7 to GND** and keep holding it.
5. Pull **only the CEN jumper**. The CB3S boots into download mode and links.
6. Keep holding pin 7 until it finishes. A full write takes 2–5 minutes.

**Pin 7 is the hard part.** It is a 0.5 mm-pitch LQFP lead, and a hand-held
wire or probe slips. When the MCU wakes even briefly, its 9600-baud traffic
lands in the middle of the 115200-baud write. The bootloader then answers with
an error (`BkFlashWriteResp(status=5, …)`) and goes silent:

```
D: Erasing and writing at 0x12000 (0.68%)
D:  - Erase succeeded @ 0x12000
W: chunk write died @ 0x12F80 (chunk 62 of 64)
W: Writing 4k (64 B chunks) failure @ 0x12000 (No response received), retrying (attempt 0)
W: Erasing failure @ 0x12000 (No response received), retrying (attempt 0)
E: ValueError: No response received
```

Reads (the stock dump) survived this much better than writes. A read sends
short commands and gets the data back on TX1; a write streams everything over
RX1, the line the MCU disturbs. Here, about one write in four got through.
One session took about a dozen tries, and every try needs re-parking CEN.
(The latest one, with a steady hold and the resume patch below, went through
first time.)
Brace your hand, use a sharp probe on the lead itself, or better, clamp it.
An SWD probe on J2 that halts the MCU would avoid this entirely. *Not tried.*

### The patched ltchiptool

[`tools/ltchiptool-2m.py`](tools/ltchiptool-2m.py) wraps
[ltchiptool](https://github.com/libretiny-eu/ltchiptool) 4.15.0 and patches
bk7231tools at runtime:

- **Forces 2 MiB** when the flash ID reads `00 00 00`, and reuses a good ID
  read earlier in the session.
- **Writes 64-byte packets, 15 ms apart**, and CRC-checks each 4 KiB sector.
  (128 B also worked here, and 256 B misreports as "0 bytes written" because the
  reply's length field is one byte.)
- **Resumes**: before writing a sector, it compares the chip's CRC for it and
  skips it when it already matches. When a run dies, run the same command again
  and it continues where the last one stopped. This is what finally got the
  last write through.
- **Copes with an unknown flash ID**: if the ID reads `00 00 00`, it checks
  the flash's protection bits instead of aborting, and writes only if they are
  clear (they were on this unit). Not needed so far: the run without P24 read
  the ID fine.

Run it with the Python that has ltchiptool installed:

```bash
# back up the stock firmware first (about 4 minutes)
python ltchiptool-2m.py flash read bk7231n stock-dump.bin -d /dev/ttyUSB0 -s 0 -l 0x200000 -t 300
# write ESPHome (the UF2 from ESPHome's "Manual download")
python ltchiptool-2m.py -v flash write firmware.uf2 -d /dev/ttyUSB0 -t 300
```

Settings: `LT_CHUNK` (packet size, 0 = stock 4 KiB), `LT_CHUNK_DELAY_MS`,
`LT_SKIP_SAME=0` to disable resuming.

### After flashing

- Remove all jumpers and the adapter, then power-cycle.
- **The adapter's RX on CON1 at power-up stops the CB3S booting.** For logs,
  use **CON2** (square = GND, other hole = TX2) at 115200. It's fine there
  even at power-up.
- Once ESPHome runs, update it over Wi-Fi. Serial is only needed again if a
  build won't boot.

## Running ESPHome

Use [`example.yaml`](example.yaml): `bk72xx` / `cb3s`, the `tuya:` component on
UART1 at **9600**, logs on UART2, the Wi-Fi fix below, a 30-minute limit per
zone, and the [`resilience`](../../common/resilience/) and
[`diagnostics`](../../common/diagnostics/) packages. Build it with any recent
ESPHome; it was tested with 2026.10.2.

At boot the MCU answers the heartbeat and reports
`{"p":"krvsermlavj3lypv","v":"1.0.10","m":0}`.

### Datapoints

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

**Add a maximum runtime per zone.** The example's `on_turn_on` script turns
each zone off after `zone_max_runtime`. It also fires when the MCU reports a
zone on (front buttons, its own timers), so it covers those too. A triac that
fails short is not covered by any software.

### Front panel

Every panel action is reported to ESPHome straight away:

| Buttons (circle = SELECT, ◀ = UP, ▶ = DOWN) | Effect | Reported as |
|---|---|---|
| ◀ short | Beep, a zone LED blinks (selects the zone) | nothing |
| ◀ then SELECT | That zone on; SELECT again turns it off | its zone dp on / off |
| Hold ▶ | Cancel all | every zone dp off |
| Hold ◀ ~5 s | **All 8 zones on**, one per second, staying on together (the manual says "one zone at a time"; it isn't) | each zone dp on |

Not tested: holding SELECT (Wi-Fi pairing: the MCU would ask the module to
reset Wi-Fi) and holding ◀ at power-on (MCU reset).

### LEDs and buzzer

- **Wi-Fi LED: red while an ESPHome API client (Home Assistant) is
  connected, off otherwise.** ESPHome's `tuya:` sends Wi-Fi state `0x04`
  ("cloud") only while an API client is connected and `0x03` ("router")
  otherwise, and this MCU only lights the LED for `0x04`. So until the device
  is in Home Assistant the LED stays dark, and that's fine.
- **Power LED (green) and buzzer: driven by the MCU** (the power LED goes out
  while the MCU is held in reset). No datapoint controls them.
- **Zone LEDs** follow the zones.

### Clock

The MCU keeps time on the HT1381 and asks the Wi-Fi module for the local time
(Tuya `0x1C`). With `tuya: time_id:` pointing at an SNTP clock, ESPHome answers
within seconds of boot (`Sending local time` in the log). With only Home
Assistant time, it answers once HA connects.

On this unit, NTP servers given **by name** never synced: the flow log showed DNS
queries and no NTP traffic at all. The same config with an **IP address first**
synced immediately. Hence the IP-first server list in the example.

`[E][tuya] Invalid command (0x20) received` after Wi-Fi connects is harmless:
it's the MCU asking for weather data, right after the module reports
"cloud" (see [the decompile](#what-the-decompile-shows)).

### Wi-Fi: the network drop and its fix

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
should then be gone from the ELF. With it, the unit has stayed reachable,
apart from isolated 1–8 s ping gaps. *Long-term run still in progress.*

**Things that did not help:** `power_save_mode: none` (kept anyway, it's
mains powered), ESPHome 2026.10.2 instead of 2026.11.0 (the
[2026.11 BK72xx report](https://github.com/esphome/esphome/issues/22977) looked
like the same thing but isn't the whole story), and UniFi SSID settings.
*Not yet tried: 2026.11.x with the flag.*

**If a build drops it off the network**, you can't update it over Wi-Fi any
more, so it's back to serial. Keep the adapter handy when trying new builds.

## The stock firmware

Dumped before ESPHome went on (unit never paired, so no Wi-Fi credentials in
it). Two reads gave the same SHA-256. Files in [`stock-firmware/`](stock-firmware/):

| File | What |
|---|---|
| `cb3s-stock-dump-2mib.bin` | Full 2 MiB flash read, SHA-256 `c7069e29…ad4b872`. Write it back with ltchiptool to return to stock. |
| `cb3s-stock-app-decrypted.bin` | The app partition, decrypted with `bk7231tools dissect_dump -e`. Loads at 0x10000. |
| `cb3s-stock-storage.json` | Tuya key-value storage. Includes this unit's Tuya uuid/authkey (unusable once it runs ESPHome). |

From the storage: product key `krvsermlavj3lypv`, module firmware 2.1.17, MCU
firmware 1.0.10, **`baud_cfg.baud = 9600`**, country code US.

### What the decompile shows

The app is **Tuya's generic "MCU module" firmware**: the serial protocol, cloud
connection, OTA and BLE provisioning. **It contains no irrigation logic.** It
never touches the HT1381 clock, the triacs, the buttons or the LEDs; the
N32G452 owns all of that. ESPHome's `tuya:` component takes over the same
role, so there is nothing else on the CB3S to replicate.

- The **datapoint list isn't stored on the board.** The module learns the
  schema from the Tuya cloud on pairing, so dpIDs can only be mapped by testing.
- **TuyaMCU command table** at 0xFEA94, 16-byte entries `{cmd, handler, …}`.
  MCU commands handled: 00 heartbeat, 01 product info, 02 working mode, 03, 04
  reset Wi-Fi, 05 reset mode, 06, 07 DP report, 08, 0A/0B/0C (MCU OTA, GMT
  time), 0E Wi-Fi test, 0F, 1C local time, 22 DP report sync, 23, 24 RSSI, 25
  heartbeat off, 2A, 2B network status, 2C, 2D MAC, 34/35 extended services,
  37 file.
- **0x20 is the weather service**, registered separately together with 0x21.
  Its handler references `expand_service_pull_weather_data` and
  `pub_service_open`.
  - The MCU sends a list of length-prefixed weather field names.
  - The module asks the cloud for them and **always replies 0x20 with two
    bytes**: `01 00` on success, `00 <err>` on failure.
  - The weather data then goes to the MCU later with **0x21**.
  - That is the app's "Smart Weather" rain skip. ESPHome doesn't implement it,
    so the MCU never gets an answer. Replying `00 02` would tell it weather is
    unavailable. *Not tried.*
- Disassembled with the GNU Arm toolchain:
  `arm-none-eabi-objdump -D -b binary -marm -Mforce-thumb --adjust-vma=0x10000`.
  Addresses above are in that load map.

## Credits

- nkrt on Elektroda: the
  [CB3S + N32G452 irrigation controller write-up](https://www.elektroda.com/rtvforum/topic3991977.html)
  with dpIDs and flashing notes
- J3r3Xy and markrudling in
  [ltchiptool #29](https://github.com/libretiny-eu/ltchiptool/issues/29): pull
  P24 low at reset to get a real flash ID from this bootloader
- devsaurus and bennydiamond in
  [libretiny#316](https://github.com/libretiny-eu/libretiny/issues/316): the
  lwIP ACD cause and the `-DLWIP_DHCP_DOES_ACD_CHECK=0` fix, including the
  UniFi report
- plplaaa2 and bdraco in
  [esphome#22977](https://github.com/esphome/esphome/issues/22977): the
  2026.11.0 BK72xx Wi-Fi report, the first lead
- [gnacho/esphome-tuya-8zone-valve](https://github.com/gnacho/esphome-tuya-8zone-valve):
  the TY-W-8L board this one turned out *not* to be, and a useful reference for
  flashing BK7231N irrigation controllers
- [LibreTiny](https://github.com/libretiny-eu/libretiny),
  [ltchiptool](https://github.com/libretiny-eu/ltchiptool) and
  [bk7231tools](https://github.com/tuya-cloudcutter/bk7231tools): ESPHome on
  Beken chips, flashing, and dump dissection
