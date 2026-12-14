# Hardware: how ours is built, and what to buy instead

**This is what we had in the drawer, not the ideal setup.** It works, but the
MAX485 is a 5 V part next to a 3.3 V ESP32, and our particular module needed
a resistor removed. If you are buying parts, skip to
[what to buy instead](#what-to-buy-instead).

## Our build

| Part | Notes |
|---|---|
| ESP32 dev board (ESP-WROOM-32, 30-pin) | |
| Blue MAX485 module | Runs at 5 V. [R7 removed](#r7-on-this-specific-module) on ours |
| R1 1 kΩ, R2 2 kΩ | Bring RO's 5 V down to 3.3 V |
| J1, 3-pin screw terminal | A, B and GND to the inverter |
| J2, 2-pin screw terminal | 5 V in |
| 5 V supply | Ours is a PoE splitter set to 5 V |
| Cat6 cable | One twisted pair for A/B, one more wire for GND |

![Schematic: ESP32 and MAX485 at 5 V, with a divider on RO](images/schematic.svg)

```
ESP32                       MAX485 module
  GPIO17 (TX) ------------> DI
  GPIO16 (RX) <--+--[1k]--- RO      5 V in, about 3.3 V at the pin
                 +--[2k]--- GND
  GPIO4  -----------------> DE + RE (joined)
  VIN (5 V) --------------> VCC
  GND --------------------> GND
```

**Before powering it:**

- Measure the supply: 4.75–5.25 V and the right polarity. With 9 or 12 V the
  divider puts 6–8 V on GPIO16 and kills the ESP32.
- 5 V goes to VIN, never to 3V3.
- Don't connect USB and the 5 V supply at the same time.
- Use 2 kΩ for R2, not 2.2 kΩ: at 5.25 V the larger one puts 3.61 V on
  GPIO16, over the ESP32's 3.6 V limit.

### R7, on this specific module

**This is about the blue MAX485 module in the photo, not about RS485 or the
inverter.** Other modules have other resistors, or none, and the numbers on
the board may differ. Measure yours before removing anything.

![The MAX485 module with R7 marked](images/max485-module.jpg)

**What it is.** R7 (marked `121`, 120 Ω) sits across A and B as the bus
terminator. Two 20 kΩ resistors (R5 and R6, marked `203`) are meant to hold A
above B when nobody is sending. Against 120 Ω they can't:
5 V × 120 / 40 120 ≈ 15 mV. The MAX485 needs at least 200 mV to read a
definite "1", so in between its output is undefined.

**How to tell if yours has the problem.** This is done on the bench, without
the inverter: nothing connected to A and B. Take two readings with a
multimeter:

1. **Resistance, power off.** Meter on Ω, one probe on A and the other on B,
   at the screw terminal.

   | Reading | Meaning |
   |---|---|
   | About 120 Ω | There is a terminator across A and B. Do reading 2 |
   | Thousands of ohms or more | No terminator. Leave the module as it is |

2. **Idle voltage, power on.** Meter on DC volts, red on A, black on B, with
   **RS485 bus test** on *Idle* ([how](testing.md#the-multimeter-test-no-inverter)). On a
   bare module, tie DE and RE to GND first: left loose, this module pulls them
   high and transmits.

   | Reading | Meaning |
   |---|---|
   | +0.2 V or more | Fine. Leave the resistor alone |
   | Between −0.2 and +0.2 V | The receiver can't tell what it's reading. Remove the terminator |

To find the resistor on another module, look for one marked `121` or `1200`.
With the power off, it should read about 120 Ω from end to end, and close to
0 Ω from one end to A and from the other end to B.

**Removing it.** With the power off, unsolder it and **leave the pads open**.
Bridging them shorts A to B. Then repeat both readings. Ours:

| | Idle voltage, A to B |
|---|---|
| R7 fitted | 16 mV |
| R7 removed | +3.7 V |

We measured the voltages; the resistances above are what the parts should
give. We also didn't try a good module on the inverter with R7 still fitted,
so it may work without this.

On a few metres of cable at 9600 baud you don't need a terminator. On a long
run you do, at both ends, together with stronger bias resistors.

### The inverter's plug

![The 16-pin COM plug wired: pin 3 A, pin 4 B, pin 2 GND](images/com-plug.jpg)

| Pin | Signal | Our wire |
|---|---|---|
| 3 | RS485 A | blue |
| 4 | RS485 B | blue-white, same pair |
| 2 | Ground | orange |
| 9–14 | DRM inputs | **Empty. Never bridge 13–14** |
| 1 | +12 V output | Not used. It's switched, so it can't power the ESP32 |

- Find the pins by the numbers moulded on the plug, not by the position in
  the photo.
- Plug and unplug with the inverter off: DC switch off, AC breaker down.
- Swapping A and B does no damage. It just doesn't answer.

### Why it's not ideal

- It needs 5 V and a divider that a 3.3 V part wouldn't.
- The divider pulls RX low whenever the MAX485 is sending, which caused
  [a stray `00`](testing.md#a-00-before-every-reply) before every reply. The
  package avoids it.
- These modules also pull DI, DE and RE up to their own supply through 10 kΩ,
  so 5 V reaches the ESP32's pins, weakly, while it boots.
- No isolation between the inverter and the ESP32.
- Quality varies: one of our two modules had a dead transmitter.

## What to buy instead

**We haven't tested any of these.** The facts come from the makers' pages and
examples, so check them against the board you get.

### A 3.3 V transceiver

Same wiring, without the divider or the 5 V: VCC to 3V3 and RO straight to
GPIO16. Look for a module with a **MAX3485** or **SP3485** and separate DE
and RE pins, so the package works as it is and the multimeter test does too.

- Check the module for a 120 Ω resistor across A and B, with
  [the same two readings](#r7-on-this-specific-module).
- Don't run a plain MAX485 at 3.3 V: its datasheet says 4.75–5.25 V.

### A board with RS485 built in

Nothing to solder, and they take a wider supply.

| Board | RS485 | Supply | Pins |
|---|---|---|---|
| [Waveshare ESP32-S3-RS485-CAN](https://www.waveshare.com/wiki/ESP32-S3-RS485-CAN) | **Isolated**; 120 Ω by jumper, off by default | 7–36 V or USB-C | TX 17, RX 18, direction 21, as [a user reports](https://github.com/Sleeper85/esphome-yambms/issues/89) |
| [LilyGO T-CAN485](https://github.com/Xinyuan-LilyGO/T-CAN485) | MAX13487E, automatic direction | 5–12 V | TX 22, RX 21, plus three enable pins, below |
| [M5Stack Atomic RS485 Base](https://docs.m5stack.com/en/atom/Atomic%20RS485%20Base) with an Atom | SP3485EE | 6–24 V | See M5Stack's pin map |

Of these we'd start with the Waveshare: it's isolated and has a direction pin,
so it should only need the pins changed. It's an ESP32-S3, so change `board:`
too.

```yaml
substitutions:
  growatt_tx_pin: "17"
  growatt_rx_pin: "18"
  growatt_flow_control_pin: "21"
```

**LilyGO T-CAN485.** The transceiver switches direction by itself, so drop
the direction pin, and turn on the three enables that
[LilyGO's example](https://github.com/Xinyuan-LilyGO/T-CAN485/blob/arduino-esp32-libs_v3.0.1/examples/RS485/RS485.ino)
sets high. This validates, but hasn't run on the board:

```yaml
substitutions:
  growatt_tx_pin: "22"
  growatt_rx_pin: "21"
  growatt_test_tools: false   # the bus test needs a direction pin

uart:
  - id: !extend growatt_uart
    flow_control_pin: !remove

switch:
  - platform: gpio
    id: rs485_power
    pin: GPIO16
    restore_mode: ALWAYS_ON
    internal: true
  - platform: gpio
    id: rs485_receive
    pin: GPIO17
    restore_mode: ALWAYS_ON
    internal: true
  - platform: gpio
    id: rs485_enable
    pin: GPIO19
    restore_mode: ALWAYS_ON
    internal: true
```

The same `!extend` works for any module with automatic direction.
