# Measuring and calibrating

autocal measures every speaker **through the profile CamillaDSP is running now**, and proposes what to change on top
of it: *new = now + the part still wrong*. It never applies anything by itself. Applying is a separate command, with a
backup and a timed trial.

## What a run does

| Step | What happens | Stops the run when |
|---|---|---|
| **Preflight** | Finds the microphone and checks that nothing else is playing on the output. | No microphone; the microphone is muted in PipeWire; another stream plays on the output. |
| **Noise floor** | Records the room with nothing playing. | The noise is above -35 dBFS (a fan, neighbours, or the microphone's gain). |
| **Level ramp** | Short bursts on the reference speaker (front left), from -50 dBFS up in 6 dB steps, until the microphone hears them 40 dB clearly above the noise (by correlation, so a noisy room does not hide a faint burst). Never above **-20 dBFS**. | The bursts are not heard at all, or even at -20 dBFS the sweeps would reach less than 30 dB above the noise ("too quiet to measure"). |
| **Channel check** | One quiet chirp per speaker. | The reference speaker is silent, or half the speakers or more are silent: a wrong microphone, a muted amplifier or the cabling. |
| **Each position** | 20 s of silence, the sweeps (one speaker at a time, with chirps that let it place each sweep in the recording and correct clock drift), then 20 s of silence again. The silence is the noise reference for the bass check. | The sub's signal at 35–45 Hz is less than 15 dB above the noise, or half the bass channels or more are under 20 dB. |
| **Analysis** | Works out arrival times, levels, polarity, the bass response and the height speakers' tone, and fits a proposal. | — |

Throughout, a **safety monitor** listens to the microphone every 50 ms and stops playback at once if it clips, if its
peak goes above -6 dBFS, or, while the sub sweeps, if the sub's second harmonic stays above -20 dBc (a measure of
distortion) for 0.6 s, or goes above -6 dBc at all. On a distortion stop the last 2 s of the microphone are kept in
the run folder as `stop-last2s.wav`, with the reason in `stop.json`. See [Safety](safety.md).

The sweeps run 12 dB above the level where the ramp stopped, never above -20 dBFS, and lower if the microphone's
peak would pass -10 dBFS. Height speakers are swept from 100 Hz, the others from 40 Hz, the sub from 35 Hz to 200 Hz
(`--lfe-from` moves that start between 25 and 60 Hz).

## One position, five positions, or several seats

| Mode | Command | Use it for |
|---|---|---|
| **single** (default) | `autocal run` | A quick look. A one-point tuning: small moves of your head change what it found. |
| **five** | `autocal run --mode five` | One listener. The centre, then 20 cm left, right, forward and back. Delays and trims come from the mean of the positions, the bass fit from all of them (the centre counts double). |
| **seats** | `autocal run --seat main=2 --seat left=1 --seat right=1` | A sofa. Name each seat and how much it counts; the first seat is the reference. |

Between positions autocal waits for you: move the microphone and press ++enter++ (or **Continue** on the
[Autocal page](control.md#the-autocal-page)). It checks the move from the speakers' arrival times: if the
microphone seems not to have moved (under 0.15 ms of change) or, in five-position mode, to have moved too far (over
1.2 ms), it asks again, up to twice, and then goes on with a warning.

With seats, delays are geometry: no setting suits every seat, so the result is a compromise. The bass is what gains,
because a cut for a peak that every seat shares helps them all. The leave-one-out check (below) is stricter here, and
a wide spread of seats fails it more easily. The Autocal page starts only single and five; use the command for seats.

## What it proposes

| | How | Limits |
|---|---|---|
| **Delays** | Arrival time of each speaker relative to the front left. The speaker that arrives last is the reference; the others are delayed to meet it. Then everything is shifted so the smallest delay does not grow run after run. | Changes under 0.15 ms are ignored. The sub is measured and reported, but follows the front left's change; its own lag cannot be corrected here. |
| **Trims** | Level of each speaker from 500 Hz to 2 kHz, matched to the quietest speaker at ear height. | Trims are 0 dB or below: nothing is made louder. Changes under 1 dB are ignored. The sub's level (its knob) is left alone. |
| **Bass filters** | Cuts (peaking filters) added to the current bass filters, towards a [target](#bass-targets), between 30 and 250 Hz. Below 100 Hz it fits the average over positions; above 100 Hz only a peak most positions share (so a peak at one point is not cut). | Cut only: at most 8 filters in all, each at most -15 dB, Q at most 5 below 100 Hz and 6 above. Dips (nulls) are never filled. `--allow-boost` allows up to +3 dB with Q at most 2. |
| **Height speakers' tone** | The two height speakers against the average of the speakers at ear height, 170 Hz to 5 kHz, then their level from 300 Hz to 4 kHz. Only what both heights show at most positions. | At most 3 new cuts (Q at most 3, at most -8 dB each); a change near an existing tone filter adjusts that filter. Only for layouts with exactly two height speakers. |
| **Polarity** | For each speaker: would the sum with the others be louder (150–800 Hz) with it inverted? | **Reported only, never applied.** A warning names the speaker; check the wiring, then use linux-theater-dsp's `set-eq --invert=<name>`. |

With five positions or seats, the bass fit is checked by leaving each position out in turn: if a fit made from the
others does not help the one left out nearly as much, autocal refits with fewer, gentler filters. If that still fails,
the verdict is FAIL.

The proposal is written as `room.proposed.json` and, through linux-theater-dsp's `set-eq.py`, as a complete
CamillaDSP configuration, `config.proposed.yml`. If `set-eq.py` cannot be found, the run warns and there is nothing to
apply.

### Bass targets

Three built-in curves, chosen with `--target`:

| `--target` | Shape | Default for |
|---|---|---|
| `owner_hump` | A deliberate bass rise of `--hump-db` (20 dB by default) between about 45 and 90 Hz, tapering over an octave each side: the author's taste | the author's 5.1.2 layout |
| `house` | A gentle rise from 0 dB at 400 Hz to +5 dB at 100 Hz and below | every other layout |
| `flat` | Flat | |

There is no full-range target and no way yet to load your own.

## Verdicts and warnings

| Verdict | When |
|---|---|
| **FAIL** | A speaker is dead, or the bass fit failed the leave-one-position-out check. `apply` refuses it without `--force`. |
| **WARN** | Any warning, for example: a delay change over 1.5 ms or a trim change over 6 dB; a speaker that moved that much since the previous run; a polarity that looks inverted; a channel left out of the bass fit (40 Hz signal-to-noise under 20 dB); 40 Hz signal-to-noise under 30 dB anywhere; a microphone move that was not confirmed; a pilot chirp more than 1 ms off (a possible dropout); the repeated front-left sweep differing by more than 1 dB; no `config.proposed.yml`. |
| **PASS** | No warnings. |

These thresholds are reasoned guesses, not calibrated against listening or a second tool.

## Applying a proposal: trial, keep, rollback

```bash
autocal apply <run id>            # or `latest`; --trial-seconds N (default 60); --wait to stay until it ends
autocal keep
autocal rollback
```

`apply` refuses when: the run did not finish; it has no proposed configuration; it is simulated; its verdict is FAIL
(unless `--force`); another trial is still running. Otherwise it:

1. checks the proposal (and runs `camilladsp -c` on it, if CamillaDSP is installed);
2. backs up the live `~/.config/camilladsp/config.yml` and `room.json` into a new folder under
   `~/.local/share/autocal/backups/`;
3. installs the proposal, restarts CamillaDSP (`systemctl --user restart camilladsp.service`) and relinks it with
   linux-theater-dsp's `set-eq.py`; if that fails, it restores the backup at once;
4. starts the trial: a small background process puts the backup back when the time is up, unless `autocal keep` ran
   first.

`rollback` restores the **latest** backup at any time, trial or not. Because `set-eq.py` reads the live `room.json`,
the router's automatic profile switches keep the applied values afterwards.

From the [Autocal page](control.md#the-autocal-page) the same steps are **Apply**, **Keep it** and **Roll back now**.

!!! note "What has run on real hardware"
    The code marks the real-rig apply path (restart and relink) as untested on hardware. Since then the README records
    one real apply, forced, by the author (the five-position run of 2026-10-28), and no measurement after it. That is
    a record that it was applied, not that the result was checked.

## Checking an applied run

```bash
autocal verify <run id>
```

Measures again through the profile now live, at the centre and at a point 10 cm right and 10 cm forward that was not
in the fit, and grades each number PASS (within its limit), WARN (up to one and a half times it) or FAIL. It asks you
to move the microphone between the two. Multi-seat runs are verified at these two points only, not at every seat.

## Reports

Every finished run writes `report.html` in its folder: one self-contained page (no scripts, nothing fetched) with the
verdict, the per-speaker table, the bass curves against the target and the prediction after the change, the height
speakers against the bed, and the impulse responses. `autocal report <run id>` writes it again.

Every option is listed in [Commands](commands.md#autocal).
