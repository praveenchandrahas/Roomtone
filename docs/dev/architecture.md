# How it is built

```
  pages (gui/*.html)          Foyer (foyer_lib/rig.py, score.py)       mpv panel (overlay/theater_status.lua)
     │ GET /v1/status, /v1/events, /v1/levels, /v1/autocal…     │            │ curl GET /v1/status
     │ POST /v1/… with X-Theater-Token                          │            │ (falls back to `eq status --json`)
     ▼                                                          ▼            │ runs `eq …` itself for changes
  theater-ctld  (gui/theater-ctld, 127.0.0.1:8765, one process, a thread per request)
     ├─ `eq status --json` (cached ~1 s)   `eq on|off|mode|flavour|engine` ──► linux-theater-dsp's router
     ├─ read-only websocket client ─────────────────────────────────────────► CamillaDSP (127.0.0.1:1234)
     ├─ `journalctl --user -u camilladsp.service` ("buffer empty" in the last 60 s)
     ├─ `python3 -m autocal check|run|apply|keep|rollback|identify` (fixed argument lists)
     └─ runs/<id>/status.json, results.json (read); runs/<id>/control/continue-<q>, abort (write)

  autocal  (python3 -m autocal …, from a terminal or from theater-ctld)
     cli ─► runner: preflight ─► noise floor ─► level ramp ─► channel ID ─► positions ─► analysis ─► results
              │ stimulus (signals; the -20 dBFS cap)        safety (monitor, status.json, control files)
              │ backend: pipewire (pw-play ─► camilladsp-capture; pw-record ◄─ MIC)  or  sim (a simulated room)
              │ measure + ir (one recording ─► arrivals, levels, responses)
              └ analysis (delays, trims, polarity) + eqfit (bass) + heights ─► room.proposed.json
                 └ set-eq.py --room … --write-config ─► config.proposed.yml;  report ─► report.html
     install: apply / keep / rollback / _watchdog ─► ~/.config/camilladsp/{config.yml, room.json}; systemctl restart; set-eq.py relink
```

## autocal: one run

1. `cli.main` loads the layout (`layout.load`) and makes it active (`stimulus.activate`): from then on the channel
   names, their order and their bands come from the layout. It builds a backend: `PipewireBackend`, or `SimBackend`
   with a `SimRoom` for `--simulate`.
2. `runner.Run` makes the run folder (`YYYYMMDD-HHMMSS`, under the runs folder), writes `run.json` with the room
   settings that are live now (`profile.current_room`: the live `room.json`, else `set-eq.py --dump-room`, else the
   built-in defaults), and keeps `status.json` current through `safety.StatusWriter`.
3. **Preflight, noise floor, level ramp, channel ID**: each plays through the backend with a `safety.SafetyMonitor`
   watching every 50 ms block of the microphone. The monitor returns a reason to stop (clipping, peak, the abort file,
   sub distortion), and the backend stops playback at once.
4. **Positions**: for each, silence before, one continuous file of sweeps with sync chirps, silence after.
   `measure.analyse_recording` places each sweep by the chirps, fits the clock drift between the playback interface and
   the microphone, deconvolves (`ir`), and returns per-speaker arrival, level, signal-to-noise and response. Between
   positions `Run.wait_prompt` puts a question in `status.json` and waits for `control/continue-<id>`, ++enter++ on a
   terminal, or `control/abort`.
5. **Analysis**: `analysis.propose` works out new delays and trims, checks polarity, calls `eqfit.fit_guarded` for the
   bass (with the leave-one-position-out check) and `heights.fit_heights` for the height speakers, and decides the
   verdict. `results.build_results` assembles `results.json` and checks it against its schema (a broken contract is
   an error, not a warning).
6. The proposal is saved as `room.proposed.json`; `install.write_proposed_config` asks `set-eq.py` to turn it into a
   CamillaDSP configuration (`camilladsp -c` checks it, when present). `report.write_report` writes `report.html`.

Nothing in these steps touches the live configuration.

## autocal: apply, keep, rollback

`install.apply_run` checks the run (finished, a proposal, not simulated, not FAIL unless forced, no trial running),
validates the room file, runs `camilladsp -c`, backs up the live `config.yml` and `room.json` into
`backups/<time>/`, copies the proposal in (each file written beside and renamed, so it is never half-written), writes
`trial.json` with a deadline, restarts CamillaDSP (`systemctl --user restart camilladsp.service`) and relinks it with
`set-eq.py`'s own `relink`. A failed restart rolls back at
once. Then it starts `python3 -m autocal _watchdog` in a new session: that process polls `trial.json` and, at the
deadline, calls `rollback` unless the state has become `kept`. `keep` marks the state; `rollback` copies the latest
backup back and restarts again.

With `AUTOCAL_CONFIG` set (tests, the smoke test), apply copies files only and restarts nothing unless
`AUTOCAL_RESTART_CMD` says how.

## theater-ctld: one switch

1. The page `POST`s `/v1/action` with `{"action": "mode", "value": "film"}` and the token.
2. `Handler.do_POST` checks `Host`, `Origin`, the path, the token and the body size, then calls `run_action`.
3. `run_action` takes the current status (`Snapshot.get`, at most a second old), and `plan_action` turns the request
   into an argument list from its fixed table, checks whether it is already set, and whether it needs a confirmation
   (a film is playing).
4. Already set: `200 {"noop": true}`. Needs confirming and not confirmed: `409 {"error": "confirm", "message": …}`; the
   page shows the message and sends the same request with `"confirm": true`.
5. Otherwise, under a lock (one action at a time), it runs `eq mode film` with a 30 s limit, drops the status cache,
   sends a desktop notification, and answers with the command's output.

## theater-ctld: the level stream

`/v1/levels` opens one websocket to CamillaDSP per listener (at most four at once) and, 20 times a second, asks it
`GetPlaybackSignalPeak` and `GetPlaybackSignalRms`, the levels of the signal leaving CamillaDSP for the amplifiers. It
sends each sample as a server-sent event. If CamillaDSP cannot be reached, it says so and tries again every 2 s. The
websocket client is written out in the daemon (text frames only) and refuses any command that is not on its read-only
list.

## theater-ctld: a run from the page

`POST /v1/autocal/start {"preset": "five", "confirm": true}` becomes
`python3 -m autocal run --runs-dir <runs> --mode five`, started in its own session with its output to
`.ctld-run.log`. theater-ctld watches the runs folder for the new run's id and answers with it. From then on the page
reads the run's `status.json` through `/v1/autocal`, and **Continue** and **Stop** write the run's control files,
which the runner treats like ++enter++ and ++ctrl+c++ in its own terminal. The service unit's `KillMode=process` means a restart of
theater-ctld leaves the run and any trial watchdog running.

## Who talks to whom

| Program | Uses theater-ctld for | Through |
|---|---|---|
| The control, Autocal and Layout pages | everything | the token written into the page |
| [Foyer](https://github.com/praveenchandrahas/foyer) | the Sound page (status and the four router switches, passing the daemon's confirmation question on to its own page), and the score of each showing (the level stream) | the token file, read as the same user |
| The mpv panel | the status | `curl`, no token; it runs `eq` itself |

theater-ctld is a client of linux-theater-dsp (the router, `eq status --json`, `set-eq.py` through autocal) and of
CamillaDSP (its websocket). It never calls Foyer or the player.
