---
hide:
  - navigation
---

# Roomtone

**Measure a Linux home theatre, and calibrate it in a closed loop.** Roomtone plays test sweeps through your live audio
chain, records them with a measurement microphone, works out what is wrong with each speaker, and proposes
corrections. Only when you say so does it apply them to CamillaDSP, with a backup and a timed trial that undoes itself
unless you keep it. It also holds **theater-ctld**, the theatre's local status and control page.

*Roomtone* is a film term for a location's own ambient sound. The repository was called `theater-measurement` until
2026-10-26; GitHub redirects the old address.

![The Roomtone control page: a 3D view of the room with live per-speaker levels, now playing, and the controls (simulated data)](img/control-dark.png)

<div class="grid cards" markdown>

-   **Using Roomtone**

    ---

    Install it, describe your speakers, run a first measurement, read the verdict, and apply a correction with a
    timed trial. The control page, the mpv panel and the test kits.

    [Start here](user/index.md)

-   **Developing Roomtone**

    ---

    autocal (numpy and scipy), a standard-library daemon with a small HTTP API, one Lua script for mpv. How it fits
    together, the API other programs use, and how to test and release it.

    [For developers](dev/index.md)

</div>

## What it does

| | |
|---|---|
| **Measures through the real chain** | Sweeps go through the **current** CamillaDSP profile, one speaker at a time, at one or five microphone positions, or at several seats. Each burst is found by a matched filter, so a noisy room does not hide it. See [Measuring and calibrating](user/autocal.md). |
| **Checks before it plays loud** | A preflight, a noise floor, a level ramp and a channel check run before any real sweep. The test signal never goes above -20 dBFS, and a run stops on microphone clipping or sub distortion. See [Safety](user/safety.md). |
| **Proposes, never imposes** | New delays and trims, polarity warnings, cut-only bass filters towards a target below 250 Hz, a tone match for the height speakers. It writes a proposal and a report; nothing changes until you apply it. |
| **Applies with a safety net** | `autocal apply` backs up the live config, installs the proposal and starts a 60-second trial that reverts by itself unless you keep it. |
| **Shows the rig** | A page on 127.0.0.1:8765 with what is playing, the profile, CamillaDSP's load and live levels per speaker, and switches for the router. The same status and switches sit in a panel inside mpv. See [The control page](user/control.md). |
| **Serves its siblings** | [Foyer](https://github.com/praveenchandrahas/foyer) and the mpv panel read the rig's status and live levels from theater-ctld. See the [HTTP API](dev/theater-ctld-api.md). |

## Install

On Ubuntu 24.04, with [linux-theater-dsp](https://github.com/praveenchandrahas/linux-theater-dsp) installed first,
download `roomtone_<version>_all.deb` and `SHA256SUMS` from
[Releases](https://github.com/praveenchandrahas/Roomtone/releases), then:

```bash
sha256sum -c --ignore-missing SHA256SUMS
sudo apt install ./roomtone_*_all.deb
roomtone-setup --dry-run install     # see what it would do; then without --dry-run
```

Other ways (a checkout, or just the calibration tool with pipx) are on the [Install](install.md) page.

!!! warning "Experimental, one room, one author"
    Roomtone was written with an AI assistant, checked against simulated rooms and REW exports, and used in the
    author's own room (a 5.1.2 system). Nobody else has repeated its measurements. The only five-position run whose
    data is in the repository ended with the verdict **FAIL**, and there is no measurement taken after applying a
    correction. Every speaker layout other than the author's has run in simulation only. The README's
    [What Roomtone is not (yet)](https://github.com/praveenchandrahas/Roomtone#what-roomtone-is-not-yet) and
    [A real run](https://github.com/praveenchandrahas/Roomtone#a-real-run-what-the-five-position-measurement-showed)
    say exactly what has and has not been checked.

!!! danger "It plays loud, sustained low frequencies"
    Start with the volume low and keep your ears away from the subwoofer. High-level tones can damage drivers.

Part of the [Software-Defined Home Theatre](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre).
