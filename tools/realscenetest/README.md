# Real-scene test: where does a dip in a real film scene come from?

Takes a real scene, its dialogue stem and its full mix, and the recording of that scene played through the rig, and compares the balance of
the speech band (500 Hz-4 kHz) against the rest of the sound, moment by moment, as authored and as heard at the seat.

**What it can tell you:** whether the speech band loses ground to the rest of the sound in loud passages, and how much of that is low-frequency
energy that the room (for example a deliberate bass hump) adds to the total. **What it cannot tell you: whether dialogue is reproduced.** The
microphone hears the sum of everything, so a loss that affects only the dialogue barely moves these readings; the report's self-check
measures that blind spot on your own scene (see "Self-check"). Use `tools/dialoguetest/` for dialogue itself.

## Files you need

| File | What |
|---|---|
| `ref_dialogue.wav` | The scene's dialogue on its own, mono or stereo (mixed down to mono). How it was made is up to you; the author's run used a mono stem of a decoded track and does not record how it was isolated. |
| `ref_mix.wav` | The same scene's full mix (two channels in the author's run), same start and length. Any consistent downmix will do. |
| `MIC.wav` | A recording at the seat of the scene played through the rig, with some lead-in and tail. Same capture level as the other tests (`scripts/rec.sh`). |

Recordings of film audio are **not** committed to this repository (`*.wav` is in `.gitignore`).

## Run

    python3 -I analyze-realscene.py ref_dialogue.wav ref_mix.wav mic.wav [--hp=200] [--mic-cal=FILE|none] [--out=report.png|none]

The microphone calibration (`tools/miccal.py`) is applied to `MIC.wav` only (the references are digital). It changes the result by
about 0.1 dB, because its +-2 dB corrections largely cancel in a ratio. `--mic-cal=none` switches it off.

## What it reports

Four readings of "room minus source" (dB; below zero means the speech band lost ground), each for the loudest 20 % of the room recording,
over the frames where the dialogue is audible ("dialogue-active"):

| Column | Source side | Total taken |
|---|---|---|
| mix, full | speech band of the full mix against its full-band total | all frequencies |
| mix, >200 Hz | same | only above `--hp` Hz |
| stem, full | the dialogue stem's speech band against the mix's total | all frequencies |
| stem, >200 Hz | same | only above `--hp` Hz |

* The **mix** columns compare like with like (the room's speech band also holds the score's mid band), so a faithful rig reads 0.
* The **stem** columns do not: the room's speech band includes the score and the stem's does not, so even a perfect rig reads below 0.
  Read them only against the faithful baseline given in the self-check.
* **Full against >200 Hz**: a deliberate bass hump raises the total in loud passages and pulls the full-band reading down whatever the
  dialogue does. If the dip mostly vanishes above 200 Hz, it was bass.
* Frames near clipped microphone samples are reported separately; the first 3.5 s of a scene are left out of that line.

## Self-check

Builds pretend rooms out of the source itself (the mix with the dialogue stem turned down 0, 6 and 12 dB in its loudest 20 %; the stem's
share of the mix is estimated by regression, so approximate) and reads them with the same analysis. It gives the reading of a perfectly
faithful rig (the baseline) and shows how far a real dialogue loss would move each reading. If a 12 dB loss moves them by less than 2 dB,
the report says the scene cannot show dialogue loss. On the author's run it could not.

## Run on the author's rig (2026-11-15; one scene from a film chosen because its mix buries dialogue under the score)

Microphone calibration applied. 60 s scene, found in the recording at 9.05 s; mic peak 0.496 of full scale with 649 samples at the ceiling
(near scene seconds 41 and 49; leaving those windows out changes the readings by 0.2 dB or less).

| Room minus source, loudest 20 %, dialogue-active | mix, full | mix, >200 Hz | stem, full | stem, >200 Hz |
|---|---:|---:|---:|---:|
| as measured | -5.1 dB | +0.1 dB | -6.7 dB | -1.8 dB |
| faithful-rig baseline (self-check) | 0.0 | 0.0 | | -2.7 dB |

* About 5 dB of the dip in loud passages comes from low-frequency energy: it disappears when the total is taken above 200 Hz. That matches the
  bass tuning (`drone2`, bass hump kept on purpose).
* Above 200 Hz the speech band keeps its balance (+0.1 dB). The stem reading of -1.8 dB is 0.9 dB better than the baseline of a perfect rig;
  the earlier reading of the stem curve as a loss of about 2 dB came from the method, not the rig.
* The self-check shows the test cannot see dialogue loss on this scene: turning the source's dialogue down 12 dB in loud passages moves the mix
  reading by 0.0 dB and the stem reading by 1.0 dB. **Nothing in this run says anything for or against dialogue reproduction.**

## Limits

One scene, one seat, one microphone position; a 60 s excerpt. The 2 dB mark used in the wording is a rule of thumb, not a standard.
Mono mix-down of both references; the dialogue stem and the mix are not level-matched (both curves are normalised to their own median, so
only changes in balance count). The self-check's pretend rooms are built from an estimated dialogue share (regression of the mix on the
stem, correlation 0.41 on the author's scene), so its numbers are approximate.
Checked on synthetic scenes in `tests/test_realscene.py` and on the author's recording; not validated against anyone else's room.
