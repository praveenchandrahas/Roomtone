# Recording, test kits and the load logger

autocal answers one question: what to change so the speakers agree. The kits answer narrower ones, each with its own
test signal, a way to record it, and an analyser. They are run by hand, from a checkout (or from `/usr/lib/roomtone/`
with the package), and each kit's README has the exact commands and what its output means.

!!! danger "Loud, low, sustained"
    The sub kit plays steady tones. Start low, keep your ears away from the sub, and stop at the first rattle you did
    not expect.

## Recording the microphone: `scripts/rec.sh`

```bash
scripts/rec.sh list                   # capture devices (not the .monitor ones); the name is the second column
export MIC=<that name>                # once per terminal
scripts/rec.sh gain -18dB             # set the capture level, unmuted (default 100 %); once per session
scripts/rec.sh NAME 45                # record recordings/NAME.wav for 45 s, stereo, 48 kHz, 24-bit
scripts/rec.sh check recordings/NAME.wav   # peak level and clipped samples
```

Start the test signal about 3 s after the recording, so the first seconds are the room's noise. Keep the capture level,
the playback level and the microphone's place the same for every recording you want to compare.
[Measurement method](../measurement.md) is how the author did it.

## The microphone's calibration

Every analyser, and autocal, reads recordings through one function (`tools/miccal.py`) that removes the measurement
microphone's own response, as REW does (values subtracted; zero-phase, so timing is untouched). Each prints
`mic calibration: applied …` or `NOT applied`.

| To | Do |
|---|---|
| use another file | `--mic-cal=FILE` on an analyser, or `MIC_CAL=FILE` in the environment |
| switch it off | `--mic-cal=none` or `MIC_CAL=none` |
| use the default | nothing: from a checkout, the first `*.txt` in `data/mic/` (the author's microphone; replace it with yours) |

The file is in REW's format: header lines starting with `*` or `"`, then `frequency  dB` per line. Results published
before 2026-10-26 were computed without it.

## The kits

| Kit | Question it answers |
|---|---|
| [`tools/sweeptest/`](https://github.com/praveenchandrahas/Roomtone/blob/main/tools/sweeptest/README.md) | Speaker-by-speaker sweeps with CamillaDSP in the path: level, arrival time, bass management of the heights. |
| [`tools/subtest/`](https://github.com/praveenchandrahas/Roomtone/blob/main/tools/subtest/README.md) | How low the sub goes and where it rattles (tones, sweeps, a rattle detector). |
| [`tools/dialoguetest/`](https://github.com/praveenchandrahas/Roomtone/blob/main/tools/dialoguetest/README.md) | How well speech comes through (a STIPA-style estimate, not a certified STI). |
| [`tools/reflecttest/`](https://github.com/praveenchandrahas/Roomtone/blob/main/tools/reflecttest/README.md) | Are the first-reflection panels working (early reflections, before and after). |
| [`tools/realscenetest/`](https://github.com/praveenchandrahas/Roomtone/blob/main/tools/realscenetest/README.md) | Where a dip in a real film scene comes from: bass the room adds, or something else (with a self-check of what the scene can show). |
| [`tools/bartest/`](https://github.com/praveenchandrahas/Roomtone/blob/main/tools/bartest/README.md) | The same tests as a 5.1 set for a soundbar, plus a pan ring, to compare against the rig. |
| [`tools/drifttest/`](https://github.com/praveenchandrahas/Roomtone/blob/main/tools/drifttest/README.md) | Does a second subwoofer (another clock) stay in phase with the first? The delay between two playback paths over time. |
| `scripts/make-delaytest.py`, `scripts/play-through-camilla.sh`, `tools/analyze-delaytest.py` | Arrival time, polarity and level per speaker from a chirp test played through CamillaDSP. |
| `scripts/make-bedtest.py` | A 163-second 5.1 file to check by ear: channel order, phantom centre, pans, click alignment, polarity pairs, dialogue. |
| `scripts/tone-test.sh CHANNEL HZ MODE` | A steady sine on one channel (1 to 8) of the author's 8-output interface, through CamillaDSP (`cd`) or straight to the interface (`direct`). Stop it with `pkill speaker-test`. |

The kits assume the author's 5.1.2 channel order and interface names in places; read the kit's README before using it
on another system. Which kits have run on real recordings, and with what result, is in the README's
[Parts](https://github.com/praveenchandrahas/Roomtone#parts) and the
[Measurement method](../measurement.md).

## Load and dropouts during a film

`scripts/resource-log` records what the theatre's chain costs while a film plays, and whether anything dropped out.
It only reads, and changes nothing.

```bash
scripts/resource-log --label atmos --gpu-sudo      # start it, start the film, Ctrl+C at the end
scripts/resource-log --label idle                  # a baseline with no film playing
```

| Option | Does |
|---|---|
| `--label NAME` | A name for the run, used in the folder name |
| `--seconds N` | Stop after N seconds (default: until ++ctrl+c++) |
| `--interval S` | Seconds between samples (default 1) |
| `--out DIR` | Where to write (default `~/resource-log/<time>-<label>/`) |
| `--gpu-sudo` | Run `intel_gpu_top` through sudo: Intel GPU numbers need root, and it asks for your password once, in the terminal |
| `--add NAME=REGEX` | Follow one more program, matched against its command line |

It writes `summary.md` (read this first), `samples.csv` (one row per second), `environment.txt`, `pw-top.log` and
`camilladsp-journal.txt`. The summary starts with the problems: CamillaDSP "buffer empty" lines while mpv played (and,
for comparison, while it did not, since CamillaDSP logs them about every 21 ms when idle), clipped samples, load and
buffer level; PipeWire xruns; mpv's dropped and late frames and audio/video sync; CPU temperature, clock and
throttling; pressure stalls; the network rate. Then the CPU and memory of each part of the chain and of the whole
computer, and the GPU where it can be read. A source it cannot read is reported as "not measured", never as zero.

It reads `/proc`, `/sys`, CamillaDSP's read-only websocket, mpv's IPC socket (`THEATER_MPV_SOCK`, which the player
wrappers set), `journalctl --user`, and `pw-top`, `nvidia-smi` or `intel_gpu_top` when present. It does not measure
end-to-end audio latency: `environment.txt` lists the settings that set it. GPU figures are for the whole GPU, never
per program.

The README's [Load and dropouts](https://github.com/praveenchandrahas/Roomtone#load-and-dropouts-during-a-film-scriptsresource-log)
section records its first runs on the rig (2026-10-28) and the rough edges seen there.
