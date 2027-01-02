# Troubleshooting

The messages below are quoted from the code. Start with `roomtone-setup check` (is the page's service enabled and
running, is `eq` there, are hand-installed copies hiding the packaged ones) and, for the page,
`journalctl --user -u theater-ctld`.

## The control page

??? question "The page doesn't open at 127.0.0.1:8765"
    The service is not running. Package: `roomtone-setup install`. Checkout: `bash gui/install-ctld.sh`, which
    prints whether it is listening. It never listens on the network: from another computer the page is unreachable by
    design.

??? question "`eq' not found: run linux-theater-dsp's ./scripts/install-autoroute.sh first` (or *Your installed 'eq' has no 'status --json' yet*)"
    `gui/install-ctld.sh` needs linux-theater-dsp's router, new enough to answer `eq status --json`. Install or update
    it, then run the installer again. With the package, `roomtone-setup` says *eq not found: the status page needs the
    linux-theater-dsp package.*

??? question "The pills say *No status*, or a switch answers with `eq status unavailable`"
    theater-ctld could not run `eq status --json`. Run `eq status` in a terminal to see why. Switches are refused
    (503) until the router answers.

??? question "*CamillaDSP websocket not reachable … add -p 1234 -a 127.0.0.1 to the unit*"
    The live numbers and the sound field need CamillaDSP's websocket. Start CamillaDSP with `-p 1234 -a 127.0.0.1`
    (linux-theater-dsp's unit). Everything else on the page works without it.

??? question "A switch asks *Continue?* before it does anything"
    A film is playing, and the switch either makes the sound louder (EQ off) or can cause about a second of silence
    (mode, flavour, engine). Press **Continue**, or wait until the film ends. See [the switches](control.md#the-switches).

??? question "*another action is running*"
    One switch at a time. Wait for the first to finish (the router is given up to 30 s).

??? question "*Buffer-empty warnings (60 s): n/a (idle)*"
    Normal. CamillaDSP logs "buffer empty" all the time when nothing plays, so the count is only shown while something
    does.

??? question "A page answers `token missing or wrong` (401)"
    The page was opened before theater-ctld last made a new token (it keeps the token in a file, so this is rare).
    Reload the page.

??? question "`web/index.html not found (THEATER_WEB_DIR)` or *autocal.html not found … re-run gui/install-ctld.sh*"
    The pages were not installed next to the daemon. Run `gui/install-ctld.sh` again (checkout), or reinstall the
    package.

## The Autocal page

??? question "*no autocal runs folder found; set THEATER_AUTOCAL_RUNS …*"
    The service's runs folder does not exist yet. With the package, run `autocal run --simulate` once, or
    `mkdir -p ~/.local/share/roomtone/runs`. From a checkout, run `gui/install-ctld.sh` again from that checkout.

??? question "*autocal is not set up here (no runs folder or no autocal package)*"
    The service cannot find the runs folder or the `autocal` package it is meant to run. Same fix as above.

??? question "*a run is already in progress (…)*"
    One run at a time, including runs started in a terminal. Stop the other one, or wait for it.

??? question "*a trial of an applied profile is running: press Keep or Roll back first*"
    A proposal was applied less than a trial's length ago. Decide, or let the trial run out.

??? question "**Continue** says *the run is not waiting for you* or *the question changed; look at the page again*"
    The run moved on (or a newer question replaced the one on screen). Reload the page and answer the current one.

??? question "*this run has not updated for … s: it is not running any more*"
    The run's process ended without finishing (a crash, a reboot, a killed terminal). Nothing is written to it. Start a
    new run.

??? question "Apply is greyed out"
    The reason is under the button: *this run has no result (it did not finish)*, *the run has no proposed config
    (nothing to apply)*, *this run is SIMULATED*, *a trial is already running*, or *a run is in progress*.

??? question "*autocal did not finish in time; check `autocal keep` / `autocal rollback` in a terminal*"
    Applying took over 2 minutes, and may or may not have finished. Reload the Autocal page: its trial card shows
    whether a trial is running. If you are unsure what is live, `autocal rollback` restores the latest backup.

## A run stops

Every stop prints `STOPPED: <reason>` and writes the reason into the run's `status.json`; `autocal report` on that
run says *this run stopped before the analysis, so there is no report* and repeats it.

| Message | What to do |
|---|---|
| `No capture device named '…'. Capture devices: …` | `scripts/autocal` defaults to the author's USB adapter. Set `MIC=<name>` from the list. |
| `no measurement microphone found` / `no microphone selected: export MIC=<name>` | Same: set `MIC`. |
| `the microphone … is muted in PipeWire` | Unmute it and set the level autocal expects: `scripts/rec.sh gain 60%` (the wrapper does this for you). |
| `another audio stream is active on the output (…): close mpv/Chrome and retry.` | Close the player or tab. If it names the upmix engine: the router keeps the stereo profile for about two minutes after stereo stops; wait, or `eq mode film` for the measurement and `eq mode auto` afterwards. |
| `noise floor … dBFS is too high to measure (fan, neighbours, or mic gain)` | Above -35 dBFS. Quieten the room; check the capture level is not at 100 %. `autocal mic --spectrum` shows what is loud. |
| `the microphone did not pick up the bursts at all` | The microphone is not hearing the speakers: wrong capture device, amplifier off or muted, or CamillaDSP not in the path. |
| `too quiet to measure: at the -20 dBFS cap …` | Raise the amplifier's volume a little (the test signal cannot go higher), or lower the noise. |
| `channel ID: FL is silent` / `… of … speakers are silent: wrong microphone, muted amp, or cabling. Nothing measured.` | Check the amplifier, its input, and that the layout's ports match the wiring (the Layout page's **Identify**). |
| `SNR at 40 Hz for the sub (LFE) is … dB, below 15 dB` / `SNR at 40 Hz below 20 dB for … of … bass channels` | The bass is too close to the room's noise for a fit you could trust. Quieten the room (low hum counts), or raise the volume a little. The 20 s silent recordings are in the run's `raw/`. |
| `playback stopped: …` (clipping, peak above -6 dBFS, second harmonic) | The safety monitor stopped it. Lower the amplifier's volume or the microphone's gain. For a distortion stop, the last 2 s are in `stop-last2s.wav`. |
| `aborted by the user (control/abort)` / `interrupted (Ctrl-C)` | You (or **Stop the run**) stopped it. |
| `no answer to the prompt '…' within … s` | `--prompt-timeout` ran out while it waited for the microphone to be moved. |
| `camilladsp-capture has … input ports (need …). Is CamillaDSP running? Try: eq status` | CamillaDSP is not running, or has a different number of inputs than the layout (rebuild its config with `set-eq.py` after changing the layout). |
| `pw-record delivered no audio for 2 s (wrong --target, or the recorder died)` | The microphone's device vanished or is wrong. |
| `REFUSED (level cap): …` | A generated signal would have gone above -20 dBFS. This should never happen; report it as a bug. |

## Applying

| Message | Means |
|---|---|
| `apply refused: the run's verdict is FAIL; fix the cause first (or --force)` | See the run's warnings. Force only if you understand them. |
| `apply refused: this run is SIMULATED; refusing to install it on the real system.` | Simulated runs are for practice only. |
| `apply refused: the run has no config.proposed.yml / room.proposed.json (set-eq.py could not build it)` | The run's warnings say why: usually `set-eq.py not found (set SET_EQ=/path/to/set-eq.py …)`. Set `SET_EQ`, then measure again. |
| `apply refused: a trial is already running: run autocal keep or autocal rollback first` | Decide on the current trial first. |
| `apply refused: camilladsp -c rejected the proposed config: …` | CamillaDSP would not load the proposal; nothing was changed. Report it with the run folder. |
| `apply refused: restarting CamillaDSP failed (…); the backup was restored` | The proposal was installed but CamillaDSP did not come back; the old files are back. Check `systemctl --user status camilladsp`. |
| `keep: no trial is running (nothing to keep)` / `keep: the trial already expired; run autocal rollback (or apply again)` | Too late to keep: the old settings are already back (or are coming back). |
| `rollback: no backup found: nothing to roll back to` | Nothing was ever applied with this backup folder (`AUTOCAL_BACKUP_DIR`). |
| `WARNING: files restored but restarting CamillaDSP failed` | The old settings are on disk; restart CamillaDSP yourself (`eq on`, or its service). |

## The layout

??? question "`layout error: …`"
    The message names the field and the problem, for example `channels[3].port: output port 2 is already used by
    'SL'; each speaker needs its own port`, or `a height speaker needs an elevation of at least 10 degrees`.
    `roomtone-layout --validate` checks the file without doing anything else. A bad file is refused; nothing is
    changed. The Layout page then says *the layout file is invalid (…); showing the built-in 5.1.2*.

??? question "**Identify** fails instead of playing"
    After changing the number of output ports, CamillaDSP still runs the old configuration. Rebuild it (`set-eq.py` or
    `eq on`) first. *a tone is already playing* and *wait a second between tones* mean what they say; *an autocal run
    or trial is in progress: no tones now* too.

## The mpv panel

??? question "++c++ does nothing in the player"
    The key is in the wrong `input.conf`. mpv-object-audio reads `~/.config/mpv-object-audio/input.conf`, plain mpv
    `~/.config/mpv/input.conf`. `overlay/install-theater-status.sh --bindings` (or `roomtone-setup install --bindings`)
    adds the line to each that exists. The player reads it when it starts.

??? question "The panel shows no CamillaDSP numbers"
    It reads them from theater-ctld (`ctl_url`, with `curl`). If the page is not running, or `curl` is missing, the
    panel still works from `eq status --json`, without the live numbers.

## Still stuck

Open an [issue](https://github.com/praveenchandrahas/Roomtone/issues) with the message, the run's `status.json` and,
for a finished run, its `results.json` (look through them for anything private first).
