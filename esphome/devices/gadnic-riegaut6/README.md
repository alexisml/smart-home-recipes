# Gadnic RIEGAUT6: 8-zone Wi-Fi irrigation controller (teardown)

**Status: teardown notes only. No ESPHome package yet, and nothing has been
flashed.** This page records what is inside the unit so the next step can be
planned. Anything marked *unconfirmed* is read off the photos and not yet
checked with a meter or a datasheet.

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

![Board](board.jpg)

PCB silkscreen: **`SH_07X_DS_1348C50_V1`**.

| Ref | Part | Notes |
|---|---|---|
| U15 | **Tuya CB3S** Wi-Fi module (Beken **BK7231N**) | ![CB3S module](wifi-module.jpg) |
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
| ![Back of the board](back.jpg) Back: J5 UART (left, between the terminal blocks) and J2 SWD (right, under the front's V K O G) | ![Terminal block](terminals.jpg) Terminals: COM, COM, Z1–Z8, ACIN, ACIN |
| ![J5 UART header](back-j5-uart.jpg) J5: GND, TX, RX, VCC | ![J2 SWD header](back-j2-swd.jpg) J2: GND, SWDK, SWCLK, VCC |
| ![CB3S and CON1/CON2](cb3s-headers.jpg) CB3S with CON1/CON2 next to it | ![MCU, RTC and battery](mcu-rtc-battery.jpg) N32G452, HT1381 and CR1220 |
| ![Power supply](power-supply.jpg) Input protection, rectifier and XL7046 buck | ![Triacs and buttons](triacs-buttons.jpg) T405Q-600 triacs U8–U12 and buttons S2/S3 |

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
  The 8-zone unit likely continues to 108. *Unconfirmed.*
- The author **had to desolder the CB3S** and power it from an external 3.3 V
  to flash it, because the MCU disturbed the UART. They resoldered it
  afterwards.
- They ran OpenBeken with the TuyaMCU driver, and added a 30-minute auto-off per
  zone in case Wi-Fi or MQTT drops.

The plan for ESPHome is:

1. Optionally back up the CB3S flash, with
   [ltchiptool](https://github.com/libretiny-eu/ltchiptool) over UART. ESPHome
   doesn't need anything from it: the MCU reports its datapoints at boot.
2. Flash ESPHome on the CB3S (`bk72xx`, board `cb3s`) with the
   [`tuya:` component](https://esphome.io/components/tuya.html). On boot,
   ESPHome logs every datapoint the MCU reports. Map those to valve switches.
3. Keep the MCU as it is: buttons, LEDs and probably its offline schedule keep
   working.

Things to sort out before flashing:

- **UART sharing.** The CB3S's flashing UART is wired to the MCU. On the
  Elektroda unit this blocked flashing, and desoldering the module was what
  worked. Holding the MCU in reset or lifting its TX line may avoid that.
  *Untested here.*
- **Which header to use: CON1** (GND, TX1, RX1). Connect the USB adapter's RX
  to TX1 and its TX to RX1, without soldering on the module
  ([CB3S pinout](https://docs.libretiny.eu/boards/cb3s/)). CEN is not broken
  out: briefly short the CB3S's top-left pin (pin 1) to GND, or power-cycle the
  board, to enter download mode. CON2 carries TX2, so ESPHome's logs can go
  there (`logger: hardware_uart: UART2`) while UART1 talks to the MCU.
- **J2 (SWD)** reaches the MCU, not the CB3S. It isn't needed for ESPHome, and
  the MCU's firmware stays as it is.
- **Power.** Run the board from its own 24 VAC adapter while flashing. Don't also
  feed 3.3 V from the USB adapter.
- If the CB3S can't be flashed, a small ESP32-C3 board wired to its pads (3V3,
  GND, TX, RX) could replace it, with ESPHome's `tuya:` component doing the
  same job. Check first that the board's 3.3 V regulator can supply an ESP32's
  Wi-Fi peaks.

## Credits

- nkrt on Elektroda: the
  [CB3S + N32G452 irrigation controller write-up](https://www.elektroda.com/rtvforum/topic3991977.html)
  with dpIDs and flashing notes

- [gnacho/esphome-tuya-8zone-valve](https://github.com/gnacho/esphome-tuya-8zone-valve):
  the TY-W-8L board this one turned out *not* to be, and a useful reference for
  flashing BK7231N irrigation controllers
- [LibreTiny](https://github.com/libretiny-eu/libretiny) and
  [ltchiptool](https://github.com/libretiny-eu/ltchiptool): ESPHome on Beken chips
