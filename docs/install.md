# Install

Roomtone needs [linux-theater-dsp](https://github.com/praveenchandrahas/linux-theater-dsp) first: its router
(`eq`) is what the control page switches, and its `set-eq.py` is what turns a proposal into a CamillaDSP
configuration. Install that one, then Roomtone in one of the three ways below.

Releases are **pre-releases**: the author has installed them on his own rig laptop (owner's report, 2026-12-21; which
packages and versions was not recorded), and CI installs and removes them in a clean Ubuntu 24.04 container. Nobody
has tried them on another machine.

## Package install

Download `roomtone_<version>_all.deb` and `SHA256SUMS` from one release on the
[releases page](https://github.com/praveenchandrahas/Roomtone/releases), then:

```bash
sha256sum -c --ignore-missing SHA256SUMS
sudo apt install ./roomtone_*_all.deb
roomtone-setup --dry-run install      # prints what it would do, changes nothing
roomtone-setup install                # add --overlay for the mpv panel, --bindings for its key too
```

The package puts files under `/usr` only. Installing or removing it does not enable or start a service, does not write
into any home folder, and does not touch CamillaDSP or PipeWire configuration. `roomtone-setup`, run as yourself, does
the per-user part:

| `roomtone-setup …` | Does |
|---|---|
| `install` | Enables and starts `theater-ctld.service` for your user: the control page at <http://127.0.0.1:8765/>. |
| `install --overlay` | Also copies the mpv panel into `~/.config/mpv` and `~/.config/mpv-object-audio`, whichever exist. |
| `install --bindings` | Also adds the panel's key, ++c++, to `input.conf` in those folders, once. |
| `uninstall` | Stops and disables the page, and takes the mpv panel out again. Your runs and the page's token stay. |
| `check` | Reports only: is the service enabled and running, is `eq` there, and are there hand-installed copies that would hide the packaged ones. |
| `--dry-run` (`-n`) | With `install` or `uninstall`: prints each step as `would run: …` and changes nothing. |

It refuses to run as root (except `check` and dry runs).

What the package installs:

| Where | What |
|---|---|
| `/usr/bin/autocal` | autocal. It runs the microphone-preparing wrapper (`scripts/autocal`, see [Commands](user/commands.md#scriptsautocal-the-microphone-ready-wrapper)) and keeps runs in `~/.local/share/roomtone/runs` |
| `/usr/bin/theater-ctld` | the status and control daemon |
| `/usr/bin/roomtone-setup` | the per-user setup above |
| `/usr/lib/roomtone/` | autocal, the test kits (`tools/`), the measurement scripts (`scripts/`), the web pages, the mpv panel |
| `/usr/lib/systemd/user/theater-ctld.service` | the user service (not enabled by the package) |
| `/usr/share/doc/roomtone/` | the measurement method, the layouts guide, autocal's README, and under `examples/` the author's microphone calibration file |
| `man autocal`, `man theater-ctld`, `man roomtone-setup` | short manual pages |

It depends on `python3`, `python3-yaml`, `python3-numpy`, `python3-scipy`, `linux-theater-dsp (>= 0.1.0)`,
`pipewire-bin`, `pulseaudio-utils` and `systemd`; it recommends `python3-matplotlib` and `mpv`, and suggests
`python3-lupa` (only the panel's tests use it).

!!! note "The Autocal page needs its runs folder"
    The packaged service looks for runs in `~/.local/share/roomtone/runs`, which exists only once something has been
    written there. Until then the Autocal page says *no autocal runs folder found*. Run `autocal run --simulate` once
    (it plays nothing), or `mkdir -p ~/.local/share/roomtone/runs`.

The other repositories' packages and the one-command installer for the whole theatre are in the main repository's
[packaging notes](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/blob/main/docs/packaging.md).

## From a checkout

Clone it next to linux-theater-dsp, so autocal finds `set-eq.py` at `../linux-theater-dsp/scripts/set-eq.py` (or set
`SET_EQ` to its path):

```bash
git clone https://github.com/praveenchandrahas/Roomtone.git roomtone
cd roomtone
bash gui/install-ctld.sh                       # the control page, as a user service
bash overlay/install-theater-status.sh --bindings   # the mpv panel and its key (optional)
```

`gui/install-ctld.sh` needs the router's `eq status --json` (linux-theater-dsp's `scripts/install-autoroute.sh`
installs it) and stops with a message if it is missing. It copies `theater-ctld` to `~/.local/bin`, the three pages to
`~/.local/share/theater-ctld/`, and a unit to `~/.config/systemd/user/` that points the Autocal page at this checkout's
`runs/` folder. Then it enables and starts the service and prints whether it is listening. Run it again to update;
`bash gui/install-ctld.sh remove` takes it out (the token file stays).

Run autocal from the checkout as `scripts/autocal …` (with the microphone made ready) or `python3 -m autocal …`. Runs
go to `./runs`. Update with `git pull`, then run `gui/install-ctld.sh` again.

The page starts with your desktop session. If this computer does not log in to the desktop by itself and you want the
page at boot, run `loginctl enable-linger $USER` once (the installer says so when it applies).

## Just the calibration tool

Without the package, pipx gives the `autocal` and `autocal-web` commands (the project is not on PyPI):

```bash
pipx install git+https://github.com/praveenchandrahas/Roomtone
```

This has no control page, no service and no mpv panel. Two things to know:

- Set `SET_EQ=/path/to/linux-theater-dsp/scripts/set-eq.py`. Without it a run still measures, but cannot build the
  CamillaDSP configuration for its proposal, says so in a warning, and there is nothing to apply.
- `autocal-web`, autocal's own results page, also defaults to port 8765. If theater-ctld runs on this computer, start it
  with another port: `autocal-web --port 8766`. See [Commands](user/commands.md#autocal-web).

## What was checked before this release

Written with an AI assistant; checked against simulated rooms and REW exports; used and checked by the author in his
own room (one room, one author). No external or second-person validation yet. The packages are unsigned; each release
has `SHA256SUMS` and a build-provenance attestation (see [Packaging and releases](dev/releasing.md#check-a-release)).
CI installs and removes them in a clean Ubuntu 24.04 container; that shows the package installs cleanly, not that it
measures correctly.

## Adapting it to your system

- **Your microphone.** The calibration file in `data/mic/` belongs to **one** microphone (the author's Dayton
  iMM-6S). Use your own with `MIC_CAL=/path/to/your-mic.txt`, or `MIC_CAL=none` to switch it off. From a checkout you
  can also replace the file in `data/mic/`. The package does not place that folder where the analysers look, so with
  the package set `MIC_CAL`, or the analysers print `mic calibration: NOT applied`.
- **Your microphone's capture device.** `scripts/autocal` defaults to the author's USB adapter. Set `MIC` to yours
  (`scripts/rec.sh list` shows the names).
- **Your speakers.** Without a layout file everything assumes the author's 5.1.2. Write one: see
  [Speaker layouts](layouts.md).

!!! danger "Safety"
    The sweeps and tone tests play loud, sustained low frequencies: start low, keep the sub away from your ears;
    high-level tones can damage drivers.

## Remove it

```bash
roomtone-setup uninstall       # package: stop the page, take the panel out
sudo apt remove roomtone
bash gui/install-ctld.sh remove && bash overlay/install-theater-status.sh remove   # checkout
```

Your runs (`~/.local/share/roomtone/runs`, or `runs/` in the checkout), autocal's backups
(`~/.local/share/autocal/backups`), the layout file and the page's token are left. See
[Files it keeps and changes](user/files.md) for each.

Next: [Your first calibration](user/first-calibration.md).
