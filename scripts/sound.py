"""Soft effects under the real voice, no music: sound.py reel.json voice.wav out.wav (voice: 48 kHz mono)"""
import json
import sys
import wave
import numpy as np

SR = 48000
d = json.load(open(sys.argv[1], encoding='utf-8'))
LEN = d['end'] + 2
N = int(LEN * SR)
fx = np.zeros((N, 2))
rng = np.random.default_rng(5)


def put(at, s, g=1., pan=0.):
    i = int(at * SR)
    if i < 0:
        s, i = s[-i:], 0
    s = s[:max(0, N - i)]
    fx[i:i + len(s)] += s[:, None] * g * np.sqrt([(1 - pan) / 2, (1 + pan) / 2])


def air(a, b, lo, hi, g, peak=.55, pan=0.):
    """A breath of filtered noise that swells and fades."""
    n = int((b - a) * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    s = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4), n)
    put(a, s / (np.abs(s).max() + 1e-9) * np.interp(np.linspace(0, 1, n), (0, peak, 1), (0, 1, 0)) ** 1.5, g, pan)


def knock(at, g=.5, pitch=1., pan=0.):
    t = np.arange(int(.16 * SR)) / SR
    put(at, (np.sin(2 * np.pi * (190 * pitch * t + 26 * (1 - np.exp(-t * 60)) * .05)) * np.exp(-t * 34) + .3 * np.sin(2 * np.pi * 900 * pitch * t) * np.exp(-t * 120)) * np.minimum(1, t / .002), g, pan)


def ring(at, freqs, tau, g, pan=0.):
    t = np.arange(int(3 * tau * SR)) / SR
    put(at, sum(a * np.sin(2 * np.pi * f * t + i) * np.exp(-t / tau * (1 + .35 * i)) for i, (f, a) in enumerate(freqs)) * np.minimum(1, t / .002), g, pan)


air(0, .5, 300, 1500, .1)
for i, s in enumerate(d['scenes']):
    if i:
        air(s['at'] - .3, s['at'] + .22, 300, 2200, .2, pan=.5 if i % 2 else -.5)
    for g in s['text']:
        for l in g['lines']:
            if l['tone'] == 'hero' and l['words']:
                knock(l['words'][0][0] - .04, .3, .9)
    o, h = s.get('object'), s.get('hit')
    if not o:
        continue
    if o == 'chain':
        knock(h, .7, .7)
        ring(h, ((1240, 1), (1973, .7), (3110, .5)), .16, .12)
        for k in range(9):
            ring(h + .12 + .055 * k, ((rng.uniform(2200, 5200), 1),), .05, .05, rng.uniform(-.8, .8))
    elif o == 'stairs':
        for k, n in enumerate((0, 2, 4, 7, 9, 12)):
            ring(h - .28 + .2 * k, ((523 * 2 ** (n / 12), 1), (1046 * 2 ** (n / 12), .3)), .22, .08, .5 - .2 * k)
    elif o == 'beads':
        for k in range(33):
            knock(h - .85 + .026 * k, .05, 4, np.sin(k / 5) * .7)
    elif o == 'flag':
        for k in range(12):
            air(h - 1.6 + .33 * k, h - 1.3 + .33 * k, 160, 900, .1, .3)
    elif o == 'tree':
        for k in range(16):
            air(h - 1.5 + .09 * k, h - 1.4 + .09 * k, 2600, 7500, .05, .3, rng.uniform(-.6, .6))
    elif o == 'candle':
        air(h - 2.6, h, 220, 900, .12)
        ring(h, ((1568, 1), (2637, .5), (3951, .3)), .55, .08)
    knock(h, .45, .75)
ring(d['end'] + .2, ((784, 1), (1175, .6), (1568, .4)), .5, .06)

w = wave.open(sys.argv[2])
assert w.getframerate() == SR and w.getnchannels() == 1
v = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
v = np.pad(v, (0, max(0, N - len(v))))[:N].copy()
e = int(d['end'] * SR)
v[e:] *= np.maximum(0, 1 - np.arange(N - e) / (.35 * SR))
k = np.hanning(SR // 6)
env = np.convolve(np.abs(v), k / k.sum(), 'same')
mix = np.tanh(fx * 1.1) * (1 - .5 * np.clip(env / .05, 0, 1))[:, None] + v[:, None]
mix *= 10 ** (-1.5 / 20) / max(1e-6, np.abs(mix).max())
o = wave.open(sys.argv[3], 'wb')
o.setnchannels(2)
o.setsampwidth(2)
o.setframerate(SR)
o.writeframes((mix * 32767).astype(np.int16).tobytes())
o.close()
