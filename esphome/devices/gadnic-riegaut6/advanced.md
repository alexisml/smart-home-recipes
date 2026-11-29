# Gadnic RIEGAUT6: advanced notes

[README](README.md) · [Flashing](flashing.md) · [Firmware settings](firmware.md) · [Advanced notes](advanced.md)

Hardware details, the stock firmware and its decompile, and background that
isn't needed to use the controller.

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
  This 8-zone unit reports 101–106 and 109–111 instead (see [Datapoints](firmware.md#datapoints)).
- The author **had to desolder the CB3S** and power it from an external 3.3 V
  to flash it, because the MCU disturbed the UART. They resoldered it
  afterwards.
- They ran OpenBeken with the TuyaMCU driver, and added a 30-minute auto-off per
  zone in case Wi-Fi or MQTT drops.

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
