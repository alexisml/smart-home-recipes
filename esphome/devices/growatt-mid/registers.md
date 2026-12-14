# Growatt MID 15KTL3-XL2 registers

Read from one unit over RS485 while it was producing about 2.7 kW. Every value
came from a reply with a valid checksum. All input registers we read are in
[input-registers.csv](input-registers.csv).
Lifetime energy and working hours (55–58, 61–62, 65–66, 69–70, 91–92) are
example values, not ours.

**Link:** 9600 baud, 8N1, address 1. Firmware `DM1.0` / `ZBAD`.

Names come from the Growatt V1.39 table
[published by Growatt_ModbusTCP](https://0xaha.github.io/Growatt_ModbusTCP/developer/protocol-v139/),
which doesn't list the XL2.

## Which blocks have data

| Function | Registers | Result |
|---|---|---|
| 04 input | 0–124 | **Live data.** What the package reads |
| 04 input | 125–249 | Per-string values, insulation, DC injection |
| 04 input | 250–269, 875–919 | Zeros |
| 04 input | 3000–3179 | Answers, but all zeros |
| 04 input | 31000–31134 | **Live data**, Growatt's VPP map. Repeats block 0 |
| 04 input | 31135–31269 | Zeros |
| 03 holding | 0–269, 30000–30224 | Settings, identity, serial number |

## Useful input registers

32-bit values take two registers, high word first.

| Register | Meaning | Scale | Read | In the package |
|---|---|---|---|---|
| 0 | Status: 0 waiting, 1 normal, 3 fault | | 1 | yes |
| 1–2 | PV power, total | 0.1 W | 2792.1 | yes |
| 3 / 4 / 5–6 | PV1 V / A / W | 0.1 | 364.4 / 3.1 / 1129.6 | yes |
| 7 / 8 / 9–10 | PV2 V / A / W | 0.1 | 378.4 / 3.0 / 1135.2 | yes |
| 11 / 12 / 13–14 | PV3 V / A / W | 0.1 | 195.3 / 2.7 / 527.3 | yes |
| 35–36 | AC power, signed | 0.1 W | 2706.2 | yes |
| 37 | Frequency | 0.01 Hz | 50.03 | yes |
| 38 / 42 / 46 | Voltage R / S / T, to neutral | 0.1 V | 142.2 / 138.7 / 136.9 | yes |
| 39 / 43 / 47 | Current R / S / T | 0.1 A | 6.5 / 6.5 / 6.5 | yes |
| 40–41 / 44–45 / 48–49 | Apparent power R / S / T | 0.1 VA | 924.3 / 901.5 / 889.8 | no |
| 50 / 51 / 52 | Voltage RS / ST / TR | 0.1 V | 240.2 / 241.8 / 241.2 | yes |
| 53–54 / 55–56 | AC energy today / total | 0.1 kWh | 2.8 / 5300.0 | yes |
| 57–58 | Working time | 0.5 s | 1000 h | no |
| 59–70 | PV1–3 energy, today and total for each | 0.1 kWh | | yes |
| 91–92 | PV energy, total | 0.1 kWh | 5500.0 | no |
| 93 / 94 / 95 | Temperature: inverter (signed) / IPM / boost | 0.1 °C | 51.3 / 44.1 / 43.8 | 93 |
| 98 / 99 | Internal bus voltage, P / N | 0.1 V | 195.3 / 196.7 | no |
| 100 | Power factor. Probably (value − 10000) / 10000 | | 20000 | no |
| 102–103 | Output limit | 0.1 W | 16666.7 | no |
| 104 | Derating mode, 0 = none | | 0 | yes |
| 105 / 107 | Fault code / subcode | | 0 / 0 | 105 |
| 112 / 111 | Warning code / subcode | | 0 / 0 | 112 |
| 113 | Output | % | 16 | no |
| 142–143 / 146–147 / 150–151 | String 1 / 3 / 5: V, A | 0.1 | 366.0, 3.0 / 380.1, 3.0 / 195.7, 2.6 | no |
| 174 / 175 / 176 | String mismatch / imbalance / disconnected | bits | 0 / 0 / 0 | no |
| 200 | PV insulation. 65530 and up = not measured | kΩ | 65530 | yes |
| 201 / 202 / 203 | DC injection R / S / T | 0.1 mA | 12.4 / 10.4 / 2.0 mA | no |
| 205 | Leakage current | mA | 0 | no |

On a 3-wire service the R/S/T voltages are to a virtual neutral. RS/ST/TR are
the real ones.

## Why we trust the map

- The three PV inputs add up to exactly the total in 1–2, and AC is 97 % of it.
- The three PV lifetime counters add up to exactly 91–92.
- The vendor app shows the same voltages, currents, power and energy, allowing
  for its delay of a few minutes.
- Growatt_ModbusTCP's MID profile has the same addresses and scales where the
  two overlap.

Temperature, insulation, derating and per-input energy aren't in the app, so
those rest on the register table alone.

**Derating codes don't agree between sources.** The V1.39 table says 5 is boost
temperature; Growatt_ModbusTCP's list says single DC source. We have only seen
0. Don't build anything on them yet.

## The VPP range

| Register | Meaning | Scale |
|---|---|---|
| 31000 | Working state | |
| 31010–31015 | PV1, PV2, PV3: voltage, current for each | 0.1 |
| 31058–31059 | PV power, total | 0.1 W |
| 31100–31101 | AC power | 0.1 W |
| 31105 | Frequency | 0.01 Hz |
| 31106–31108 | Voltage RS / ST / TR | 0.1 V |
| 31109–31111 | Current R / S / T | 0.1 A |
| 31112–31113 | Growatt meter power. 0 without one | 0.1 W |
| 31114 | Inverter temperature | 0.1 °C |

## Dump your own

With `growatt_test_tools: true`:

1. Turn on **Modbus log** and open the device's log.
2. Set **Dump start** to the first register.
3. Press **Dump registers**. It reads 45 registers from there.
4. Repeat 45 further on.

The reply is hex: `01 04 5A`, then two bytes per register, then the checksum.
It can collide with the normal poll, so press again if nothing comes back.

**Dump holding registers** reads settings (function 03) instead. Two warnings:

- The holding block has your **serial number** (23–27, 209–213 and
  30001–30015 here). Remove it before you share a dump. That's why ours isn't
  published.
- It also has the grid protection limits. This package only reads them.
  **Don't write to them**: they belong to your installer and your utility.
