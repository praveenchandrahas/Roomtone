#!/usr/bin/env python3
"""Real-scene dialogue test: does the speech band keep its place in a real film scene between the film's own tracks and the room?

    python3 -I analyze-realscene.py REF_DIALOGUE.wav REF_MIX.wav MIC.wav [--hp=200] [--mic-cal=FILE|none] [--out=report.png|none]

REF_DIALOGUE: the scene's dialogue on its own (mono or stereo, mixed down to mono here). REF_MIX: the same scene's full mix, same start
and length. MIC: the recording at the seat of the scene played through the rig. It may start earlier and end later; the scene is found by
matching the speech-band envelope. The microphone calibration (tools/miccal.py) is applied to MIC only.

For every moment it asks how large the speech band (500 Hz-4 kHz) is compared with the rest of the sound, for the source and for the room,
and normalises each curve to its own median over the dialogue-active frames (where the stem is audible) so only CHANGES in balance remain. "room minus source" below zero means the speech band lost
ground to the rest on its way through the rig. Two sources are compared, because they answer different questions:

  mix   the speech band of the full mix against its total. Same quantity as the room's, so a faithful rig reads 0. This is the clean one.
  stem  the dialogue stem's speech band against the mix's total (the dialogue-focused form). The room's speech band also holds the score's
        mid band, which the stem does not, so a faithful rig does NOT read 0 here: use it for the shape of the curves, not as a verdict.

Each is taken with the total full-band ("as authored") and with the total only above --hp Hz (default 200). A deliberate bass hump raises
the full-band total in loud passages and pulls the first reading down whatever the dialogue does; the second leaves the bass out.
"""
import os
import sys
from math import gcd

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, correlate, resample_poly, sosfiltfilt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import miccal  # noqa: E402

FS = 48000
SPEECH = (500, 4000)
ENV_LP = 25.0
ACTIVE_DB = 30.0        # a frame is "dialogue-active" when the stem is within 30 dB of its 95th-percentile level
CLIP_FRAC = 0.99        # samples within 1 % of the recording's peak are counted as at the ceiling


def read_wav(path):
    """Read a WAV as float samples in [-1, 1], shape (n, channels), plus its rate (scipy only, no extra packages)."""
    s, x = wavfile.read(path)
    if x.ndim == 1:
        x = x[:, None]
    if x.dtype.kind == "i":
        x = x.astype(np.float64) / float(np.iinfo(x.dtype).max + 1)
    elif x.dtype.kind == "u":
        x = (x.astype(np.float64) - 128.0) / 128.0
    else:
        x = x.astype(np.float64)
    return x, s


def load_mono(path, fs=FS, cal=True):
    x, s = read_wav(path)
    x = x.mean(axis=1)
    if s != fs:
        g = gcd(int(s), fs)
        x = resample_poly(x, fs // g, int(s) // g)
    return miccal.apply(x, fs) if cal else x


def bandpass(x, lo, hi, fs=FS):
    return sosfiltfilt(butter(4, [lo, min(hi, fs / 2 * 0.95)], btype="band", fs=fs, output="sos"), x)


def highpass(x, f, fs=FS):
    return sosfiltfilt(butter(4, f, btype="high", fs=fs, output="sos"), x)


def envelope(x, fs=FS, lp=ENV_LP):
    return np.sqrt(np.maximum(sosfiltfilt(butter(2, lp, btype="low", fs=fs, output="sos"), x ** 2), 0))


def ratio_db(band, total, fs=FS):
    eb, et = envelope(band, fs), envelope(total, fs)
    fb, ft = max(eb.max() * 1e-3, 1e-9), max(et.max() * 1e-3, 1e-9)
    return np.clip(20 * np.log10(np.maximum(eb, fb) / np.maximum(et, ft)), -40, 40)


def find_scene(dlg_band, mic_band, fs=FS):
    """Start of the scene in the recording (samples) and how clearly it was found (best peak over the best one away from it)."""
    ed, em = envelope(dlg_band, fs), envelope(mic_band, fs)
    ed, em = ed - ed.mean(), em - em.mean()
    c = correlate(em, ed, mode="full")
    k = int(c.argmax())
    guard = int(0.5 * fs)
    rest = np.concatenate([c[:max(k - guard, 0)], c[k + guard:]])
    clarity = float(c[k] / max(rest.max(), 1e-12)) if len(rest) else float("inf")
    return k - (len(ed) - 1), clarity


def stats(delta, loud, active, clipfree):
    def med(m):
        return float(np.median(delta[m])) if m.any() else float("nan")
    return {"median": med(np.ones_like(loud)), "loud": med(loud), "loud_active": med(loud & active),
            "quiet_active": med(~loud & active), "worst10": float(np.percentile(delta, 10)),
            "loud_active_clipfree": med(loud & active & clipfree), "loud_active_s": float((loud & active).sum()) / FS}


def analyse(dlg, mix, mic, fs=FS, hp=200.0):
    """dlg, mix, mic: mono float arrays at fs (mic already calibrated). Returns the four readings (mix/stem x full/hp) and the masks."""
    n = min(len(dlg), len(mix))
    dlg, mix = dlg[:n], mix[:n]
    db = bandpass(dlg, *SPEECH, fs)
    mb_full = bandpass(mic, *SPEECH, fs)
    lag, clarity = find_scene(db, mb_full, fs)
    if lag < 0 or lag + n > len(mic):
        raise ValueError(f"the scene falls outside the recording (start {lag / fs:.2f} s, recording {len(mic) / fs:.1f} s): record with lead-in and tail")
    m, mb = mic[lag:lag + n], mb_full[lag:lag + n]
    ed = envelope(db, fs)
    active = ed > np.percentile(ed, 95) * 10 ** (-ACTIVE_DB / 20)
    tot = envelope(m, fs)
    loud = tot > np.percentile(tot, 80)
    out = {"lag": lag, "lag_s": lag / fs, "clarity": clarity, "n": n, "active": active, "loud": loud, "t": np.arange(n) / fs}
    mixb = bandpass(mix, *SPEECH, fs)
    for tag, (src_total, room_total) in {"full": (mix, m), "hp": (highpass(mix, hp, fs), highpass(m, hp, fs))}.items():
        rr = ratio_db(mb, room_total, fs)
        rr = rr - np.median(rr[active])            # each curve is normalised to its own median over the dialogue-active frames
        for kind, band in (("mix", mixb), ("stem", db)):
            rs = ratio_db(band, src_total, fs)
            rs = rs - np.median(rs[active])
            out[f"{kind}_{tag}"] = {"src": rs, "room": rr, "delta": rr - rs}
    return out


def probe(dlg, mix, fs=FS, hp=200.0, losses=(0.0, 6.0, 12.0)):
    """How much could this scene show? Builds pretend rooms out of the SOURCE: the mix with the dialogue turned down by `loss` dB during its loudest
    20 %, and reads them with the same analysis. The dialogue's share of the mix is estimated by regression (mix ~ k * stem), so this is approximate.
    Loss 0 is the baseline of a perfectly faithful rig. Returns (k, correlation, {loss: {reading: dB}})."""
    n = min(len(dlg), len(mix))
    dlg, mix = dlg[:n], mix[:n]
    k = float((mix * dlg).sum() / (dlg * dlg).sum())
    corr = float(np.corrcoef(mix, dlg)[0, 1])
    rest = mix - k * dlg
    tot = envelope(mix, fs)
    loud = tot > np.percentile(tot, 80)
    pad = np.zeros(int(9 * fs))
    out = {}
    for loss in losses:
        fake = rest + k * dlg * np.where(loud, 10 ** (-loss / 20), 1.0)
        r = analyse(dlg, mix, np.concatenate([pad, fake, pad]), fs, hp)
        out[loss] = {key: stats(r[key]["delta"], r["loud"], r["active"], np.ones(n, bool))["loud_active"] for key in ("mix_full", "mix_hp", "stem_full", "stem_hp")}
    return k, corr, out


def clip_times(raw, lag, fs=FS):
    """(peak, number of samples at the ceiling, scene seconds where they are)."""
    pk = float(np.abs(raw).max())
    idx = np.where(np.abs(raw) >= CLIP_FRAC * pk)[0]
    return pk, len(idx), np.unique(np.round((idx - lag) / fs, 0))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    if len(args) != 3:
        sys.exit(__doc__)
    hp = float(opt.get("hp", 200))
    dlg, mix = load_mono(args[0], cal=False), load_mono(args[1], cal=False)
    raw_mic, _ = read_wav(args[2])
    mic = load_mono(args[2])
    try:
        r = analyse(dlg, mix, mic, FS, hp)
    except ValueError as e:
        sys.exit(str(e))
    n, t = r["n"], r["t"]
    pk, nclip, ctimes = clip_times(raw_mic.mean(axis=1), r["lag"])
    clipfree = np.ones(n, bool)
    for c in ctimes:
        clipfree &= np.abs(t - c) > 1.0
    clipfree &= t > 3.5                            # the first seconds may hold little dialogue, so their ratios mean little
    lines = []
    P = lines.append
    P(f"Scene {n / FS:.1f} s found in the recording at {r['lag_s']:.2f} s (match clarity {r['clarity']:.1f}x; below about 1.3 the match is doubtful)")
    P(f"Mic peak {pk:.3f} of full scale; {nclip} samples within 1 % of it" + (f", near scene seconds {', '.join(f'{c:.0f}' for c in ctimes[:8])}" if nclip else ""))
    P(f"'dialogue-active' frames: stem within {ACTIVE_DB:.0f} dB of its loud level. 'loudest 20 %' = the loudest 20 % of the room recording.\n")
    keys = ("mix_full", "mix_hp", "stem_full", "stem_hp")
    res = {k: stats(r[k]["delta"], r["loud"], r["active"], clipfree) for k in keys}
    P(f"{'room minus source, dB':<38}{'mix':>22}{'stem':>22}")
    P(f"{'total taken:':<38}{'full':>11}{'>' + format(hp, 'g') + ' Hz':>11}{'full':>11}{'>' + format(hp, 'g') + ' Hz':>11}")
    for lab, key in (("median, all frames", "median"), ("loudest 20 %", "loud"), ("loudest 20 %, dialogue-active", "loud_active"),
                     ("   same, away from clipped samples", "loud_active_clipfree"), ("quieter 80 %, dialogue-active", "quiet_active"),
                     ("worst 10 % of frames", "worst10")):
        P(f"{lab:<38}" + "".join(f"{res[k][key]:>+11.1f}" for k in keys))
    P(f"\n(dialogue-active loud frames: {res['mix_full']['loud_active_s']:.1f} s)")
    f_, h_ = res["mix_full"]["loud_active"], res["mix_hp"]["loud_active"]
    P("\nReading (from the 'mix' columns, loudest 20 %, dialogue-active):")
    if h_ < -2:
        P(f"  The speech band loses {-h_:.1f} dB to the rest of the sound in loud passages even with the bass left out of the total. The cause cannot be told")
        P("  from this test (masking by the score, the room, or the speakers compressing): play the dialogue stem alone at the same volume and compare levels.")
    elif f_ < -2:
        P(f"  Above {hp:g} Hz the speech band keeps its balance in loud passages ({h_:+.1f} dB). The full-band dip ({f_:+.1f} dB) is low-frequency energy the room adds (bass tuning).")
    else:
        P(f"  The speech band keeps its balance in loud passages, with or without the bass in the total ({f_:+.1f} / {h_:+.1f} dB).")
    k, corr, pr = probe(dlg, mix, FS, hp)
    base, l6, l12 = pr[0.0], pr[6.0], pr[12.0]
    P(f"\nSelf-check on this scene (pretend rooms built from the source; dialogue share estimated as {k:.2f} x stem, correlation {corr:.2f}, so approximate):")
    P(f"  a perfectly faithful rig would read: mix {base['mix_hp']:+.1f} dB, stem {base['stem_hp']:+.1f} dB (above {hp:g} Hz, loudest 20 %, dialogue-active)")
    P(f"  dialogue turned down 6 dB in loud passages:  mix {l6['mix_hp']:+.1f}, stem {l6['stem_hp']:+.1f};  12 dB: mix {l12['mix_hp']:+.1f}, stem {l12['stem_hp']:+.1f}")
    power = max(abs(l12["mix_hp"] - base["mix_hp"]), abs(l12["stem_hp"] - base["stem_hp"]))
    if power < 2:
        P(f"  A 12 dB dialogue loss moves the readings by only {power:.1f} dB: THIS SCENE CANNOT SHOW DIALOGUE LOSS. The readings above are about spectral balance")
        P("  (and which part of a dip is bass); they say nothing either way about whether dialogue is reproduced. For that, record the dialogue stem and the rest")
        P("  of the mix separately through the rig.")
    P(f"  Stem reading minus faithful baseline: {res['stem_hp']['loud_active'] - base['stem_hp']:+.1f} dB (the stem reading is only meaningful relative to that baseline).")
    P("Limits: one scene, one seat, one mic position; the 2 dB mark is a rule of thumb, not a standard.")
    print("\n".join(lines))
    out = opt.get("out", "realscene-report.png")
    if out.lower() != "none":
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError:
            print("Chart skipped: matplotlib is not installed (use --out=none to silence this).")
            return
        fig, ax = plt.subplots(2, 1, figsize=(12, 6.4), sharex=True)
        ax[0].plot(t, r["mix_hp"]["src"], label=f"source: mix speech band vs total above {hp:g} Hz", alpha=.8)
        ax[0].plot(t, r["mix_hp"]["room"], label="room (as heard)", alpha=.8)
        ax[0].set_ylabel("speech band vs total, dB\n(median-normalised)"); ax[0].legend(loc="upper right"); ax[0].grid(alpha=.3)
        ax[1].plot(t, r["mix_full"]["delta"], color="#bbbbbb", lw=.8, label="room - mix, full-band total")
        ax[1].plot(t, r["mix_hp"]["delta"], color="firebrick", lw=.9, label=f"room - mix, total above {hp:g} Hz")
        ax[1].axhline(0, color="k", lw=.5)
        ax[1].fill_between(t, -30, 30, where=r["loud"], color="orange", alpha=.15, label="loudest 20 % of the room recording")
        for c in ctimes:
            ax[1].axvline(c, color="purple", ls=":", lw=1)
        ax[1].set_ylim(-25, 25); ax[1].set_ylabel("dB"); ax[1].set_xlabel("scene time, s"); ax[1].legend(loc="upper right", fontsize=8); ax[1].grid(alpha=.3)
        fig.suptitle("Speech-band balance: mix against room (purple dotted = clipped microphone samples)", fontsize=10)
        fig.tight_layout(); fig.savefig(out, dpi=130)
        print(f"Chart: {out}")


if __name__ == "__main__":
    main()
