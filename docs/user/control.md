# The control page and the mpv panel

**theater-ctld** serves three pages at <http://127.0.0.1:8765/>, on this computer only: the **control page**
(`/`), the **Autocal page** (`/autocal`) and the **Layout page** (`/layout`). The control page's header links the
Autocal page, and the other two link back. Each has a **theme** button that cycles Auto (follow the computer), Light and Dark; the choice is kept in that browser.

theater-ctld is a thin layer. It reads the router's status (`eq status --json`) and CamillaDSP's read-only numbers,
and when you press a switch it runs the router's own `eq` command. The router stays the only thing that changes the
audio path: if theater-ctld stops, the sound is not affected.

## The control page

![The control page, dark theme, with simulated status and levels](../img/control-dark.png)

*Screenshot with simulated status and levels: the numbers and the "now playing" text are made up. There is a
[light version](../img/control-light.png) too.*

| Part | Shows |
|---|---|
| **The pills** at the top | Connected or not, the router's verdict on what is playing, EQ on or off, the current profile (and whether it is pinned). |
| **Sound field** | The level of each output, about 20 times a second, in a 3D drawing of a schematic room, with meters underneath. Drag to turn it; **3D**, **Top** and **Side** jump to a view; double-click resets. |
| **Now playing** | What the router sees playing, and how it is routed. |
| **Controls** | The switches below. |
| **Profile and engine**, **CamillaDSP** | The profile, the upmix engine, and CamillaDSP's state, sample rate, load, buffer, clipped samples, and the "buffer empty" warnings of the last 60 s (counted only while something plays: CamillaDSP logs them all the time when idle). |

The sound field is the signal **after EQ**, as it leaves CamillaDSP for the amplifiers: not the sound pressure at
your seat and not the position of objects in the mix. The "loudest" speaker and the glow's centre are weighted by
level. Speaker positions come from the layout file's angles, with heights fixed by the kind of speaker, so the room is
a sketch, not a measurement. The levels and CamillaDSP numbers need CamillaDSP's websocket on 127.0.0.1:1234 (its unit
started with `-p 1234 -a 127.0.0.1`); without it the page says so and shows the rest.

### The switches

| Switch | Values | Runs |
|---|---|---|
| **EQ** | on, off | `eq on`, `eq off` |
| **Profile mode** | auto, film, stereo, bed | `eq mode …` |
| **Stereo upmix flavour** | voice, balanced, wide | `eq flavour stereo …` |
| **5.1 upmix flavour** | subtle, balanced, wide | `eq flavour bed …` |
| **Adaptive engine** | on, off | `eq engine …` |

What each mode and flavour does is linux-theater-dsp's
[usage](https://praveenchandrahas.github.io/linux-theater-dsp/usage/) to explain.

**While a film is playing**, some switches ask first:

- **EQ off** asks, because EQ off is louder than EQ on.
- **Profile mode, a flavour, the engine** ask, because a profile switch can cause about a second of silence.

"Playing" means the router reports mpv playing, or another application patched into the theatre. Nothing asks when no
film is on, and pressing the value that is already set does nothing and says *Already set*. One switch at a time: a
second press while the first is still running is refused. A desktop notification names each change, if
`notify-send` is installed.

## The Autocal page

![The Autocal page during a simulated run, waiting for the microphone to be moved](../img/autocal-page-dark.png)

*A real `autocal run --simulate` driven from the page (no sound played).*

From here you can do what [Your first calibration](first-calibration.md) does in a terminal:

- **New measurement**: **Check only**, **Single position**, **Five positions**; and, as practice with a simulated room
  and no sound, **Single** and **Five**. Before anything that plays sound, the page says what will be played (quiet
  chirps, then sweeps up to at most -20 dBFS; about 5 minutes for one position, about 25 for five) and asks.
- **Run**: step, progress, position, the microphone's meter and the room's noise floor, live. When the run asks you to
  move the microphone, **Continue** answers it. **Stop the run** stops it at any time.
- **Console output** of a run started here.
- **Result** of any run: verdict, summary, warnings and the per-speaker table.
- **Apply**: first shows exactly what will change (each speaker's delay and trim, added bass filters, the height
  speakers' tone, from the run's starting room to its proposal), the verdict and warnings, and that a timed trial starts
  with a backup made first. A **FAIL** run needs a second, separate "apply anyway" confirmation, the same as
  `autocal apply --force`. Simulated runs cannot be applied.
- **Trial of an applied profile**: **Keep it** or **Roll back now** (which asks first), with the time left.

![The apply confirmation: verdict, what changes, warnings, and the timed trial](../img/autocal-apply-dialog.png)

*A generated result from `autocal/web/mock.py`: the numbers are made up.*

The page runs the same `autocal` commands you would type, from a fixed list: it cannot change the -20 dBFS cap or the
safety monitor, which live inside autocal. One run at a time, including one started in a terminal; and no new run
while a trial is pending. **Stop** works like ++ctrl+c++ in a terminal; for a run the page started it also sends the
process a stop signal after 3 s and ends it after 8 s if it is still going.

Restarting theater-ctld does not stop a running measurement or the trial's timer: they are not killed with the
service.

The page reads runs from the runs folder the service was given (`~/.local/share/roomtone/runs` with the package, the
checkout's `runs/` with `gui/install-ctld.sh`), the newest 30. It starts only one-position and five-position runs;
multi-seat runs are started from the terminal.

## The Layout page

Choose a preset or edit the speakers, put each on an output port, play a quiet tone on one speaker with **Identify**
(at most -40 dBFS, 2 seconds, that speaker only), see the plan view, and **Save** (with a backup of the old file).
Saving and Identify each ask first, and both are refused while an autocal run or trial is in progress. The page
restarts nothing: after saving it tells you what to restart. See [Speaker layouts](../layouts.md).

## The mpv panel

The same status and switches, drawn on the player's picture, so you can change them from the sofa.

| Key | Does |
|---|---|
| ++c++ | Open or close the panel (after `roomtone-setup install --bindings`, or `overlay/install-theater-status.sh --bindings`) |
| ++up++ / ++down++ | Choose a row |
| ++enter++, ++right++ or a click | Step the row to its next value |
| ++left++ | Step to the previous value |
| ++esc++ | Close |

The panel shows the status first (source, route, profile, engine, CamillaDSP's load, clipping and dropouts), then one
row per switch with its current value. It re-reads the status after a change, so a row shows what the router reports,
not what was asked. Because a film is playing whenever the panel is open, changes that cause a second of silence or
make the sound louder always ask for a second press.

The panel reads the status from theater-ctld (`/v1/status`, with `curl`) and, if that does not answer within a
second, from `eq status --json` itself, without CamillaDSP's live numbers. Changes it makes by running `eq` itself, not
through theater-ctld. If your
`input.conf` already binds ++c++, the installer says so; the line it adds comes later and wins. Its options are in
[Settings](settings.md#the-mpv-panel).
