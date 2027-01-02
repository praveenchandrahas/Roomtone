# Settings and environment

Roomtone has no settings file of its own, apart from the [speaker layout](../layouts.md). Everything else is an
environment variable, with a default that suits the package. Most are there so tests and simulated runs never touch
the real system.

## autocal

| Variable | Default | Means |
|---|---|---|
| `MIC` | none (the wrapper sets the author's USB adapter) | The PipeWire capture device of the measurement microphone (`scripts/rec.sh list`). |
| `MIC_CAL` | the first `*.txt` in a checkout's `data/mic/` | The microphone's calibration file, or `none`. |
| `AUTOCAL_MIC_GAIN` | `60%` | Capture level `scripts/autocal` sets before recording (`-18dB` style works); `keep` leaves it. |
| `AUTOCAL_MIC_CHANNEL` | `0` | Which channel of the recording is the microphone. |
| `AUTOCAL_PYTHON` | `python3` | The Python `scripts/autocal` runs. |
| `ROOMTONE_LAYOUT` | `~/.config/roomtone/layout.yml` | The layout file (autocal's `--layout` overrides it). |
| `AUTOCAL_RUNS_DIR` | `./runs` (package: `~/.local/share/roomtone/runs`) | Where runs are kept (`--runs-dir` overrides it). |
| `SET_EQ` | `../linux-theater-dsp/scripts/set-eq.py` beside the checkout (package: `/usr/lib/linux-theater-dsp/set-eq.py`) | linux-theater-dsp's `set-eq.py`, which builds the proposed configuration and relinks CamillaDSP after apply restarts it. |
| `AUTOCAL_CONFIG` | `~/.config/camilladsp/config.yml` | The live CamillaDSP configuration. **If set**, `apply` works by plain file copy and does not restart CamillaDSP unless `AUTOCAL_RESTART_CMD` is set (used by tests). |
| `AUTOCAL_RESTART_CMD` | none | With `AUTOCAL_CONFIG`: a command to run after a copy. |
| `AUTOCAL_ROOM` | `~/.config/camilladsp/room.json` | The live room settings (delays, trims, filters). |
| `AUTOCAL_BACKUP_DIR` | `~/.local/share/autocal/backups` | Backups and the trial's state (`trial.json`). |
| `AUTOCAL_PLAY_METHOD` | `link` | How the test signal reaches CamillaDSP: `link` (a stream whose ports are linked to CamillaDSP's inputs one by one, as `scripts/play-through-camilla.sh` does) or `target` (PipeWire's own routing to `AUTOCAL_PLAY_TARGET`). |
| `AUTOCAL_PLAY_TARGET` | `camilladsp-capture` | The PipeWire node the test signal goes into. |

`apply` refuses a simulated run unless `AUTOCAL_CONFIG` is set (which is how the tests apply one to a scratch file).

## theater-ctld

The service unit sets the first of these; the rest are for development and tests.

| Variable | Default | Means |
|---|---|---|
| `THEATER_AUTOCAL_RUNS` | package unit: `~/.local/share/roomtone/runs`; `gui/install-ctld.sh`: the checkout's `runs/` | The runs folder the Autocal page shows and writes to. Unset, it tries a few usual checkout places. |
| `THEATER_AUTOCAL_REPO` | package unit: `/usr/lib/roomtone`; installer: the checkout | The folder holding the `autocal` package it runs. Unset, the folder above the runs folder. |
| `THEATER_CTL_PORT` | `8765` | The port. It always listens on 127.0.0.1 only. |
| `THEATER_EQ` | `eq` on the `PATH`, else `~/.local/bin/eq` | The router command. |
| `THEATER_STATE_DIR` | `~/.local/state/theater` | Where the write token (`ctl-token`) and the Layout page's draft are kept. |
| `THEATER_CAMILLA_WS` | `127.0.0.1:1234` | CamillaDSP's websocket. |
| `THEATER_WEB_DIR` | `../web` beside the program (the package), else `~/.local/share/theater-ctld` (the installer) | The three pages. |
| `THEATER_LAYOUT_PY` | found beside autocal | The layout loader it uses. |
| `AUTOCAL_BACKUP_DIR` | as above | Where it reads whether a trial is running. |

The packaged unit also sets `AUTOCAL_RUNS_DIR`, `SET_EQ` and `PYTHONDONTWRITEBYTECODE=1` for the autocal it starts,
and `KillMode=process`, so restarting the service does not stop a measurement or a trial's timer.

## The mpv panel

In `script-opts/theater_status.conf` in the player's configuration folder:

| Option | Default | Means |
|---|---|---|
| `eq` | `~/.local/bin/eq` if it exists, else `eq` | The router command the panel runs. |
| `ctl_url` | `http://127.0.0.1:8765` | theater-ctld, for CamillaDSP's live numbers. |
| `refresh` | `1.5` | Seconds between status reads while the panel is open. |
| `font_size` | `26` | Text size. |

## The load logger

`scripts/resource-log` reads mpv's IPC socket at `THEATER_MPV_SOCK` (set by the player wrappers; else
`$XDG_RUNTIME_DIR/theater-mpv.sock`) and CamillaDSP's websocket at `THEATER_CAMILLA_WS`.
