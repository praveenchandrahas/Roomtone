# Developing Roomtone

Roomtone is three programs and a shelf of scripts:

- **autocal** (`autocal/`), a Python package on numpy and scipy: measurement, analysis, the simulated room, apply and
  rollback. Its own older web page, `autocal.web`, uses the standard library only.
- **theater-ctld** (`gui/theater-ctld`), one standard-library Python file: the status and control daemon and its three
  pages (`gui/*.html`, plain HTML and JavaScript, no build step).
- **The mpv panel** (`overlay/theater_status.lua`), one Lua script.
- **The kits** (`tools/`, `scripts/`): standalone analysers and test-signal generators.

## Get it running in five minutes, without sound

```bash
git clone https://github.com/praveenchandrahas/Roomtone roomtone && cd roomtone
git clone https://github.com/praveenchandrahas/linux-theater-dsp ../linux-theater-dsp   # set-eq.py, for proposals
sudo apt install python3-numpy python3-scipy python3-yaml        # python3-lupa too, for the panel's tests

python3 -m autocal run --simulate --runs-dir /tmp/rt-runs         # a whole run in the simulated room
python3 -m autocal report --runs-dir /tmp/rt-runs latest          # its report.html again
python3 -m autocal.web --mock --port 8766                          # autocal's own page, on made-up runs
bash scripts/ci-test.sh                                            # every test, as CI runs them (about 5 minutes)
```

To run theater-ctld against stand-ins, do what `scripts/ci-smoke.sh` does: a stub `eq` that prints a status, a
spare port, a throwaway state folder, and a websocket address where nothing listens:

```bash
THEATER_EQ=/path/to/eq-stub THEATER_CTL_PORT=8799 THEATER_STATE_DIR=/tmp/rt-state \
THEATER_CAMILLA_WS=127.0.0.1:1 THEATER_WEB_DIR=gui THEATER_AUTOCAL_RUNS=/tmp/rt-runs THEATER_AUTOCAL_REPO=$PWD \
  python3 gui/theater-ctld
```

!!! danger "On a computer with a working theatre"
    Without `THEATER_EQ`, theater-ctld runs the real router, and its switches change the real sound. Even with a stub,
    the Autocal page's real-run buttons and the Layout page's **Identify** play through PipeWire and CamillaDSP, and
    `autocal apply` of a real run changes the live configuration unless `AUTOCAL_CONFIG` points at a scratch file. Use
    the simulated presets, and set `AUTOCAL_CONFIG`, `AUTOCAL_ROOM` and `AUTOCAL_BACKUP_DIR` to scratch paths, as the
    tests do.

## Where to read next

| To… | Read |
|---|---|
| understand the moving parts, and follow a run, an apply and a switch from end to end | [How it is built](architecture.md) |
| find the module or script that does something | [Code map](code-map.md) |
| call theater-ctld from another program (as Foyer and the mpv panel do) | [theater-ctld HTTP API](theater-ctld-api.md) |
| read or write a run folder, `results.json`, `room.json` or the layout file | [Run folders and file formats](formats.md) |
| write and run tests, and know what CI's green means | [Testing](testing.md) |
| match the house style and the safety rules | [Conventions](conventions.md) |
| build the .deb or cut a release | [Packaging and releases](releasing.md) |

## Ground rules

- **Never apply by itself.** Measuring and proposing never change the live system; only `install.py` does, and only
  when called explicitly.
- **The router is the only thing that changes the audio path.** theater-ctld and the panel run `eq`; they never touch
  CamillaDSP's configuration or PipeWire links themselves.
- **Limits live in one place.** The -20 dBFS cap, the safety monitor and the identify tone's limits are in autocal;
  nothing outside it can change them.
- **Fixed argument lists, no shell, no free-form options** wherever a request from a page becomes a command.
- **127.0.0.1 only** for theater-ctld.
- **Honest status.** The README's [What Roomtone is not (yet)](https://github.com/praveenchandrahas/Roomtone#what-roomtone-is-not-yet)
  says what ran in the real room and what only in simulation. Code that has not run on hardware says so
  (`UNTESTED ON HARDWARE`).
