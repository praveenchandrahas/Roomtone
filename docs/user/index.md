# Using Roomtone

Roomtone has three parts that you use in different ways:

- **autocal**, a command (and a page in the browser) that measures the room through your speakers and proposes a
  correction. You run it now and then: after moving a speaker, changing the room, or to check how things stand.
- **theater-ctld**, a small program that runs all the time in the background and serves the **control page** at
  <http://127.0.0.1:8765/>. It shows what the rig is doing, offers its switches, and lets you start and apply autocal
  runs from the browser. It listens on this computer only.
- **The mpv panel**, the same status and switches inside the player, on the screen, opened with a key.

Beside these are the **test kits**: scripts for one question each (how low does the sub go, how clear is dialogue, do
the reflection panels work), and a logger of load and dropouts during a film.

Roomtone works on top of [linux-theater-dsp](https://github.com/praveenchandrahas/linux-theater-dsp), which holds
the router (`eq`, `theater-route`) and builds the CamillaDSP configuration (`set-eq.py`). Roomtone never changes the
audio path itself except through that router, or through `autocal apply` when you ask for it.

## Where to start

1. **[Install](../install.md)** it: the Debian package, or a checkout.
2. **Describe your speakers** if they are not the author's 5.1.2: [Speaker layouts](../layouts.md).
3. **[Your first calibration](first-calibration.md)**: a practice run with no sound, a check, a real measurement,
   reading the result, applying it with a trial.
4. Then read about what you want to do:

| I want to… | Read |
|---|---|
| measure the room and understand what autocal proposes and why | [Measuring and calibrating](autocal.md) |
| apply a proposal, keep it, or go back | [Measuring and calibrating: applying](autocal.md#applying-a-proposal-trial-keep-rollback) |
| use several microphone positions or several seats | [Measuring and calibrating: modes](autocal.md#one-position-five-positions-or-several-seats) |
| say which speakers I have and where they are wired | [Speaker layouts](../layouts.md) |
| see what is playing, switch EQ, profile mode, flavour or the upmix engine | [The control page and the mpv panel](control.md) |
| start, watch and apply a run from the browser | [The control page: Autocal page](control.md#the-autocal-page) |
| record the microphone by hand, test the sub, dialogue or reflections | [Recording, test kits and the load logger](kits.md) |
| find out why a film drops out or what the chain costs | [The load logger](kits.md#load-and-dropouts-during-a-film) |
| fix something that doesn't work | [Troubleshooting](troubleshooting.md) |
| look up a command or an option | [Commands](commands.md) |
| know what it writes and what it changes on the system | [Files it keeps and changes](files.md) |
| know what stops it from playing too loud, and who can press its buttons | [Safety and security](safety.md) |

## What you need

| | Required | Optional, for more |
|---|---|---|
| **Computer** | Linux with PipeWire, Python 3.10 or newer, numpy, scipy and PyYAML (Ubuntu 24.04 is what it runs on) | matplotlib for some kits' graphs |
| **Audio chain** | CamillaDSP and [linux-theater-dsp](https://github.com/praveenchandrahas/linux-theater-dsp)'s router and `set-eq.py` | CamillaDSP's websocket on 127.0.0.1:1234 (`-p 1234 -a 127.0.0.1`), for live numbers and levels |
| **Microphone** | A measurement microphone on its own capture device, for autocal and the kits | Its calibration file (REW format) |
| **Player** | | mpv or [mpv-object-audio](https://github.com/praveenchandrahas/mpv-object-audio), for the on-screen panel |
| **The rest of the theatre** | | [Foyer](https://github.com/praveenchandrahas/foyer) reads the rig's status and levels from theater-ctld |

The control page and the mpv panel need only the router. autocal also needs the microphone. A simulated autocal run
needs neither: it plays nothing and is the safe way to learn the tool.

!!! warning "What has been checked"
    One room, one author, a 5.1.2 system. The measuring code's pass and fail thresholds are reasoned guesses, not
    calibrated. Read the README's
    [What Roomtone is not (yet)](https://github.com/praveenchandrahas/Roomtone#what-roomtone-is-not-yet) before relying
    on a result.
