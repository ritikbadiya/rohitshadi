#!/usr/bin/env python3
"""
Cuts the site's background music from a long recording: one section, a short fade at each end
(so the loop on the site restarts smoothly), as a small AAC file that every phone plays.

    python tools/cut_music.py        assets/music/music.opus  ->  assets/music/wedding-music.m4a

The long source file stays on this laptop only (it is in .gitignore); only the cut is published.
To use a different part, change START / END below (minutes:seconds) and run again. The source's
clean song breaks (full silence) are at 3:37, 10:39, 17:55, 21:31, 32:18, 43:49, 47:36 and 53:55.
Needs PyAV (pip install av).
"""
import os

import av
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "music", "music.opus")
OUT = os.path.join(ROOT, "assets", "music", "wedding-music.m4a")

START = "0:00"          # the first two songs, ending on the song break at 10:38.6
END = "10:39"
FADE_IN = 0.6           # seconds
FADE_OUT = 1.5
BITRATE = 96_000        # AAC stereo: about 0.7 MB a minute; plenty for phone speakers
RATE = 48_000


def seconds(t):
    m, s = t.split(":")
    return int(m) * 60 + float(s)


def main():
    start, end = seconds(START), seconds(END)
    n_total = round((end - start) * RATE)
    n_in, n_out = round(FADE_IN * RATE), round(FADE_OUT * RATE)

    src = av.open(SRC)
    sin = src.streams.audio[0]
    if start > 0:
        src.seek(int(max(0, start - 2) / sin.time_base), stream=sin)
    resampler = av.AudioResampler(format="fltp", layout="stereo", rate=RATE)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    dst = av.open(OUT, "w", format="mp4", options={"movflags": "+faststart"})
    sout = dst.add_stream("aac", rate=RATE, layout="stereo")
    sout.bit_rate = BITRATE
    fifo = av.AudioFifo()

    done = 0            # samples written so far (counted from START)
    for frame in src.decode(sin):
        if frame.pts is None:
            continue
        t0 = float(frame.pts * sin.time_base)
        for f in resampler.resample(frame):
            a = f.to_ndarray()                               # (2, n) float32
            skip = max(0, round((start - t0) * RATE))        # drop the part before START
            t0 += a.shape[1] / RATE
            a = a[:, skip:]
            a = a[:, : n_total - done]
            if a.shape[1] == 0:
                continue
            idx = np.arange(done, done + a.shape[1])
            gain = np.minimum(1.0, np.minimum(idx / n_in, (n_total - idx) / n_out))
            a = np.ascontiguousarray(a * gain.astype(np.float32))
            out = av.AudioFrame.from_ndarray(a, format="fltp", layout="stereo")
            out.sample_rate = RATE
            out.pts = None
            fifo.write(out)
            done += a.shape[1]
            for chunk in iter(lambda: fifo.read(sout.frame_size or 1024), None):
                for pkt in sout.encode(chunk):
                    dst.mux(pkt)
        if done >= n_total:
            break
    rest = fifo.read()
    if rest is not None:
        for pkt in sout.encode(rest):
            dst.mux(pkt)
    for pkt in sout.encode(None):
        dst.mux(pkt)
    dst.close()
    src.close()
    print(f"wrote {os.path.relpath(OUT, ROOT)}: {START}-{END} ({done / RATE / 60:.1f} min), "
          f"{os.path.getsize(OUT) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
