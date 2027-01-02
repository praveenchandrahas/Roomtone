# Testing

```bash
bash scripts/ci-test.sh        # everything, as CI runs it: about 5 minutes (the analysis test alone about 2)
bash tests/run.sh              # the same, without looking for set-eq.py first
python3 tests/test_ctld.py     # one file; each test file runs on its own
```

You need `python3-numpy`, `python3-scipy` and `python3-yaml`; with `python3-lupa` the mpv panel's tests run too
(otherwise they are skipped with a note). Some tests compare with linux-theater-dsp's `set-eq.py`: `ci-test.sh` finds
it through `SET_EQ`, a checkout beside this one (`../linux-theater-dsp`), or `DEPS_DIR`, and uses a stand-in when there
is none.

## What is tested, and how

No test plays a sound, opens the microphone, or reads the real layout file (`tests/run.sh` sets `ROOMTONE_LAYOUT` to a
path that does not exist; tests that need a layout make their own). The outside world is stood in for at its edge:

| Outside thing | Stood in by |
|---|---|
| The room, the speakers, the microphone | `autocal/sim`: a simulated room with known delays, gains, polarity, modes, a null, noise, clock drift and injected faults |
| `pw-play`, `pw-record`, `pw-link`, `pactl` | small fake programs written by the tests |
| The router (`eq`) | a fake `eq` that prints a status and records the arguments it was called with |
| CamillaDSP's websocket | a fake websocket server inside the test |
| `autocal`, as theater-ctld runs it | a fake that records its exact argument list |
| The live CamillaDSP configuration | temporary files through `AUTOCAL_CONFIG`, `AUTOCAL_ROOM`, `AUTOCAL_BACKUP_DIR` |
| mpv (for the panel) | a mocked mpv API under `lupa` |
| mpv's socket, `journalctl`, `pw-top`, `intel_gpu_top` (for the load logger) | fakes, and busy processes named `mpv` and `camilladsp` |

| Test | Checks |
|---|---|
| `test_autocal_ir.py` | `autocal/ir.py` gives output identical to `tools/sweeptest/analyze-sweeptest.py` on the same recording |
| `test_autocal_stimulus.py` | The signals: the -20 dBFS cap, bands, the ramp, the timeline; `room.json` and its agreement with `set-eq.py` |
| `test_autocal_eqfit.py` | The bass fitter, including a regression on the author's REW sweep in `data/rew/` |
| `test_autocal_sim.py` | The simulated room, the backend interface, the safety monitor and every stop path; `PipewireBackend` against fake `pw-*` programs (process handling only) |
| `test_autocal_analysis.py` | The whole measure, analyse, propose chain on the simulated room: delays within 0.15 ms, trims within 1 dB, a flipped speaker found, a null not boosted, a dead channel |
| `test_autocal_cli.py` | The command line end to end: a simulated run, the report, apply, keep, rollback and a trial reverted by the watchdog, on temporary files; the refusals |
| `test_autocal_wrapper.sh` | `scripts/autocal`: what it sets on the microphone, and when it leaves it alone (fake `pactl`) |
| `test_autocal_web.py` | `autocal-web` with the mock runs and the mock autocal: its API and its refusals |
| `test_ctld.py` | theater-ctld: the Host, Origin and token gates, the action table, the confirmations, one action at a time, the level stream, the autocal endpoints (starting, controlling, applying) and their refusals |
| `test_ctld_layout.py` | theater-ctld's layout endpoints: overview, validate, save with backup and confirmation, identify (one channel, -40 dBFS, 2 s) |
| `test_layout_golden.py` | The author's 5.1.2 gives byte-for-byte what it gave before layouts existed (`tests/golden/layout/author-512.json`) |
| `test_layout_sim.py` | A simulated run for every preset: the pipeline completes, orders the channels from the layout, stays under the cap, proposes for every speaker |
| `test_layout_sync.py` | `autocal/layout.py` is identical to linux-theater-dsp's canonical copy, when that is present |
| `test_theater_status.py` | The mpv panel, under a mocked mpv |
| `test_resource_log.py` | The load logger against its stand-ins |
| `test_drift.py`, `test_miccal.py`, `test_realscene.py` | The drift tracker, the microphone calibration, the real-scene analyser, on synthetic signals |

`tests/run.sh` also checks the shell scripts' syntax.

## CI

`.github/workflows/ci.yml` calls the Software-Defined-Home-Theatre's shared `component-ci.yml`, pinned to a commit, on
every push to `main` and every pull request:

| Job | Runs |
|---|---|
| `test` (Ubuntu 24.04; 22.04 too, allowed to fail) | shellcheck on every shell script, Python syntax, `scripts/ci-test.sh` |
| `package` | builds the `.deb` (and linux-theater-dsp's, from its `main`), lintian, then in a clean `ubuntu:24.04` container: install, `scripts/ci-smoke.sh`, remove, purge, and a check that nothing is left |

`scripts/ci-smoke.sh` tests the **installed** package in a throwaway home: a simulated autocal run (and that the
"live" configuration file was not touched and no backup appeared), theater-ctld with a stub `eq` (the pages, the
status, the runs, that a foreign `Host` is refused, and that it listens on loopback only), and `roomtone-setup
--dry-run` (that it would enable the service and wrote nothing).

`docs.yml` builds this site with `mkdocs build --strict` on pull requests that touch it, and publishes it from `main`.

Green means: the code runs and keeps its promises against simulated rooms and stand-ins, and the package installs and
removes cleanly on a clean Ubuntu. It says **nothing** about a real room, a real microphone, real PipeWire timing, or
whether a correction sounds better. `PipewireBackend` and the real-rig path of `apply` are marked untested on hardware
in the code; what has run in the real room is recorded in the README's
[What Roomtone is not (yet)](https://github.com/praveenchandrahas/Roomtone#what-roomtone-is-not-yet) and
[A real run](https://github.com/praveenchandrahas/Roomtone#a-real-run-what-the-five-position-measurement-showed).

## Writing a test

- Put it in the test file of the part you change, or a new `tests/test_<part>.py` added to `tests/run.sh`. The files
  print `PASS`/`FAIL` lines (`tests/autocal_common.py` has the helpers) and exit non-zero on a failure.
- Use temporary folders and set `AUTOCAL_CONFIG`, `AUTOCAL_ROOM`, `AUTOCAL_BACKUP_DIR` and `AUTOCAL_RUNS_DIR` to them.
  Never let a test reach `~/.config/camilladsp` or the real router.
- Stand in for a program at its edge (a fake executable on `PATH`, a fake socket server), so the real parsing and
  process code runs.
- For theater-ctld, go through the real HTTP handler, including the refusals, and check that a refused request ran
  nothing (the fakes record their calls).
- A change to the signals, the analysis or the layout code must keep `test_layout_golden.py` passing for the author's
  5.1.2, or regenerate the golden file on purpose (`python3 tests/test_layout_golden.py --regen`) and say why in the
  commit.

## Checking on the real thing

Some things only a person in the room can check: what the speakers play, whether the microphone hears it, whether a
correction sounds better. Write down what was run, when, and what was seen, in the README and the CHANGELOG, and never
claim a check that did not happen.
