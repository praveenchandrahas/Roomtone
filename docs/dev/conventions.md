# Conventions

Roomtone has no separate style guide; these are the rules the code keeps, as it stands.

## Safety first, in one place

- **Measuring never applies.** `runner.py` writes a run folder and nothing else. `install.py` is the only module that
  changes the live system, and only when `apply`, `keep`, `rollback` or the trial's watchdog calls it.
- **Limits live where the signal is made.** The -20 dBFS cap (`stimulus.CAP_DBFS`, enforced by `assert_cap` on every
  generated waveform and again by every backend), the safety monitor's thresholds (`safety.py`), and the identify
  tone's -40 dBFS and 2 s (`identify.py`). No page, option or environment variable can raise them. A change to one of
  them is a deliberate change with a reason in the CHANGELOG (see the sub-distortion stop of 2026-10-26 in
  `autocal/README.md`).
- **Ask before sound, silence, loudness or a live change.** The daemon answers 409 with a plain message, and the
  caller asks the person. Never send `confirm` on a person's behalf.
- **Undo is always possible.** A backup before every apply; a trial that reverts by itself; a rollback that works at
  any time; a layout save that keeps the last ten files.

## Processes and requests

- **Fixed argument lists, never a shell.** Every command started from a request is built from a table
  (`plan_action`, `PRESETS`, the `autocal-web` `argv_*` builders). The only variable parts are values that passed a
  strict check: run ids `^[0-9]{8}-[0-9]{6}$`, prompt ids `[A-Za-z0-9_-]{1,40}`, a speaker name from the layout.
- **Paths are checked, not trusted.** A run folder must be a real folder (not a link) directly inside the runs folder;
  control files are created with `O_EXCL` and `O_NOFOLLOW`; JSON files over 16 MB, or that are links, are not read.
- **127.0.0.1 only**, with the `Host` and `Origin` checks and the token on every POST. A new endpoint goes through the
  same `_gate` and the same token check, and gets tests for its refusals.
- **The router changes the audio path; theater-ctld does not.** It runs `eq`; it talks to CamillaDSP's websocket only
  with the commands on `WS_READ_ONLY`.
- **Long-lived children survive the daemon.** Runs and the trial watchdog start in their own session, and the unit
  has `KillMode=process`.

## Code

- **Standard library where it can be.** theater-ctld, `autocal.web`, `layout.py` and `resource-log` use only the
  standard library. autocal's measurement code uses numpy and scipy and nothing else.
- **Write files whole.** Write to a temporary name beside the file, then `os.replace` (`status.json`, `room.json`,
  `trial.json`, the live configuration, the layout file).
- **Copies are kept honest by tests.** `autocal/layout.py` is a copy of linux-theater-dsp's canonical `layout.py`
  (`test_layout_sync.py`); `autocal/ir.py` is a copy of the sweep-test analyser's functions (`test_autocal_ir.py`
  requires identical output); `profile.py`'s defaults are copies of `set-eq.py`'s (compared when the sibling is
  present); theater-ctld's modes and flavours must match the router's (`test_ctld.py` compares them). Change both sides
  together.
- **The author's 5.1.2 must not move.** `test_layout_golden.py` holds what it did before layouts existed.
- **Messages say what to do.** A refusal names the cause and the next step: *another audio stream is active on the
  output (…): close mpv/Chrome and retry*; *re-run gui/install-ctld.sh from your checkout*.

## Honesty

- Code that has not run on real hardware says so in its header: `UNTESTED ON HARDWARE`. Remove the marker only with a
  record of the run.
- The README's *What Roomtone is not (yet)* and *A real run* say what ran in the real room, when, and what is still
  missing. The CHANGELOG says, for each change, what it was checked with ("checked in headless Chromium with simulated
  levels; not yet watched against a live CamillaDSP on the rig").
- Screenshots and figures say whether their data is real or simulated, and how to redraw them
  (`tools/make-control-screenshots.py`, `tools/make-autocal-figure.py`).
- Pass and fail thresholds that are guesses are called guesses.

## Writing

- Plain, short sentences; British spelling (*colour*, *analyse*, *theatre*); dates as `YYYY-MM-DD`.
- A commit title is one sentence saying what changed, often with the part first (`Control page: …`,
  `resource-log: …`); the body says why.
- This site has a user part and a developer part, both written from the code. A change to a command, an option, a
  message, an endpoint or a file format updates the page that describes it, in the same pull request, and
  `mkdocs build --strict` must pass.
