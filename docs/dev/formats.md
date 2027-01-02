# Run folders and file formats

autocal, theater-ctld, `autocal-web` and the terminal talk to each other through files. A run folder is the contract:
the runner writes it, the pages read it, and a person or a page answers it by dropping empty files into its `control/`
folder. Every JSON file autocal writes is checked against a schema in `autocal/results.py` before it is kept, and
written to a temporary name and renamed, so a reader never sees half a file.

## The runs folder

`AUTOCAL_RUNS_DIR` or `--runs-dir` (default `./runs`; the package's launcher uses `~/.local/share/roomtone/runs`).
Each run is a folder named for its start time, `YYYYMMDD-HHMMSS` (local time; if that name is taken, the next
second's). Readers accept only names matching `^[0-9]{8}-[0-9]{6}$` that are real folders, not links. Also in the
runs folder: `.ctld-run.log` (the output of the last run theater-ctld started) and `.web-run.log` (the same for
`autocal-web`).

| File | Written | Holds |
|---|---|---|
| `run.json` | at the start | `id`, `created`, `mode` (`single`, `five`, `seats`), `simulated`, `target` (`name`, `hump_db`), `room_before` (the live room settings at the start, as `room.json`), `version`, `layout` |
| `status.json` | throughout | the live state (below) |
| `control/` | made at the start | the answers (below) |
| `check.json` | by `check` | what the check found |
| `results.json` | at the end | the result (below) |
| `room.proposed.json` | at the end | the proposal, as a `room.json` |
| `config.proposed.yml` | at the end, if `set-eq.py` was found | the proposal as a whole CamillaDSP configuration |
| `details.json` | at the end | positions, placement, clock drift, signal-to-noise per speaker, the fit's notes, the sweep level |
| `report.html` | at the end | the report |
| `raw/pos<N>.wav` | real runs | the microphone's recording of each position (24-bit) |
| `sim.json` | simulated runs | the simulated room's settings |
| `stop-last2s.wav`, `stop.json` | on a distortion stop | the last 2 s of the microphone (float32, 48 kHz), and `reason`, `t_s`, `dbc`, `f_hz`, `ignored_earlier` |
| `kept` | by `autocal keep` | the time it was kept |

### `status.json`

```json
{"id": "20261028-151158", "state": "waiting_user", "mode": "five", "position": 2, "positions_total": 5,
 "step": "move the mic (left 20 cm)", "progress": 0.29, "message": "Move the mic 20 cm LEFT of the centre position, then continue",
 "mic": {"peak_dbfs": -41.2, "rms_dbfs": -58.0, "noise_floor_dbfs": -62.5}, "level_dbfs": -30.0,
 "prompt": {"id": "move-2", "text": "…", "action": "continue"}, "simulated": false, "error": null, "updated": "…"}
```

`state` is one of `idle`, `preflight`, `ramp`, `channel_id`, `sweeping`, `waiting_user`, `analysing` (active), then
`done`, `aborted` or `error` (finished). `error` holds the reason a run stopped. `prompt` is set only while the run
waits for you. theater-ctld adds `age_s` (seconds since the file changed) and `stale` (an active state not updated for
60 s) when it serves it; `autocal-web` does the same with 10 s.

### `control/`

A page or a person answers a run by creating an **empty file**; the runner only checks whether it exists.

| File | Means | Who writes it |
|---|---|---|
| `continue-<prompt id>` | "the microphone is moved; go on" | **Continue** on a page; ++enter++ in the run's own terminal does the same without a file |
| `abort` | stop now | **Stop** on a page (++ctrl+c++ in the run's own terminal stops it directly, without a file) |

The runner polls at least every 0.25 s, and the safety monitor checks `abort` on every 50 ms block, so playback stops
within 250 ms. Prompt ids are short (`move-2`, `move-3-retry1`); theater-ctld accepts only
`[A-Za-z0-9_-]{1,40}` and only the id of the question being asked now.

## `results.json`

Version 2 (version 1, from before speaker layouts, has no `layout` and means the author's 5.1.2; it is still read).
The keys, all required:

| Key | Holds |
|---|---|
| `version`, `layout`, `id`, `created`, `mode`, `simulated`, `target` | as in `run.json`; `layout` has `name`, `preset`, `amp_bass_management`, `room_defaults`, `ports` and `channels` |
| `channels` | the channel names, in result order |
| `freq`, `response_db`, `target_db`, `predicted_after_db` | the frequency grid (200 points, 20 Hz–20 kHz), each speaker's response, the target, and the prediction after the change |
| `positions` | `[{"index", "label", "offset_cm": [x, y]}]` |
| `table` | one row per speaker: `channel`, `arrival_ms`, `delay_now_ms`, `delay_new_ms`, `level_db`, `trim_now_db`, `trim_new_db`, `polarity` (`ok`, `flip_proposed`, `margin_db`), `snr_db`, `notes` |
| `bass` | `freq`, `current_db`, `proposed_extra_db`, `filters_current`, `filters_extra_proposed` (each `name`, `freq`, `gain`, `q`, `type`), `rms_to_target_before_db`, `rms_to_target_after_db` |
| `heights` | the height speakers' fit, with `rms_to_bed_before_db`, `rms_to_bed_after_db`, `trim_new_db`, `above_5k_matched` |
| `ir`, `arrival_scatter` | impulse responses (first position) and each speaker's arrival at each position |
| `warnings`, `verdict`, `summary` | the list of warnings; `PASS`, `WARN` or `FAIL`; one sentence |
| `commands` | `apply`, `keep`, `rollback`: the commands to type |
| `verify` | the result of `autocal verify`, or `null` |

## `room.json`

The live room settings (`~/.config/camilladsp/room.json`, `AUTOCAL_ROOM`), the proposal (`room.proposed.json`) and
`run.json`'s `room_before` share one shape. linux-theater-dsp's `set-eq.py` reads the live file when it builds a
configuration (unless `--no-room`).

```json
{"version": 1,
 "align": {"FL": {"delay_ms": 0.0, "trim_db": 0.0}, "…": {}},
 "height_tone": {"filters": [{"name": "…", "type": "Peaking", "freq": 310, "gain": -7.5, "q": 1.0}], "trim_db": 0.0},
 "bass": {"base_set": "drone2", "extra_filters": []}}
```

`align` has one entry per channel of the active layout; delays may not be negative. `base_set` names a filter set in
`set-eq.py` (`flat`, `punch20x`, `drone2`); `extra_filters` are what autocal added on top. Polarity is not part of it:
an inverted speaker is reported, never written here.

## Backups and the trial

Under `AUTOCAL_BACKUP_DIR` (`~/.local/share/autocal/backups`):

- one folder per `apply`, named for its time: `config.yml` (if there was one), `room.json`, and `meta.json` (`run`,
  `time`, `config_path`, `room_path`, `had_config`, `had_room`). `rollback` always takes the newest.
- `trial.json`: `state` (`trial`, `kept` or `reverted`), `run`, `run_dir`, `started`, `deadline_epoch`, `trial_s`,
  `backup`, and after the end `kept` or `reverted`, `reason` and, if CamillaDSP did not restart, `restart_error`.
  theater-ctld reads it to know whether a trial is pending.

## The layout file

See [Speaker layouts](../layouts.md#the-layout-file). Its loader, `autocal/layout.py`, is a copy of linux-theater-dsp's
`scripts/layout.py`, which is the canonical one.
