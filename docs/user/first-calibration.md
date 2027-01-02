# Your first calibration

From an installed Roomtone to a correction you have listened to. The commands are written as the
package installs them (`autocal`). From a checkout, run them from the checkout's folder as `scripts/autocal …`; it is
the same program.

!!! danger "Before any step that plays sound"
    Turn the amplifier down to a level you would watch a quiet film at, and stay away from the subwoofer. autocal caps
    its test signal at -20 dBFS and stops on clipping or sub distortion, but the acoustic level depends on your
    amplifier's volume, which autocal cannot see.

## 1. Tell it which speakers you have

If your system is not the author's 5.1.2, write a layout file first: [Speaker layouts](../layouts.md). Without one,
every part of Roomtone assumes the author's eight outputs and his measured delays, which are wrong for any other room.

## 2. A practice run, with no sound

```bash
autocal run --simulate
```

This runs the whole procedure against a simulated room: nothing is played and no hardware is touched. It prints each
step, then a verdict and a summary, and ends with the path of the run's `report.html`. Open that file in a browser: it
is what a real run will give you. On the [Autocal page](control.md#the-autocal-page) the same practice run is under
**Practice: simulated room, no sound**.

A simulated run is never applied to the real system; autocal refuses it.

## 3. The microphone

Put the measurement microphone at the listening seat, at ear height (as in the
[measurement method](../measurement.md#equipment-and-layout)). It needs its own capture device.

```bash
scripts/rec.sh list          # capture devices; the name is the second column (package: /usr/lib/roomtone/scripts/rec.sh)
export MIC=<that name>
autocal mic                  # a live level meter; tap the microphone or talk. Nothing is played
autocal mic --spectrum       # 20 s of the room's noise per octave band, and the strongest hum (--seconds to change)
```

`autocal` (the wrapper) sets the capture level of `MIC` to 60 % and unmutes it before every command that records, the
level autocal's thresholds were set at. Keep it there; `AUTOCAL_MIC_GAIN=keep` leaves your own level alone.

Tell it about your microphone's calibration file with `MIC_CAL=/path/to/file.txt` (see
[Install](../install.md#adapting-it-to-your-system)). Every analysis prints `mic calibration: applied …` or
`NOT applied`, so you can see which.

## 4. Make the room quiet and the output free

- Switch off fans and anything that hums. `mic --spectrum` shows what is left; the 35–45 Hz row is the one autocal's
  bass check uses.
- Close players and browser tabs that play sound. autocal refuses to start while another stream plays on the output.
- After stereo audio, the router keeps its stereo profile and upmix engine for about two minutes. Wait until
  `eq status` shows the film profile, or pin it with `eq mode film` for the measurement and `eq mode auto` afterwards.

## 5. Check, then measure

```bash
autocal check                # steps 1-3 of a run only: no sweeps
```

`check` does the first three steps of a run and stops: it checks the microphone and the room's noise, raises a short
burst on the front left until the microphone hears it clearly (never above -20 dBFS), and plays one quiet chirp per
speaker to see that each answers. If something is wrong it stops with a message that says what; see
[Troubleshooting](troubleshooting.md#a-run-stops).

Then the real run:

```bash
autocal run                  # one position, about 5 minutes
autocal run --mode five      # five positions, about 25 minutes: better, see below
```

With five positions, autocal asks you to move the microphone between them: the centre, then 20 cm left, right, forward
and back of it. Move it, then press ++enter++ (or **Continue** on the Autocal page). It checks the move from the
speakers' arrival times, and if the microphone seems not to have moved (or to have moved too far) it asks again, up to
twice. ++ctrl+c++ stops the run at any time.

## 6. Read the result

The run ends with one of three verdicts and a one-line summary:

| Verdict | Means |
|---|---|
| **PASS** | No warnings. The proposal is the change shown in the summary (or *No change needed*). |
| **WARN** | The proposal was made, but something deserves a look: each warning is listed. Common ones: low bass signal-to-noise at 40 Hz (measure again when quieter), a speaker whose polarity looks inverted, a large change since the last run. |
| **FAIL** | A speaker was silent, or the bass fit did not hold up when one position was left out (the positions disagree). Fix the cause first. |

`report.html` in the run's folder has the per-speaker table, the bass curves against the target, the height speakers
against the bed, and the impulse responses. [Measuring and calibrating](autocal.md#what-it-proposes) explains each
number.

## 7. Apply it, and listen

```bash
autocal apply <run id>       # the id is the run's folder name, e.g. 20261028-151158; or `latest`
```

This backs up the live CamillaDSP configuration and room settings, installs the proposal, restarts CamillaDSP and
starts a **60-second trial**. Play something you know well. Then, within the 60 seconds:

```bash
autocal keep                 # keep it
autocal rollback             # or go back now
```

If you do neither, the old settings come back by themselves when the trial ends. `autocal rollback` also works later,
at any time: it restores the latest backup. The Autocal page has the same three steps as buttons.

A FAIL run is refused unless you add `--force`. Don't, unless you know why it failed and that the reason does not
touch what will change (see the README's
[real run](https://github.com/praveenchandrahas/Roomtone#a-real-run-what-the-five-position-measurement-showed), where
the author did exactly that and says what it means).

## 8. Check it

```bash
autocal verify <run id>
```

`verify` measures again, through the profile you now have, at the centre and at one point 10 cm to the right and 10 cm forward
of it that was not part of the fit, and grades the result PASS, WARN or FAIL. The repository holds no record of a `verify` run in a real
room yet.

## Next

- [Measuring and calibrating](autocal.md) for the modes, the options, the targets and what each gate means.
- [The control page](control.md) to do all of this from the browser.
