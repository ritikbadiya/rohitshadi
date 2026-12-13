#!/usr/bin/env python3
"""
Synthesises the site's background music: a soft shehnai-style alaap in Raga Yaman over a
tanpura drone, as a seamless loop. Royalty-free because it is generated here.

    python tools/make_music.py            -> assets/music/shehnai.wav

To use a real recording instead, put an .mp3 in assets/music/ and set MUSIC in tools/build.py.
"""
import os

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, lfilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "music", "shehnai.wav")

SR = 16000
SA = 293.66                      # tonic (D4)
CYCLE = 4.4                      # tanpura cycle: Pa Sa Sa Sa(low), 1.1 s apart
LOOP = CYCLE * 9                 # 39.6 s loop
rng = np.random.default_rng(7)

# Raga Yaman phrases: (semitones from Sa or None for rest, seconds)
PHRASES = [
    [(-1, 1.0), (2, .8), (4, 2.4), (None, .4)],
    [(2, .6), (4, .6), (6, .8), (4, 1.5), (2, .8), (0, 2.6), (None, .6)],
    [(-1, .6), (2, .6), (4, .8), (6, .6), (7, 2.2), (None, .4)],
    [(6, .5), (9, .8), (11, .8), (12, 2.8), (None, .5)],
    [(11, .6), (14, .8), (12, 1.0), (11, .6), (9, .8), (7, 2.0), (None, .4)],
    [(6, .6), (4, .8), (2, .8), (4, .6), (2, .6), (0, 3.2)],
]
MELODY_START = 1.1               # a moment of tanpura before the shehnai enters


def melody(n):
    t = np.arange(n) / SR
    target = np.full(n, np.log2(SA))
    amp = np.zeros(n)
    vib_depth = np.zeros(n)
    pos = MELODY_START
    for phrase in PHRASES:
        start_phrase = pos
        notes = [(s, d) for s, d in phrase]
        total = sum(d for s, d in notes if s is not None)
        for semis, dur in notes:
            i0, i1 = int(pos * SR), min(n, int((pos + dur) * SR))
            if semis is not None:
                target[i0:i1] = np.log2(SA) + semis / 12
                # vibrato grows on held notes
                local = (np.arange(i1 - i0) / SR)
                vib_depth[i0:i1] = np.clip((local - .35) / .7, 0, 1) * (.22 if dur > 1.2 else .08)
                # phrase envelope: attack at phrase start, gentle swell, release at phrase end
                ph_t = (np.arange(i0, i1) / SR) - start_phrase
                env = np.clip(ph_t / .14, 0, 1)
                ph_left = (start_phrase + total) - (np.arange(i0, i1) / SR)
                env *= np.clip(ph_left / .35, 0, 1)
                env *= .82 + .18 * np.sin(np.pi * np.clip(local / max(dur, .1), 0, 1))
                amp[i0:i1] = env
            else:
                # hold the previous pitch through rests
                target[i0:i1] = target[i0 - 1] if i0 > 0 else target[i0]
            pos += dur
    # forward-fill pitch after the last phrase
    last = int(pos * SR)
    if last < n:
        target[last:] = target[last - 1]
    # glides (meend): smooth the pitch in log-frequency space
    a = np.exp(-1 / (0.045 * SR))
    logf = lfilter([1 - a], [1, -a], target - target[0]) + target[0]
    vib = vib_depth * np.sin(2 * np.pi * 5.3 * t + .6 * np.sin(2 * np.pi * .23 * t)) / 12
    f = 2 ** (logf + vib)
    phase = 2 * np.pi * np.cumsum(f) / SR
    sig = np.zeros(n)
    for h in range(1, 16):
        fh = h * f
        alive = fh < SR * .47
        w = h ** -.55 * (1 + 1.5 * np.exp(-((fh - 1250) / 520) ** 2) + .8 * np.exp(-((fh - 2700) / 750) ** 2))
        bright = amp ** (.25 * (h - 1) / 14)            # softer notes are less bright
        sig += np.where(alive, w * bright * np.sin(h * phase + rng.uniform(0, 6.28)), 0)
    breath = lfilter(*butter(2, [1800 / (SR / 2), 4200 / (SR / 2)], "band"), rng.standard_normal(n))
    sig = sig * amp + .035 * breath * amp
    sig = lfilter(*butter(2, 5200 / (SR / 2)), sig)       # keep it soft
    return sig / (np.max(np.abs(sig)) + 1e-9)


def pluck(freq, length):
    n = int(length * SR)
    N = int(round(SR / freq))
    exc = lfilter(*butter(1, 3000 / (SR / 2)), rng.uniform(-1, 1, N))
    x = np.zeros(n)
    x[:N] = exc
    a = np.zeros(N + 2)
    a[0], a[N], a[N + 1] = 1, -.4985, -.4985
    y = lfilter([1], a, x)
    y = np.tanh(2.2 * y) * .7 + .3 * y                    # a little jawari buzz
    return y * np.exp(-np.arange(n) / SR / 2.6)


def tanpura(n):
    out = np.zeros(n + int(5 * SR))
    pattern = [SA * 2 ** (-5 / 12), SA, SA, SA / 2]       # Pa (low), Sa, Sa, Sa (low)
    k = 0
    t = 0.0
    while t < LOOP - 1e-6:
        f = pattern[k % 4] / 2
        y = pluck(f, 4.8) + .6 * pluck(f * 1.0015, 4.8)
        i = int(t * SR)
        out[i:i + len(y)] += y
        t += CYCLE / 4
        k += 1
    tail = out[n:]
    out = out[:n]
    out[:len(tail)] += tail                                # wrap ringing strings for a seamless loop
    out = lfilter(*butter(1, 60 / (SR / 2), "high"), out)
    return out / (np.max(np.abs(out)) + 1e-9)


def reverb(sig, seconds=1.4, wet=.22):
    m = int(seconds * SR)
    ir = rng.standard_normal(m) * np.exp(-np.arange(m) / SR / (seconds / 5))
    ir = lfilter(*butter(1, 3500 / (SR / 2)), ir)
    ir /= np.sqrt(np.sum(ir ** 2))
    tail = fftconvolve(sig, ir)
    looped = tail[:len(sig)].copy()
    looped[:len(tail) - len(sig)] += tail[len(sig):]      # circular, so the loop point is seamless
    return (1 - wet) * sig + wet * looped / (np.max(np.abs(looped)) + 1e-9) * np.max(np.abs(sig))


def main():
    n = int(LOOP * SR)
    mix = .72 * melody(n) + .6 * tanpura(n)
    mix = reverb(mix)
    mix = mix / np.max(np.abs(mix)) * .8
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wavfile.write(OUT, SR, (mix * 32767).astype(np.int16))
    print(f"wrote {os.path.relpath(OUT, ROOT)}  ({LOOP:.0f} s, {os.path.getsize(OUT) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
