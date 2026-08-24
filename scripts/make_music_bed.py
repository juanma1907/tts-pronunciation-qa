#!/usr/bin/env python3
"""Synthesise a continuous ambient music bed, offline (numpy only, no account needed).

Seedance clips arrive with uneven or missing ambience, so the ad ships with a bed under the whole
piece. Warm pad chords (Dm-Bb-F-C, crossfaded) + sub root + soft pulse + filtered air; global
fade-in/out and an endcard swell. Stereo, 44.1k, 16-bit.

Usage:
  python make_music_bed.py --dur 49.8 --out out/audio/bed.wav [--seed 7] [--bpm 72] [--swell-at 47]

Mix under the finished cut WITHOUT ducking the VO:
  ffmpeg -i cut.mp4 -i bed.wav -filter_complex "[1:a]volume=0.18[b];[0:a][b]amix=inputs=2:duration=first:normalize=0[a]" \
         -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k out.mp4
Then verify: per-5s-window RMS of the mix (expect -19..-24 dB everywhere, no silent window) and one
VO transcription over the bed (see tts-pronunciation-qa).
"""
import argparse
import wave

import numpy as np


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, required=True, help="bed length in seconds (= the ad's length)")
    ap.add_argument("--out", required=True, help="output wav path")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--bpm", type=float, default=72.0)
    ap.add_argument("--swell-at", type=float, default=None,
                    help="second to start the endcard swell (default: dur-2.8)")
    a = ap.parse_args()

    SR = 44100
    N = int(SR * a.dur)
    rng = np.random.default_rng(a.seed)

    CH = [
        [146.83, 220.00, 293.66, 349.23],   # Dm
        [116.54, 174.61, 233.08, 349.23],   # Bb
        [174.61, 261.63, 349.23, 440.00],   # F
        [130.81, 196.00, 293.66, 392.00],   # C
    ]
    seg = a.dur / 8
    pad = np.zeros(N)
    for i in range(8):
        s0 = int(i * seg * SR)
        s1 = min(N, int((i + 1) * seg * SR) + int(2.0 * SR))   # 2 s crossfade into next
        n = s1 - s0
        tt = np.arange(n) / SR
        env = np.clip(np.minimum(tt / 1.8, (n / SR - tt) / 1.8), 0, 1) ** 1.5
        for j, f in enumerate(CH[i % 4]):
            det = 1 + rng.uniform(-0.002, 0.002)
            amp = 0.22 if j < 2 else 0.13
            pad[s0:s1] += amp * np.sin(2 * np.pi * f * det * tt + rng.uniform(0, 6.28)) * env
            pad[s0:s1] += amp * 0.35 * np.sin(2 * np.pi * f * 2 * det * tt) * env  # airy octave

    sub = np.zeros(N)
    for i in range(8):
        f = CH[i % 4][0] / 2
        s0, s1 = int(i * seg * SR), min(N, int((i + 1) * seg * SR))
        tt = np.arange(s1 - s0) / SR
        env = np.clip(np.minimum(tt / 0.8, ((s1 - s0) / SR - tt) / 0.8 + 0.2), 0, 1)
        sub[s0:s1] += 0.30 * np.sin(2 * np.pi * f * tt) * env

    pulse = np.zeros(N)
    period = int(SR * 60 / a.bpm)
    for k in range(int(a.dur * a.bpm / 60) + 1):
        s0 = k * period
        if s0 >= N:
            break
        m = min(2200, N - s0)
        tp = np.arange(m) / SR
        pulse[s0:s0 + m] += 0.10 * np.sin(2 * np.pi * 120 * tp) * np.exp(-tp * 14)

    air = np.convolve(rng.standard_normal(N), np.ones(80) / 80, mode="same") * 0.015

    bed = pad + sub + pulse + air
    g = np.ones(N)
    g[: int(1.5 * SR)] = np.linspace(0, 1, int(1.5 * SR))
    g[-int(1.2 * SR):] = np.linspace(1, 0, int(1.2 * SR))
    sw = int((a.swell_at if a.swell_at is not None else max(0.0, a.dur - 2.8)) * SR)
    g[sw:] *= np.linspace(1.0, 1.6, N - sw)
    bed = bed * g
    bed = bed / np.max(np.abs(bed)) * 0.9
    stereo = np.stack([bed, bed * 0.98 + rng.standard_normal(N) * 0.004]).T

    w = wave.open(a.out, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(np.clip(stereo * 32767, -32768, 32767).astype("<i2").tobytes())
    w.close()
    print(f"bed -> {a.out} ({a.dur}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
