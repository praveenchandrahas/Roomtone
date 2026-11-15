#!/usr/bin/env python3
"""Tests for tools/realscenetest/analyze-realscene.py on synthetic scenes (no hardware, no recordings, no film audio)."""
import importlib.util
import os

import numpy as np
from scipy.signal import butter, sosfiltfilt

HERE = os.path.dirname(os.path.abspath(__file__))
FS = 48000
fails = 0


def check(name, cond, extra=""):
    global fails
    print(("PASS " if cond else "FAIL ") + name + ((" - " + str(extra)) if (extra and not cond) else ""))
    fails += (not cond)


sp = importlib.util.spec_from_file_location("realscene", os.path.join(HERE, "..", "tools", "realscenetest", "analyze-realscene.py"))
R = importlib.util.module_from_spec(sp)
sp.loader.exec_module(R)

rng = np.random.default_rng(3)
N = 30 * FS
t = np.arange(N) / FS


def lp(x, f, order=2):
    return sosfiltfilt(butter(order, f, btype="low", fs=FS, output="sos"), x)


def bp(x, lo, hi):
    return sosfiltfilt(butter(4, [lo, hi], btype="band", fs=FS, output="sos"), x)


# Dialogue: speech-band noise with syllable-like gaps. Score: bass bursts in the loud passages (like explosions) plus a steady
# quiet mid-band bed. Loud passages are the last 3 s of every 15 s (a fifth of the scene, like the script's "loudest 20 %"). In loud passages the score's mid band is as strong as the dialogue, as in an action scene (if dialogue dominated the total above 200 Hz the ratio could not move).
def scaled(x, rms):
    return x * rms / np.sqrt(np.mean(x ** 2))


gate = (np.sin(2 * np.pi * t / 6) > -0.3) & (lp(rng.standard_normal(N), 3) > -0.5 * lp(rng.standard_normal(N), 3).std())
syll = lp(gate.astype(float), 6)
dlg = scaled(bp(rng.standard_normal(N), 300, 3500) * syll, 0.05)                       # speech-band noise with syllable-like gaps
swell = 0.2 + 0.8 * ((t % 15) > 12)
loud_pass = (t % 15) > 12
bass = scaled(bp(rng.standard_normal(N), 30, 120), 0.3) * np.where(loud_pass, 1.0, 0.05)
mids = scaled(bp(rng.standard_normal(N), 200, 2000), 0.06) * swell
score = bass + mids
mix = dlg + score


def room(bass_gain_db=0.0, dlg_loss_in_loud_db=0.0):
    """A pretend rig: a bass boost below ~120 Hz, and optionally less dialogue whenever the score swells."""
    boost = lp(score, 120) * (10 ** (bass_gain_db / 20) - 1)
    d = dlg * 10 ** (-dlg_loss_in_loud_db * (swell > 0.5) / 20)
    return d + score + boost


def mic_of(sig, pad_s=7.0):
    pad = int(pad_s * FS)
    noise = rng.standard_normal(N + 2 * pad) * 1e-4
    out = noise.copy(); out[pad:pad + N] += sig
    return out


def run(sig):
    return R.analyse(dlg, mix, mic_of(sig), FS, 200.0)


def loud_active(r, key):
    return R.stats(r[key]["delta"], r["loud"], r["active"], np.ones(len(r["loud"]), bool))["loud_active"]


r0 = run(room())
check("scene start found despite 7 s of lead-in", abs(r0["lag_s"] - 7.0) < 0.02, r0["lag_s"])
check("a faithful room reads 0 in the mix readings (full-band and above 200 Hz)", abs(loud_active(r0, "mix_full")) < 1.0 and abs(loud_active(r0, "mix_hp")) < 1.0, (loud_active(r0, "mix_full"), loud_active(r0, "mix_hp")))
print("note: stem reading of a faithful room, loud/active:", round(loud_active(r0, "stem_full"), 1), round(loud_active(r0, "stem_hp"), 1), "(not 0 by design: the room's speech band holds the score too)")

r1 = run(room(bass_gain_db=15))
f1, h1 = loud_active(r1, "mix_full"), loud_active(r1, "mix_hp")
check("a bass boost lowers the full-band reading by several dB", f1 < -3, f1)
check("...but not the reading with the total taken above 200 Hz", h1 > -1.5, h1)

# the self-check: pretend rooms built from the source itself. Its baseline (no dialogue loss) must equal what a faithful room reads.
k, corr, pr = R.probe(dlg, mix, FS, 200.0)
check("probe: the dialogue share of the mix is estimated close to 1 for this scene", abs(k - 1.0) < 0.05, k)
check("probe: baseline mix reading is 0", abs(pr[0.0]["mix_hp"]) < 0.5, pr[0.0])
check("probe: baseline stem reading equals a faithful room's stem reading", abs(pr[0.0]["stem_hp"] - loud_active(r0, "stem_hp")) < 0.7, (pr[0.0]["stem_hp"], loud_active(r0, "stem_hp")))
check("probe: the readings move less than 2 dB for a 12 dB dialogue loss (the blind spot the report warns about)",
      max(abs(pr[12.0]["mix_hp"] - pr[0.0]["mix_hp"]), abs(pr[12.0]["stem_hp"] - pr[0.0]["stem_hp"])) < 2.0, pr)

try:
    R.analyse(dlg, mix, mic_of(room(), pad_s=0.0)[: N // 2], FS, 200.0)
    check("a recording that cuts the scene short is refused", False)
except ValueError:
    check("a recording that cuts the scene short is refused", True)

pk, n, times = R.clip_times(np.concatenate([np.zeros(FS), np.full(10, 0.5), np.zeros(FS), np.full(5, 0.5), np.zeros(FS)]), 0, FS)
check("clipped samples are counted and located", n == 15 and len(times) == 2, (n, times))
print("FAILED" if fails else "ALL PASS")
raise SystemExit(1 if fails else 0)
