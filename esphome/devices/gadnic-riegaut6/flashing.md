# Gadnic RIEGAUT6: flashing ESPHome without desoldering

[README](README.md) · [Flashing](flashing.md) · [Firmware settings](firmware.md) · [Advanced notes](advanced.md)


This worked on this unit, but **it is fiddly: expect several failed attempts.**
The hard part is holding the MCU in reset by hand (pin 7 below) for the whole
write. Read the whole section first.

## The two problems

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

## Where the pins are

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

## Steps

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

## The patched ltchiptool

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

## After flashing

- Remove all jumpers and the adapter, then power-cycle.
- **The adapter's RX on CON1 at power-up stops the CB3S booting.** For logs,
  use **CON2** (square = GND, other hole = TX2) at 115200. It's fine there
  even at power-up.
- Once ESPHome runs, update it over Wi-Fi. Serial is only needed again if a
  build won't boot or drops off the network.
- Next: [Firmware settings](firmware.md).
