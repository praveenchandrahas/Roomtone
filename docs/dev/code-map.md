# Code map

Every module and script, one line each, from its own header. Start at `autocal/cli.py` for the command line,
`autocal/runner.py` for a run, and `gui/theater-ctld` for the daemon.

## autocal/

| File | Does |
|---|---|
| `__main__.py`, `cli.py` | The command line: `check`, `run`, `mic`, `report`, `apply`, `keep`, `rollback`, `verify`, `identify` (and the hidden `_watchdog`). Loads the layout first. |
| `runner.py` | One measurement run: preflight, noise floor, level ramp, channel ID, one or more positions, analysis, results. Writes the run folder; never changes the live system. |
| `stimulus.py` | The test signals (shaped sweeps, sync and pilot chirps, ramp bursts, channel-ID chirps), the channel tables of the active layout, and the **-20 dBFS cap** (`assert_cap`, `LevelCapError`). |
| `safety.py` | Control files (`control/continue-<id>`, `control/abort`), the atomic `status.json` writer, and the live `SafetyMonitor` (clipping, peak, sub distortion, abort). |
| `backend.py` | The backend interface: play an (n, channels) array and record the microphone for the same time, with a monitor callback that can stop playback. |
| `pipewire.py` | `PipewireBackend`: `pw-play` linked into `camilladsp-capture`, `pw-record` of `MIC`, live metering, instant abort. Marked UNTESTED ON HARDWARE; unit-tested with fake `pw-*` programs. |
| `measure.py` | One recording to per-speaker measurements: arrival (relative to the front left), level, signal-to-noise, complex response, pilot check. |
| `ir.py` | Impulse-response library: sync-chirp placement, log-sweep deconvolution, band levels. Copied from `tools/sweeptest/analyze-sweeptest.py`; a test requires identical output from both. |
| `analysis.py` | Measurements to a proposal: delays, trims, polarity, bass (through `eqfit`), heights (through `heights`), warnings, verdict, summary. |
| `eqfit.py` | The consensus-cut bass fitter, the three targets, and the leave-one-position-out guard. |
| `heights.py` | The height speakers' tone and level match to the bed. |
| `profile.py` | The CamillaDSP profile as autocal sees it: `room.json`, its filter sets, a model of its processing for the simulator, and where `set-eq.py` is. Its defaults are copies of `set-eq.py`'s, checked by tests. |
| `results.py` | Assembles `results.json` and `run.json`, and the JSON schemas every written file is checked against. |
| `report.py` | `report.html`: one self-contained page per run (inline CSS and SVG, no scripts). |
| `install.py` | `apply`, `keep`, `rollback` and the trial watchdog: the only code in autocal that changes the live system. |
| `verify.py` | `autocal verify`: measure again through the applied profile, at the centre and one unfitted point, and grade. |
| `identify.py` | The identify tone: one speaker, at most -40 dBFS, at most 2 s. |
| `layout.py` | The speaker layout: presets, loading and validating the file, saving with backups, PipeWire detection, and the `roomtone-layout` command. **A copy**: the canonical file is linux-theater-dsp's `scripts/layout.py`. |
| `sim/room.py` | The simulated room: geometry, delays, gains, Z906-like satellites and sub, modes, a null, noise, clock drift, faults. |
| `sim/backend.py` | `SimBackend`: plays through the modelled profile and the simulated room, in virtual time. |
| `web/server.py`, `web/__main__.py` | `autocal-web`: autocal's own page and its `/api/*` (see [HTTP API](theater-ctld-api.md#autocal-web-a-different-server)). |
| `web/mock.py` | Made-up run folders and a stand-in for `autocal`, for developing and testing the page. |
| `web/static/` | That page's HTML, JavaScript (`app.js`, `charts.js`) and CSS. |

## gui/, overlay/, packaging/

| File | Does |
|---|---|
| `gui/theater-ctld` | The status and control daemon: HTTP on 127.0.0.1:8765, the fixed action table, the autocal and layout endpoints, the read-only CamillaDSP websocket client. |
| `gui/index.html`, `gui/autocal.html`, `gui/layout.html` | The three pages (the daemon replaces `__TOKEN__` in them when it serves them). |
| `gui/install-ctld.sh` | Installs the daemon as a user service from a checkout; `remove` undoes it. |
| `gui/theater-ctld.service` | The checkout's unit (the installer fills in the checkout's paths). |
| `overlay/theater_status.lua` | The mpv panel. |
| `overlay/install-theater-status.sh` | Copies the panel into the mpv configuration folders; `--bindings`, `remove`. |
| `packaging/deb.sh` | What the Debian package holds (sourced by the packaging kit). |
| `packaging/theater-ctld.service` | The packaged user unit. |
| `packaging/roomtone-setup` | The per-user setup command of the package. |
| `packaging/deps.txt` | The packages this one depends on, as `<repo> <tag>` (`linux-theater-dsp v0.1.0`): CI builds their `main`, a release check downloads that tag. |

## scripts/

| File | Does |
|---|---|
| `autocal` | Runs `python3 -m autocal` with the microphone made ready (`MIC`, unmuted, capture level 60 %). The packaged `/usr/bin/autocal` calls it. |
| `rec.sh` | Records the measurement microphone to a WAV; `list`, `gain`, `check`. |
| `tone-test.sh` | A steady sine on one channel, through CamillaDSP or straight to the interface. |
| `play-through-camilla.sh` | Plays `delaytest.wav` through CamillaDSP by linking its ports by hand, as the router does for mpv. |
| `make-delaytest.py` | Writes `delaytest.wav`: a beep per speaker, then chirps for the delay analysis. |
| `make-bedtest.py` | Writes `bedtest-5.1.flac`, a listening test of the 5.1 bed. |
| `resource-log` | Load and dropouts while a film plays; read-only. |
| `ci-test.sh` | The whole test suite, as CI runs it. |
| `ci-smoke.sh` | Smoke test of the installed package in a throwaway home. |

## tools/

| File | Does |
|---|---|
| `miccal.py` | Microphone calibration, applied by every analyser and by autocal. |
| `analyze-delaytest.py` | Per-speaker arrival, path length, polarity and level from a recording of `delaytest.wav`. |
| `sweeptest/make-sweeptest.py`, `analyze-sweeptest.py` | One log sweep per speaker through CamillaDSP, and its analysis. |
| `subtest/make-subtest.py`, `analyze-subtest.py`, `phone-to-wav.sh` | The sub's range, compression, distortion and rattles; a phone recording converted for it. |
| `dialoguetest/make-dialoguetest.py`, `analyze-dialoguetest.py`, `dialoguetest_common.py`, `simulate-dialogue.py` | How well dialogue comes through; a self-test that pretends to be the room. |
| `reflecttest/analyze-reflections.py` | Early reflections from a sweep-test recording. |
| `realscenetest/analyze-realscene.py` | Does the speech band keep its place in a real film scene, between the film's tracks and the room. |
| `bartest/make-bartest.py`, `analyze-bar-pan.py`, `play-bar.sh`, `probe-hdmi.sh` | The same tests as 5.1 files for a soundbar, a pan ring, and what the bar accepts over HDMI. |
| `drifttest/drift.py` | The delay between two playback paths over time. |
| `make-autocal-figure.py` | Draws the README's five-position figure from `data/autocal/`. |
| `make-control-screenshots.py` | Redraws the control page screenshots from simulated status and levels. |

## data/, tests/

`data/` holds small, real inputs: the author's microphone calibration file, REW exports from one room, and one
five-position autocal run's results (no recordings). `tests/` is described on [Testing](testing.md).
