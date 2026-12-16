# Gadnic RIEGAUT6: 8-zone Wi-Fi irrigation controller (ESPHome)

**Status: working on one unit.** ESPHome runs on the Wi-Fi module, all 8 zones
are mapped and checked with a meter on the terminals, and the front buttons sync
back. Two things are required that aren't obvious: a **build flag** that stops
it dropping off the network, and a **zone time limit**, because the MCU happily
runs all 8 valves at once. Both are in the packages below.

Two packages, pick one:

| Package | Example | What you get |
|---|---|---|
| **Core**: [`gadnic-riegaut6.yaml`](gadnic-riegaut6.yaml) | [`example.yaml`](example.yaml) | 8 zones (each its own sub-device in Home Assistant), zone max runtime, all zones off at boot, one zone at a time, a check that every OFF reaches the valve, a "Watering" sensor |
| **Extended**: [`extended.yaml`](extended.yaml) | [`example-extended.yaml`](example-extended.yaml) | All of the core, plus history (last watering, last duration, last limit cut), a lean on-device schedule (*experimental*), an over-limit alert in Home Assistant, daily caps per zone and in total with a settings-conflict warning, and a timed-run action (`water_zone`) |

The extended package loads the core by itself, so a config uses one or the
other.

Anything marked *unconfirmed* hasn't been checked with a meter, a datasheet or
on the running device.

## Docs

| Page | What's in it |
|---|---|
| **README** (this page) | The product, how it works, quick start |
| [Flashing](flashing.md) | Flashing ESPHome on the CB3S **without desoldering**: pins, steps, the patched ltchiptool, what goes wrong |
| [Firmware settings](firmware.md) | The packages and their settings, the schedule, the datapoint map, front panel, LEDs, clock, and the Wi-Fi drop fix |
| [Advanced notes](advanced.md) | Board parts and photos, headers, the stock firmware dump and what its decompile shows |

## Quick start

1. Back up the stock firmware and flash ESPHome: [Flashing](flashing.md).
2. Copy [`example.yaml`](example.yaml) (or
   [`example-extended.yaml`](example-extended.yaml)), fill in your secrets,
   pick a name, and build it. The first build must be a clean build (the
   package sets the `LWIP_DHCP_DOES_ACD_CHECK` flag).
3. Add it to Home Assistant. The Wi-Fi LED turns red while HA is connected.
4. Check each zone on its terminal before connecting valves.

## How it works

The board has two chips: a **Tuya CB3S** Wi-Fi module (Beken BK7231N) and a
**Nations N32G452** MCU with an HT1381 clock. The MCU runs the zones (triacs),
buttons, LEDs and buzzer; the CB3S only talks to it over serial (TuyaMCU). So
ESPHome replaces the CB3S's firmware and uses the `tuya:` component; the MCU
and its firmware stay as they are. Details: [Advanced notes](advanced.md).

![Board](images/board.jpg)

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
  per terminal. Not for DC valves: the outputs are triacs.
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
the cloud. The manual says only one zone runs at a time; holding UP actually
turns all 8 on together (see [Front panel](firmware.md#front-panel)).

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
- [make-all/tuya-local](https://github.com/make-all/tuya-local) and the people
  in its issues [#2143](https://github.com/make-all/tuya-local/issues/2143) and
  [#5897](https://github.com/make-all/tuya-local/issues/5897): the SH07 config
  with this product key, and the meaning and layout of dp107 (schedules) and
  dp108 (weather)
- [gnacho/esphome-tuya-8zone-valve](https://github.com/gnacho/esphome-tuya-8zone-valve):
  the TY-W-8L board this one turned out *not* to be, and a useful reference for
  flashing BK7231N irrigation controllers
- [LibreTiny](https://github.com/libretiny-eu/libretiny),
  [ltchiptool](https://github.com/libretiny-eu/ltchiptool) and
  [bk7231tools](https://github.com/tuya-cloudcutter/bk7231tools): ESPHome on
  Beken chips, flashing, and dump dissection
