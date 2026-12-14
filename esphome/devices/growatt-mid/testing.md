# Test it before connecting the inverter

**This is a standalone bench test: just the ESP32, the transceiver, their
power supply and a multimeter.** The inverter isn't involved at all. You don't
need it nearby, switched on or wired up, and nothing is plugged into its COM
port. The sections that do need it come later and say so.

Three faults hid behind each other on our board, and each one looked like an
inverter that wouldn't answer:

| Fault | What it looked like |
|---|---|
| A MAX485 with a dead transmitter | Random bytes after every request, no reply |
| The [120 Ω resistor](hardware.md#r7-on-this-specific-module) on our specific module | Idle bus at 16 mV, below what the receiver can read |
| RX pulled low while sending | Good replies with a `00` in front, thrown away |

We chased addresses, baud rates and swapped wires first. A multimeter finds
the first two in two minutes.

## The multimeter test (no inverter)

You need `growatt_test_tools: true`, the board powered as it will be in use,
and **nothing connected to A and B**: no inverter and no cable.

Set the meter to DC volts, red probe on **A**, black on **B**. Change **RS485
bus test**, in Home Assistant or on the device's web page, and read:

| RS485 bus test | Expect, A to B | Our good module | Our dead one |
|---|---|---|---|
| Send 1 | about +2 to +5 V | +3.3 V | +0.48 V |
| Send 0 | the same, **negative** | −3.3 V | +0.24 V |
| Idle | **+0.2 V or more** | +3.7 V, R7 removed | 16 mV, R7 fitted |

Set it back to **Off** when you're done. Polling stops during the test, and it
ends by itself after 10 minutes or with a restart.

Our readings were taken with an earlier version of this test that drove the
same two pins. This version was checked by reading the pins back from the
chip, not yet with a meter. The dead module's +0.24 V was read with A still
wired to the inverter; you don't need that, and it's better without.

**What the result means:**

- **The sign flips and idle is above 0.2 V:** the board is good. Connect the
  inverter.
- **The sign doesn't flip:** the transceiver isn't sending. Measure at the
  module: VCC, then DI and DE to GND. The log shows what the ESP32 is
  driving: `Send 1: DI pin reads 1, DE/RE pin reads 1`. If the module's pins
  agree and A–B doesn't move, replace the module. Ours had perfect inputs and
  a dead output.
- **Idle is close to 0 V:** power off and measure the resistance from A to B.
  About 120 Ω means a terminator is loading the bus:
  [what to do](hardware.md#r7-on-this-specific-module).

Why steady levels? A meter averages real traffic. A stream of bytes gave us a
misleading 0.25 V.

Without an ESP32 you can do the same on the bare module: power it, tie DE to
VCC, and touch DI to VCC and then to GND.

## Then listen

Still without the inverter, turn on **Modbus log** and open the device's log
(logger at `INFO` or lower). There should be a request every 10 seconds and, with no cable, nothing else:

```
>>> 01 04 00 00 00 0F B0 0E
```

If bytes come back with nothing connected, your own board is making them.
A "reply" as long as the request, at any baud rate, isn't a reply.

**From here on you need the inverter.** Connect it as in the
[quick start](README.md#quick-start). A good answer starts with the address, `04` and
the byte count:

```
>>> 01 04 00 00 00 0F B0 0E
<<< 01 04 1E 00 01 00 00 61 F3 0D E9 ...
```

## If the inverter doesn't answer

Pass the multimeter test first. Then:

1. Is the inverter on? At night its RS485 is off too.
2. The address on its display matches `growatt_address`.
3. A, B and GND are on the right pins of the plug, by the moulded numbers.
4. Swap A and B. It does no harm.
5. Measure A to B with the inverter connected and the test on Idle: still
   +0.2 V or more.

Changing the baud rate is the last thing to try. Growatt uses 9600 8N1.

## A `00` before every reply

```
<<< 00 01 04 1E 00 01 ...     wrong
<<< 01 04 1E 00 01 ...        right
```

While the transceiver sends, its RO output is off. If something pulls that
line low, as our voltage divider does, the UART reads a `00`, and ESPHome's
parser starts there and drops the reply.

The fix is to let the ESP32's hardware RS485 mode drive the direction pin:
`flow_control_pin` goes under `uart:`, **not** under `modbus:`. The package
already does this. It matters if you write your own config.

## Warnings that are normal

- `Received unexpected frame` after **Dump registers**: ESPHome's parser
  didn't send that request.
- `Clearing buffer of 1 bytes` when the bus test goes back to Off.
- `set offline` if you start the bus test with the inverter connected. The
  readings blank, and come back within a minute of setting the test to Off.
