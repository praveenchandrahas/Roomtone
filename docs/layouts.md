# Speaker layouts

Roomtone and [linux-theater-dsp](https://github.com/praveenchandrahas/linux-theater-dsp) were built for one rig: the
author's 5.1.2 (a Z906 for five satellites and the sub, a USB 7.1 interface whose RL and RR outputs feed two ceiling
speakers). They now read one **layout file** that says which speakers you have and which output each is wired to.
With no file, nothing changes: the built-in layout is the author's 5.1.2.

Only the author's 5.1.2 has run on real hardware. Every other layout has been tested in simulation only (see
[Honest limits](#honest-limits)).

## Set up your layout (five minutes)

The helper is `roomtone-layout` (installed by linux-theater-dsp: its package, or its `install-autoroute.sh`). From a
Roomtone checkout, `python3 autocal/layout.py` is the same program. None of these play sound.

1. **See what PipeWire shows:** `roomtone-layout --detect`. It lists your interface's output ports and proposes a
   preset by their number: 2 ports 2.0, 6 ports 5.1, 8 ports 7.1, 10 ports 7.1.2, 12 or more 7.1.4. (The author's
   5.1.2 is never proposed: it carries his measured numbers.)
2. **Write it:** `roomtone-layout --detect --device <your sink name> --write` writes the proposal with your
   interface's real port names. Or `roomtone-layout --init 7.1` writes a plain preset. Or open the Layout page,
   <http://127.0.0.1:8765/layout>: pick a preset, move speakers to the right output ports, check each with
   **Identify** (a 2-second tone at no more than -40 dBFS on that one speaker), and **Save**. Saving backs up the
   previous file and tells you what to restart. It restarts nothing itself.
3. **Check it:** `roomtone-layout --validate` says what is wrong in plain words, and which upmixers fit.
4. **Rebuild the DSP configuration** with `set-eq.py` (or `eq on`), restart the router and `theater-ctld`. autocal
   reads the file at the start of every run.
5. **Measure:** `autocal run --simulate` first (no sound), then a real `autocal check`. Every preset except the
   author's 5.1.2 starts with zero delays, zero trims and no tone filters; autocal proposes yours.

`roomtone-layout` with no option prints the active layout; `--presets` lists the presets; `--file PATH` works on
another file.

## The layout file

One file, `~/.config/roomtone/layout.yml` (override with `$ROOMTONE_LAYOUT`, or autocal's `--layout FILE`). YAML or
JSON. It is parsed as data and validated; nothing in it is executed. A bad file is refused with a message that says
which field is wrong, and nothing is changed. If the file does not exist, the built-in 5.1.2 layout (the author's rig)
is used.

```yaml
version: 1
name: "5.1.2"
preset: "5.1.2"              # which preset it started from (informational)
room_defaults: author         # author: the author's measured delays, trims and ceiling tone filters; neutral: all zero
amp_bass_management: true     # true: the amplifier sends bass to the sub itself (Z906-like); false: Roomtone does it where asked
crossover_hz: 140             # Roomtone's own crossover, used only for channels with bass: sub
output:
  device: alsa_output.usb-0d8c_USB_Sound_Device-00.analog-surround-71   # PipeWire sink node name of the interface
  channels: 8                 # number of output ports on the interface
  port_names: [FL, FR, RL, RR, FC, LFE, SL, SR]                         # PipeWire port suffix of each output port, in port order
microphone:
  device: null                # PipeWire source node name; kept in the file, but autocal does not read it yet: set $MIC
channels:
  - {name: FL,  role: bed,    port: 0, azimuth: -30,  elevation: 0,  bass: full}
  - {name: RL,  role: height, port: 2, azimuth: -37,  elevation: 55, bass: sub}
  # one line per speaker
```

| Field | Meaning |
|---|---|
| `name` | Label used everywhere (results, report, status page): 1 to 8 letters or digits, starting with a letter, unique. |
| `role` | `bed` (ear-height speaker), `height` (ceiling or top speaker, elevation at least 10°), `sub` (the subwoofer / LFE output; at most one). At least one `bed`. |
| `port` | Output port index on the interface (0-based). Each speaker needs its own port; unused ports stay silent. |
| `azimuth`, `elevation` | Degrees from the listening position (0 = straight ahead, negative = left, -180 to 180; elevation above ear height, -10 to 90). They only draw the plan view; they do not change any processing. |
| `bass` | `full`: the speaker's low end is left alone. `sub`: Roomtone high-passes it at `crossover_hz` (Linkwitz-Riley 4th order) and sends the low end, summed, to the sub. Needs a `sub` channel. |
| `crossover_hz` | 40 to 300; 140 by default. |
| `amp_bass_management` | `true` means the amplifier already splits bass for the speakers it drives, so a *bed* speaker may not be set to `bass: sub` (the file is refused). Height speakers may still be `bass: sub`: on the author's rig they are on a separate amplifier. `false` means Roomtone is the only thing doing it, wherever you ask for it. |
| `room_defaults` | `author`: starting values are the author's measurements (only meaningful for the author's rig). `neutral`: zero delay, zero trim, no ceiling tone filters, no bass filters until autocal proposes some. |
| `output.channels` | 2 to 32 output ports. |
| `output.port_names` | What PipeWire calls each output port, e.g. `playback_FL`. A 7.1 USB interface uses `FL FR RL RR FC LFE SL SR` (so `RL` is the rear-left port of the interface even when a ceiling speaker is wired to it). Interfaces with more outputs usually show `AUX8`, `AUX9`, and so on. Left out, they are filled in that way. |

### Presets

Shipped in the code and offered by `roomtone-layout` and the Layout page. Choosing one writes a normal layout file you
can then edit.

| Preset | Output ports | Speakers | Notes |
|---|---:|---|---|
| `2.0` | 2 | FL FR | No sub, no upmixers. |
| `2.1` | 6 | FL FR LFE | Sub on port 5 of a 6-output interface. |
| `5.1` | 6 | FL FR FC LFE SL SR | Surrounds on ports 2 and 3. |
| `5.1.2` | 8 | FL FR FC LFE SL SR RL RR | **The author's rig.** Reproduces the behaviour from before layouts, byte for byte (golden tests). The only preset with `room_defaults: author`. |
| `7.1` | 8 | FL FR FC LFE SL SR BL BR | |
| `7.1.2` | 10 | + TFL TFR | Needs a 10-output interface. |
| `7.1.4` | 12 | + TFL TFR TBL TBR | Needs a 12-output interface. |

Only 5.1.2 has numbers measured in a real room. Every other preset starts neutral and gets its delays and trims from
autocal.

## What is configurable, and what is not

Configurable through the layout file: which speakers exist; which interface port each is on; the interface's sink name
and port names; which speakers send their bass to the sub, and whether the amplifier already
does that; the positions drawn in the plan view.

Followed from the layout by the code: the CamillaDSP channel count and mixers (`set-eq.py`), the router's port lists
and sink name (`theater-route`), the channels autocal plays, measures, aligns and reports, the plan view and meters on
the status page and the mpv panel, and which upmixers are offered.

Not configurable (by design or for now):

- **One sub, at most.** No dual-sub or distributed-bass logic.
- **Bass EQ is one shared filter set** for every speaker with `bass: full` plus the sub. It was built for a
  shared-sub system. For separate full-range speakers it is a compromise, not a per-speaker fit.
- **The height speakers' tone match needs exactly two height speakers.** With another number their delays and levels
  are still aligned, and the run says the tone was not fitted.
- **The upmixers target exactly 5.1.2.** They are offered only when the layout has FL FR FC LFE SL SR and exactly two
  height speakers (so 5.1.2 and 7.1.2; on 7.1.2 the rear pair stays silent). With any other layout they are not offered
  and the router and `set-eq.py` say why. There is no stereo-to-5.1, 5.1-to-7.1 or 4-height upmixer yet.
- **The player decides its own port names.** The router links `mpv:output_<port name>` to the matching CamillaDSP
  input, so the player has to expose ports named like `output.port_names` (the author's wrapper asks mpv for a 7.1
  map). Other players and other channel counts are not handled.
- **The numbers in `room_defaults: author`** (delays, trims, ceiling tone filters, the `drone2` bass set) are the
  author's room. Nobody else should start from them.
- **The microphone is chosen by `MIC`**, not by the file's `microphone.device`, which is validated and kept but not
  read by autocal yet.
- No per-speaker crossover frequencies, no per-speaker distance entry, no room correction beyond what autocal does
  today.

## Migration

1. No file: nothing changes. The built-in layout is the 5.1.2 preset.
2. `roomtone-layout --init 5.1.2` (or the Layout page, "5.1.2") writes the same layout to
   `~/.config/roomtone/layout.yml`. Behaviour stays identical; golden tests compare the generated CamillaDSP configs,
   the router's links, the autocal stimulus order and the proposals before and after.
3. Anything else is a deliberate change: pick another preset or edit channels, save, and restart what the page tells
   you to restart (CamillaDSP profile reload, the router, the control service; autocal reads the file at the start of
   each run).
4. `results.json` gains a `layout` field and its `version` goes from 1 to 2. Version-1 files (every run made before
   this) are still read and are treated as 5.1.2. `room.json` keeps version 1; its keys are the channel names of the
   active layout.
5. Rolling back: delete or rename `layout.yml`, or restore one of the ten automatic backups
   (`layout.yml.bak-<time>`).

## Safety

Unchanged: the -20 dBFS autocal output cap, the abort conditions, the sub-distortion stop, the 60-second trial with
automatic rollback. The Layout page can play a short tone on one output port to identify a speaker. It is capped at
-40 dBFS peak, 2 seconds, one channel only, with 50 ms fades, goes through the running CamillaDSP like autocal's
sweeps, and is refused while an autocal run or trial is in progress. The page is served on 127.0.0.1 only, with the
same Host and Origin checks, the same write token on every POST and the same fixed action table as the rest of the
control service; there is no shell and no free-form option anywhere in it. Saving and Identify each ask for a
confirmation first. See [Safety and security](user/safety.md).

## Honest limits

Written with an AI assistant; checked against simulated rooms and REW exports; used and checked by the author in his
own room (one room, one author). No external or second-person validation yet. Most of the checking so far was done by
the author himself.

- **The 5.1.2 layout is the only one that has ever run on real hardware.** Every other preset and every edited layout
  has been exercised in unit tests and in the simulated room only: the generated CamillaDSP configs are checked for
  structure and, where `camilladsp -c` is available, syntax; the simulated autocal runs per preset check that the
  pipeline completes, orders channels correctly and produces proposals for every speaker. Whether the sound is right on
  a real 7.1.4 system is untested.
- The simulated room's geometry for non-author layouts comes from the azimuth and elevation in the file, with the
  author's room dimensions. It shows the code works for N speakers; it says nothing about your room.
- The identify tone, the interface detection (`pw-link`, `pactl`) and the player port names are tested against fake
  command output, not against live PipeWire on other hardware.
- The identify tone is played through the running CamillaDSP, like autocal's stimulus. If you change the number of
  output ports, rebuild and reload the CamillaDSP config (`set-eq.py` or `eq on`) before using Identify; until then it
  fails with an error instead of playing. Interface detection asks `pw-link -i` first and `pactl list sinks` only when
  `pw-link` lists no playback ports.
- The Layout page's browser code was exercised in headless Chromium against the real service for the author's layout
  and a few presets; it has not been tried on other browsers or screen sizes beyond that.
- Stereo and 5.1 upmixes work only when the layout is 5.1.2 or 7.1.2 (see above); on every other layout the adaptive
  engine is switched off by design, not by a bug.
- Nobody but the author has repeated any of this.
