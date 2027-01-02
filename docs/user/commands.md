# Commands

With the package the commands are on your `PATH`. From a checkout, run autocal as `scripts/autocal …` or
`python3 -m autocal …` from the checkout's folder, and the rest by their path.

## autocal

```
autocal [--layout FILE] COMMAND [options]
```

`--layout FILE` uses another layout file for this command (default `$ROOMTONE_LAYOUT`, else
`~/.config/roomtone/layout.yml`, else the built-in 5.1.2). A bad file stops the command with `layout error: …`.

| Command | Does | Plays sound |
|---|---|---|
| `run` | Measure and propose (see [Measuring and calibrating](autocal.md)) | yes (not with `--simulate` or `--dry`) |
| `check` | Preflight, noise floor, level ramp and channel check only | yes, quietly |
| `mic` | A live meter of the microphone; `--spectrum` prints the noise per octave band and the strongest narrow tone instead. `--seconds N` (default 20) | no |
| `report RUN` | Write the run's `report.html` again | no |
| `apply RUN` | Install the run's proposal with a backup and a trial | no (it restarts CamillaDSP) |
| `keep` | Keep the applied proposal (during its trial) | no |
| `rollback` | Restore the latest backup, now | no |
| `verify RUN` | Measure again through the applied profile and grade it; `--simulate` for the simulated room | yes |
| `identify SPEAKER` | A 2-second tone at most -40 dBFS on that one speaker; `--dry` checks and plays nothing | yes, quietly |

`RUN` is a run's id (its folder name, such as `20261028-151158`), `latest` (the newest run with a result), or a path to
a run folder.

Exit codes: `0` done; `1` the run was not found, or `mic` or `identify` could not reach PipeWire or CamillaDSP; `2`
refused or bad arguments (a FAIL apply, a layout error, a run with no report); `3` a run that stopped, or a `verify`
that graded FAIL; `4` the level cap refused a signal.

### Options of `run` and `check`

| Option | Default | Does |
|---|---|---|
| `--mode MODE` | `single` | `single` (one position), `five` (five positions) or `seats` (several seats; needs `--seat`) |
| `--seat NAME=WEIGHT[@X,Y]` | | A seat and how much it counts; repeat for each seat (implies `--mode seats`). The first is the reference. `@X,Y` (cm right, forward) is for the simulated room only |
| `--simulate` | | The simulated room: no sound, no hardware |
| `--dry` | | Print the plan (levels, timeline, positions) and play nothing |
| `--runs-dir DIR` | `$AUTOCAL_RUNS_DIR`, else `./runs` | Where runs are kept (the package sets `~/.local/share/roomtone/runs`) |
| `--target NAME` | `owner_hump` on the author's layout, `house` on any other | The [bass target](autocal.md#bass-targets): `owner_hump`, `house` or `flat` |
| `--hump-db DB` | 20 | The height of `owner_hump`'s rise |
| `--allow-boost` | off | Allow bass boosts of up to +3 dB (Q at most 2) |
| `--noise-ref SECONDS` | 20 | Silence recorded before and after each position, as the noise reference for the 40 Hz check (`0` judges it from the sweep itself) |
| `--lfe-from HZ` | 35 | Where the sub's sweep starts (25 to 60) |
| `--sweep-s S`, `--tail-s S` | 7, 2 | Length of each sweep, and the silence after it |
| `--auto-continue` | | Answer the "move the microphone" prompts by itself (simulation and tests) |
| `--prompt-timeout S` | none | Stop if a prompt is not answered within S seconds |
| `--seed N`, `--scenario NAME`, `--speed X` | 0, `default`, 0 | Simulated room only: its random seed; `default`, `clean`, `flipped`, `dead`, `null` or `noisy`; virtual seconds per real second (0 = as fast as possible) |

`report`, `apply` and `verify` also take `--runs-dir`. `apply` takes `--trial-seconds N` (default 60), `--wait` (stay
until the trial is kept or reverted) and `--force` (apply a FAIL run).

## `scripts/autocal`: the microphone-ready wrapper

The packaged `autocal` command is this wrapper. It runs `python3 -m autocal` with your arguments, after making the
microphone ready for the commands that record (`check`, `mic`, `run`, `verify`; not with `--simulate` or `--dry`):

1. it sets `MIC` to the author's USB adapter unless you set `MIC` yourself, and stops if no capture device has that
   name, listing the ones there are;
2. it sets that device's capture level to `AUTOCAL_MIC_GAIN` (default `60%`, the level autocal was tuned at; `-18dB`
   style works too) and unmutes it. `AUTOCAL_MIC_GAIN=keep` leaves the level alone and only unmutes.

`AUTOCAL_PYTHON` chooses the Python (default `python3`). It changes only that one microphone's capture level, a
PipeWire setting, and nothing that lasts.

## roomtone-setup

```
roomtone-setup [--dry-run] install [--overlay] [--bindings]
roomtone-setup [--dry-run] uninstall
roomtone-setup check
```

Package only. See [Install](../install.md#package-install) for what each does.

## theater-ctld

```
theater-ctld                  serve http://127.0.0.1:8765 (THEATER_CTL_PORT to change)
theater-ctld --print-token    print the write token and exit (makes one if there is none)
```

Normally run by its user service (`theater-ctld.service`). Its settings are environment variables: see
[Settings](settings.md#theater-ctld). Other programs talk to it over HTTP: see the [HTTP API](../dev/theater-ctld-api.md).

## roomtone-layout

```
roomtone-layout [--file FILE] [--show | --validate | --presets | --init PRESET | --detect [--device SINK] [--write]]
```

Installed by linux-theater-dsp; `python3 autocal/layout.py` in a Roomtone checkout is the same program. Nothing here
plays sound.

| Option | Does |
|---|---|
| `--show` (default) | Print the active layout |
| `--validate` | Check the file and say what is wrong, and which upmixers fit |
| `--presets` | List the presets |
| `--init PRESET` | Write a preset to the layout file (an existing file is backed up first) |
| `--detect` | Read the interface's output ports from PipeWire and propose a preset; writes nothing unless `--write` |
| `--device SINK` | With `--detect`: which sink, when there are several |
| `--file FILE` | Another layout file (default `$ROOMTONE_LAYOUT`, else `~/.config/roomtone/layout.yml`) |

## autocal-web

autocal's own results page, a separate and older server than theater-ctld (installed by pipx as `autocal-web`;
`python3 -m autocal.web` in a checkout).

```
autocal-web [--runs-dir DIR] [--port 8765] [--bind ADDR] [--mock]
```

| Option | Default | Does |
|---|---|---|
| `--runs-dir DIR` | `./runs` | The runs to show |
| `--port N` | 8765 | **The same port as theater-ctld**: choose another if that runs here |
| `--bind ADDR` | 127.0.0.1 | Anything else exposes the page to the network, and it has no login: it warns |
| `--mock` | | Made-up runs and a stand-in for autocal, for developing the page |

It can start single and five-position runs (simulated unless asked otherwise), press Continue and Stop, and apply,
keep or roll back. It has no token: it checks that the `Host` and `Origin` headers name this computer, and applying
needs `{"confirm": "APPLY"}` in the request. Prefer theater-ctld's Autocal page
where you have it.

## The installers in a checkout

| Command | Does |
|---|---|
| `bash gui/install-ctld.sh` | Install or update theater-ctld as a user service, pointed at this checkout |
| `bash gui/install-ctld.sh remove` | Stop and remove it (the token file stays) |
| `bash overlay/install-theater-status.sh` | Copy the mpv panel into `~/.config/mpv` and `~/.config/mpv-object-audio`, whichever exist |
| `bash overlay/install-theater-status.sh --bindings` | The same, and add `c script-binding theater_status/control` to each `input.conf`, once |
| `bash overlay/install-theater-status.sh remove` | Take the panel out again, with the lines it added |

## Recording and logging

`scripts/rec.sh` (record the microphone), `scripts/resource-log` (load and dropouts during a film) and the test kits
are on [Recording, test kits and the load logger](kits.md).
