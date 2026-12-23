# Gaviota Elite-i awning motor with an RFXCOM RFX-433EMC

Controls a Gaviota awning motor from Home Assistant, locally: an RFXCOM
RFX-433EMC is paired with the motor as an extra remote and talks to Home
Assistant over MQTT. The original remote keeps working.

**Status: working on one awning.** Extend, retract and stop were checked at the
awning, and the original remote still works after pairing. See [What's not confirmed](#whats-not-confirmed).

| | Ours |
|---|---|
| Remote | Gaviota DD3402-03, 1 channel. It matches the one sold as "Elite-i" |
| Motor | Gaviota tubular motor with a built-in receiver, two power wires. We haven't read its label |
| Transmitter | RFXCOM RFX-433EMC, hardware 4.1, "MQTT WiFi" firmware V4055 |
| RFXCOM protocol | `DD27xx` |
| Home Assistant | MQTT integration, plus [Cover Time Based](https://github.com/Sese-Schneider/ha-cover-time-based) v4.16.0 |

RFXCOM lists "Gaviota Elite bi-directional" under `DD27xx`, together with
bi-directional Brel, Dooya and Motionblinds motors. We had found no report from
anyone using it with a Gaviota motor, hence this page.

## What doesn't work

- **A plain 433 MHz bridge.** A Sonoff RF Bridge with Portisch firmware never
  picked up a usable code from this remote, even 10 cm away, while it did
  receive another 433 MHz remote. According to
  [this analysis](https://community.home-assistant.io/t/dooya-ddxxxx-dd2702h-blind-support-using-a-rfxcom-rfx433/676288)
  of a similar Dooya remote, the DD2702H, the signal is FSK with an encrypted
  rolling code, so there is nothing to copy and replay.
- **Reading the position.** RFXCOM's guide lists only open, close and stop for
  `DD27xx`. The position in Home Assistant is an estimate from travel time.

Gaviota also has older one-way motors. RFXCOM lists those as `BlindsT6`, and
this page doesn't cover them.

## Pairing

### 1. Prepare the RFX-433EMC

1. Flash the **MQTT WiFi** firmware from
   [flasher.rfxcom.com](https://flasher.rfxcom.com), over USB, in a
   Chromium-based browser.
2. Connect it to your Wi-Fi and your MQTT broker, and note its MQTT client name.
   Here it is `rfx433`; upper and lower case matter.
3. Check that Home Assistant's MQTT integration shows the device.

RFXCOM's [downloads](https://rfxcom.com) include the "RFX MQTT User Guide",
which covers all of this.

### 2. Choose an ID

The topic for a new device is:

```text
<client name>/DD27xx_<ID><unit>/cfg
```

- **ID:** 8 hex digits that you make up. Don't look for the remote's own ID:
  with a rolling code it can't be used.
- **Unit:** `01` to `16`. Never pair with `00`, which means every motor with
  that ID.

Write the ID down. This page uses RFXCOM's example, `112233FF`, with unit `01`.
Use your own.

### 3. Pair it

> **Do this once.** In Gaviota's Elite-i manual, adding a remote (08.1) and
> deleting one (08.2) are the same key presses. Repeating the sequence with an
> RFX that is already paired should delete it from the motor.

Have the MQTT message ready before you touch the remote. In Home Assistant, go
to **Developer tools → Actions** and paste:

```yaml
action: mqtt.publish
data:
  topic: rfx433/DD27xx_112233FF01/cfg
  payload: program
```

Stand where you can see the awning, then:

1. On the original remote, press **P2** (on the back) for 1 second.
2. Press **P2** for 1 second again.
3. Send the message, once.

Don't pause between steps: for its first setup, the manual allows 10 seconds
before you have to cut the motor's power and start over. If several motors share
the power supply, the manual says to power one at a time while programming.

The motor should respond. If it doesn't, don't repeat the sequence straight
away: first try to move the awning from Home Assistant, in case it did pair.

Home Assistant then gets a new cover, named after the ID.

If the motor is already paired and only the Home Assistant device is missing,
send `add` instead of `program`. It creates the device without pairing.

### 4. Test it

Send short moves first, with a finger on stop. On ours:

| Command on the RFXCOM cover | The awning |
|---|---|
| Open | **Retracts** |
| Close | **Extends** |
| Stop | Stops |

That follows roller blinds, where open means rolled up. Yours may be the other
way round, so check before you automate anything.

## A better cover in Home Assistant

The RFXCOM cover only repeats the last command: no real position, and for an
awning the directions are swapped. It also offers position and tilt controls that
RFXCOM doesn't document for this protocol.

[Cover Time Based](https://github.com/Sese-Schneider/ha-cover-time-based) wraps
it in a second cover with the right directions and an estimated position. Install
it, create a **Cover Time Based** helper, and set it up from its configuration
card:

| Setting | Value | Why |
|---|---|---|
| Control Mode | Wrap an existing cover entity | The RFXCOM cover |
| Position reporting | Ignore all device reports | It only echoes commands |
| Force time-based positioning | On | It offers a position control that isn't documented to work |
| Invert position | On | So that open means extended. Leave it off if yours isn't swapped |
| Always re-send open/close at the endpoints | On | The original remote can move the awning without Home Assistant knowing, so a full open or close must always be sent |

Then time a full run each way with a stopwatch and enter both. Ours takes 56 s
to extend and 60 s to retract, so don't assume they are equal.

Finally:

- Set the new cover's type to **Awning** (**Show as** in its settings).
- **Hide** the RFXCOM cover, but don't disable it: the new one sends its commands
  through it.

## Limits

- **Nothing confirms a command.** If the radio signal is lost, Home Assistant
  still shows the awning as moved.
- **Moves made with the original remote aren't seen.** The estimate is wrong
  until the next full open or close.
- **Don't use it as the only wind protection.** It needs power, Wi-Fi, the
  broker and Home Assistant all working. For retracting on wind, a sensor paired
  directly with the motor doesn't depend on any of them.

If an automation retracts the awning, send the command twice. We repeat it after
10 seconds; the motor carries on when the same command arrives mid-move. Send
the repeat to the RFXCOM cover (open, on ours), because Cover Time Based sends
nothing while it is already closing.

## What's not confirmed

- Other Gaviota motors or remotes. Reports are welcome.
- The exact motor model.
- What happens on pairing twice. The warning comes from Gaviota's manual; we
  didn't try it.
- Range, and how it behaves over months. It was paired in December 2026.

## Credits

- [RFXCOM](https://rfxcom.com): the RFX-433EMC, its firmware and the RFX MQTT
  User Guide, the source of the topics, payloads and ID ranges
- [Sese-Schneider/ha-cover-time-based](https://github.com/Sese-Schneider/ha-cover-time-based):
  the estimated position
- Gaviota's Elite-i motor manual: the P2 sequence
- The Home Assistant forum thread linked above: the analysis of the DD2702H
