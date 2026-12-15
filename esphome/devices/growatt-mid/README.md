# Growatt MID inverter over RS485

Reads a Growatt three-phase inverter straight from its RS485 port with an
ESP32: PV inputs, AC power, voltages, currents, energy, temperature, status
and fault codes, every 10 seconds. No cloud and no Growatt account, and the
vendor's Wi-Fi stick can stay plugged in.

**Read-only.** Nothing here writes to the inverter.

**Status: working on one unit**, a MID 15KTL3-XL2 on a 3-wire (delta) grid,
with ESPHome 2026.11.2 (ESP-IDF). See [What's not confirmed](#whats-not-confirmed).

| Docs | |
|---|---|
| This page | The firmware: setup, entities, other Growatt models |
| [hardware.md](hardware.md) | How ours is wired, with photos and schematic, and better parts to buy |
| [testing.md](testing.md) | Check the RS485 side with a multimeter **before** connecting the inverter, and what to do if there's no answer |
| [registers.md](registers.md) | What the inverter reports, register by register, and how to dump your own |

## What you need

- An ESP32. The package uses its hardware RS485 mode, so not an ESP8266.
- An RS485 transceiver, or a board with one built in. Prefer a 3.3 V one:
  see [hardware.md](hardware.md#what-to-buy-instead).
- The plug for the inverter's COM port. Ours is the 16-pin one.
- A twisted pair plus one wire for ground.
- A multimeter.

## Quick start

1. Copy [example.yaml](example.yaml) into a new ESPHome device. Set the pins
   and, for a 3-wire service without neutral, `growatt_grid_type: delta`.
2. Leave `growatt_test_tools: true` and flash it over USB, with nothing
   connected to A and B.
3. Do the [multimeter test](testing.md) on the bench, standalone: the inverter
   isn't needed at all. It takes two minutes and finds a
   dead transceiver before you go looking for it in the inverter.
4. Turn the inverter off (DC switch and AC breaker) and connect the COM plug.

   | Inverter, 16-pin COM plug | Transceiver |
   |---|---|
   | pin 3 | A |
   | pin 4 | B |
   | pin 2 | GND |

   The numbers are moulded on the plug. Check them against your manual: other
   models use [other connectors](#other-growatt-inverters).

   > **Never bridge pins 13 and 14**, and leave 9–14 empty. They are the DRM
   > inputs, and shorting 13–14 tells the inverter to disconnect.

5. Turn it on. **Inverter link** should go on within one poll (10 s).
6. Compare a few values with the inverter's display or the app. Then set
   `growatt_test_tools: false` and flash again.

## Settings

| Substitution | Default | What it does |
|---|---|---|
| `growatt_address` | `"1"` | Modbus address, shown on the inverter's display |
| `growatt_grid_type` | `wye` | `wye` starts with phase-to-neutral voltages enabled, `delta` with phase-to-phase |
| `growatt_pv_inputs` | `3` | `2` leaves the PV3 entities disabled |
| `growatt_max_kw` | `"20"` | Inverter size plus margin. Filters impossible jumps in Energy total |
| `growatt_poll_interval` | `10s` | How often everything is read |
| `growatt_tx_pin`, `growatt_rx_pin`, `growatt_flow_control_pin` | `"17"`, `"16"`, `"4"` | To DI, from RO, to DE and RE together |
| `growatt_test_tools` | `false` | Bus test, Modbus log and register dump. Unquoted `true` / `false` |
| `growatt_status_…` | English | The status texts |
| `growatt_…_name` | English | Every entity can be renamed |

`growatt_grid_type` and `growatt_pv_inputs` only decide what starts enabled
when Home Assistant first adds the device. After that, enable or disable
entities there.

## Entities

| Entity | Notes |
|---|---|
| PV power; PV1–3 voltage, current, power | |
| AC power, Frequency, Current R/S/T | |
| Voltage R/S/T or RS/ST/TR | By `growatt_grid_type`; the others start disabled |
| Energy today, Energy total | **Energy total** is the one for the Energy dashboard |
| PV1–3 energy today and total | Start disabled |
| Temperature | |
| Inverter status | Waiting, Normal, Fault, or No answer |
| Inverter link | Whether the inverter is answering |
| Status, fault, warning and derating codes | Raw numbers. Derating starts disabled |
| PV insulation | Starts disabled. Unknown while the inverter reports "not measured" |

### At night

The inverter turns off, and its RS485 with it. When it stops answering:

- Power reads **0 W**, so sums and templates keep working.
- Voltages, currents, temperature and codes go to unknown.
- Energy counters keep their last value.
- Inverter status says "No answer" and Inverter link turns off. That's how
  you tell a silent inverter from a real 0 W.

What it looked like on ours, over two evenings and one morning after mostly
sunny days:

- **Evening:** power reached 0 W, and the inverter kept answering for another
  10 to 25 minutes before going silent.
- **Morning:** it started answering about half an hour before producing. For
  the first 10 minutes it came and went, so Inverter link turned on and off
  and the status switched between "Waiting" and "No answer". Then it stayed
  at "Waiting" until the first watts, and "Normal" after that.
- Energy total held its value all night, and Energy today started again from 0.
- The ESP32 kept running all night, polling every 4th cycle, and picked the
  inverter up again by itself.
- Cutting the cable by day, for comparison: the readings blanked within 2
  seconds and came back 33 seconds after it was reconnected.

If you build an alert on Inverter link, expect that flicker at dawn.

### Energy total is guarded

Home Assistant reads any drop in a lifetime counter as a meter reset and
counts it all again. Readings that are zero, go down, or jump by more than
the inverter could have made are dropped, with a warning in the log.

## Other Growatt inverters

The wiring, the bus settings, the test tools and the night handling aren't
specific to this model. The **register addresses** are.

1. Find your model in
   [0xAHA/Growatt_ModbusTCP](https://github.com/0xAHA/Growatt_ModbusTCP).
   Its [profiles](https://github.com/0xAHA/Growatt_ModbusTCP/tree/main/custom_components/growatt_modbus/profiles)
   list addresses and scales for the MIC, MIN, MID, MOD, SPH, SPF, WIT and
   other families, and its docs have the
   [COM pinout of each connector](https://github.com/0xAHA/Growatt_ModbusTCP/blob/main/docs/hardware/models.md).
2. Dump your inverter's registers with the
   [test tools](registers.md#dump-your-own) and compare them with the
   profile. **A block that answers can still be empty**: ours replies to
   3000–3179 with nothing but zeros.
3. If block 0–124 has your data, this package may work as it is. If not,
   copy `growatt-mid.yaml` and change the `address:` of each sensor. Batteries
   need new sensors.

| Case | What to expect |
|---|---|
| Other MID, TL3-X / XL2, grid-tied | Probably the same block 0. Set `growatt_pv_inputs` and `growatt_max_kw`. *Unconfirmed* |
| Single-phase (MIC, MIN) | Data may be at 3000 and up. Needs other addresses. *Unconfirmed* |
| Hybrids and off-grid (SPH, SPF, XH, WIT) | Different maps and battery registers. Needs its own sensors |

If you get another model working, open an issue with the model and the dump.
Remove the serial number first.

**Or don't use this at all.** Growatt_ModbusTCP is a full Home Assistant
integration with many more models, and it can also control some of them. With
a Modbus gateway instead of an ESP32 it's the better choice if your model is
supported there. This package is for doing the polling on an ESP32, so the
night handling and the filters run on the device.

## What's not confirmed

- Fault, warning and derating codes: only ever seen at 0.
- PV insulation: only ever seen as "not measured".
- Nights after cloudy or rainy days. The ones above followed mostly sunny days.
- Phase-to-neutral voltages on a 4-wire service: ours is 3-wire.
- Boards with automatic direction: they compile, not tested.

## Credits

- [0xAHA/Growatt_ModbusTCP](https://github.com/0xAHA/Growatt_ModbusTCP) (MIT):
  the published Growatt V1.39 register table this is built on, the MID
  profile we compared against, and what 65530 means for insulation.
- [ESPHome](https://esphome.io): `modbus_controller` and the hardware RS485
  support in `uart`.
