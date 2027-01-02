# Files it keeps and changes

Roomtone reads your audio setup, writes its own results, and changes the live audio configuration in exactly two
places, and only when you apply a run, when its trial ends without `keep`, or when you roll back. Nothing it makes
leaves this computer: it opens no connection beyond 127.0.0.1, and `report.html` fetches nothing.

## What it changes on the system

| What | Changed by | How to undo |
|---|---|---|
| `~/.config/camilladsp/config.yml` and `~/.config/camilladsp/room.json` (the live CamillaDSP configuration and room settings) | `autocal apply` (and the Autocal page's **Apply**); put back by the trial's end or `autocal rollback` | `autocal rollback`, at any time |
| CamillaDSP itself | restarted by `apply` and `rollback` (`systemctl --user restart camilladsp.service`), then relinked with linux-theater-dsp's `set-eq.py` | |
| The router's state (EQ, mode, flavour, engine) | the control page's switches and the mpv panel, by running `eq` | press the switch back |
| The microphone's capture level and mute | `scripts/autocal` before commands that record | a PipeWire setting; set it back in your sound settings |
| `~/.config/roomtone/layout.yml` | `roomtone-layout --init` or `--detect --write`, the Layout page's **Save** | restore a `layout.yml.bak-<time>` (the newest 10 are kept), or delete the file for the built-in 5.1.2 |

## What it keeps

| What | Where |
|---|---|
| Runs | the runs folder: `~/.local/share/roomtone/runs` (package), `runs/` in the checkout, or `--runs-dir` |
| Backups made by `apply`, one folder each (`config.yml`, `room.json`, `meta.json`), and the trial's state (`trial.json`) | `~/.local/share/autocal/backups/` (`AUTOCAL_BACKUP_DIR`). Never pruned: delete old ones yourself, but keep the newest, which `rollback` uses |
| theater-ctld's write token (`ctl-token`, readable only by you) and the Layout page's last draft (`layout-draft.yml`) | `~/.local/state/theater/` |
| The console output of the last run started from the Autocal page | `.ctld-run.log` in the runs folder |
| Load logs | `~/resource-log/<time>-<label>/` |
| Hand recordings | `./recordings/` where you ran `scripts/rec.sh` |

### Inside a run folder

Each run is a folder named for the time it started, `YYYYMMDD-HHMMSS`:

| File | Holds |
|---|---|
| `run.json` | How the run was started: mode, simulated or not, target, the room settings it started from, the layout |
| `status.json` | Where it is now: state, step, progress, the microphone's meter, a question waiting for you, the error if it stopped |
| `control/` | Empty files that answer it: `continue-<question>` and `abort` |
| `results.json` | The result: verdict, summary, warnings, the per-speaker table, curves, the bass and height fits |
| `room.proposed.json`, `config.proposed.yml` | The proposal, as room settings and as a whole CamillaDSP configuration |
| `report.html` | The report, one self-contained page |
| `details.json` | Everything else measured along the way (positions, signal-to-noise, clock drift, the fit's notes) |
| `raw/pos<N>.wav` | The microphone's recording of each position (real runs only; the README's five-position run had 95 MB of them) |
| `check.json` | The result of `autocal check` |
| `sim.json` | The simulated room's settings, for a simulated run |
| `stop-last2s.wav`, `stop.json` | The last 2 s of the microphone and the reason, after a distortion stop |
| `kept` | The time the run's proposal was kept |

The formats are on [Run folders and file formats](../dev/formats.md).

## What the installers add

| Installed by | Files |
|---|---|
| The package | under `/usr` only (see [Install](../install.md#package-install)) |
| `roomtone-setup install` | enables `theater-ctld.service` for your user; with `--overlay`, `scripts/theater_status.lua` in `~/.config/mpv` and `~/.config/mpv-object-audio`; with `--bindings`, two lines at the end of their `input.conf` |
| `gui/install-ctld.sh` | `~/.local/bin/theater-ctld`, `~/.local/share/theater-ctld/` (the pages), `~/.config/systemd/user/theater-ctld.service` |
| `overlay/install-theater-status.sh` | as `--overlay` and `--bindings` above |

Removing them (`roomtone-setup uninstall`, `gui/install-ctld.sh remove`, `overlay/install-theater-status.sh remove`)
leaves the runs, the backups, the layout file and the token.
