"""小さなシンセ＆シーケンサー（numpy）。曲のスクリプトから使う。"""
import numpy as np, subprocess, os
from scipy.signal import fftconvolve, butter, sosfilt

SR = 44100

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

def env(n, a, d, s, r, sr=SR):
    """ADSR（秒）。n はノートの長さ（サンプル）、r はそのあとに足す"""
    a, d, r = int(a * sr), int(d * sr), int(r * sr)
    total = n + r
    e = np.full(total, s, dtype=float)
    a = max(1, min(a, n)); e[:a] = np.linspace(0, 1, a)
    dd = max(1, min(d, n - a)) if n - a > 0 else 1
    if n - a > 0: e[a:a + dd] = np.linspace(1, s, dd)
    e[n:] = s * np.exp(-np.linspace(0, 6, r)) if r > 0 else e[n:]
    return e

class Track:
    def __init__(self, seconds):
        self.L = np.zeros(int(seconds * SR) + SR * 6)
        self.R = np.zeros_like(self.L)
    def add(self, sig, t, pan=0.0, gain=1.0):
        i = int(t * SR); j = min(len(self.L), i + len(sig))
        sig = sig[:j - i] * gain
        self.L[i:j] += sig * np.sqrt((1 - pan) / 2)
        self.R[i:j] += sig * np.sqrt((1 + pan) / 2)

def lowpass(x, f, order=2):
    return sosfilt(butter(order, f / (SR / 2), output="sos"), x)
def highpass(x, f, order=2):
    return sosfilt(butter(order, f / (SR / 2), btype="high", output="sos"), x)
def bandpass(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="band", output="sos"), x)

# ---------------- 楽器 ----------------
def pluck(m, dur, bright=0.5, seed=0):
    """カープラス・ストロング（ギター・ハープっぽい）"""
    f = mtof(m); N = int(SR / f); n = int(SR * (dur + 1.2))
    rng = np.random.default_rng(seed)
    buf = rng.uniform(-1, 1, N)
    buf = lowpass(np.concatenate([buf] * 3), 1500 + bright * 6000)[N:2 * N]
    out = np.zeros(n + N + 1); out[:N] = buf
    damp = 0.4985 + 0.0013 * bright
    for k in range(N, n, N):
        prev = out[k - N:k + 1]
        seg = damp * (prev[:-1] + prev[1:])
        e = min(n, k + N); out[k:e] = seg[:e - k]
    out = out[:n]
    rel = int(SR * dur)
    out[rel:] *= np.exp(-np.linspace(0, 5, n - rel))
    return out * 0.6

def flute(m, dur, vib=0.006, breath=0.05, seed=0):
    f = mtof(m); n = int(SR * dur); r = 0.12
    tt = np.arange(n + int(r * SR)) / SR
    vibr = 1 + vib * np.sin(2 * np.pi * 5.2 * tt) * np.clip((tt - 0.25) / 0.3, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * vibr) / SR
    x = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
    rng = np.random.default_rng(seed)
    x += breath * bandpass(rng.standard_normal(len(tt)), f * 0.8, min(f * 4, 15000))
    return x * env(n, 0.04, 0.15, 0.8, r) * 0.45

def bell(m, dur):
    """FM のベル（キラキラ）"""
    f = mtof(m); n = int(SR * (dur + 1.5)); tt = np.arange(n) / SR
    idx = 2.2 * np.exp(-tt * 3)
    x = np.sin(2 * np.pi * f * tt + idx * np.sin(2 * np.pi * f * 3.5 * tt))
    return x * np.exp(-tt * 2.2) * 0.25

def pad(notes, dur, bright=1800, seed=0):
    n = int(SR * dur); r = 1.2
    tt = np.arange(n + int(r * SR)) / SR
    x = np.zeros_like(tt); rng = np.random.default_rng(seed)
    for m in notes:
        for det in (-0.07, 0.0, 0.07):
            f = mtof(m + det)
            ph = rng.uniform(0, 2 * np.pi)
            # やわらかいノコギリ（倍音を数本だけ）
            for h in range(1, 7):
                x += np.sin(2 * np.pi * f * h * tt + ph * h) / h ** 1.3
    x = lowpass(x, bright, 2)
    return x * env(n, 0.6, 0.5, 0.85, r) * 0.035

def bass(m, dur):
    f = mtof(m); n = int(SR * dur); r = 0.08
    tt = np.arange(n + int(r * SR)) / SR
    x = np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt) + 0.1 * np.sin(6 * np.pi * f * tt)
    return x * env(n, 0.01, 0.25, 0.7, r) * 0.38

def kick(level=1.0):
    n = int(SR * 0.35); tt = np.arange(n) / SR
    f = 50 + 70 * np.exp(-tt * 35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) * 0.6 * level

def shaker(level=1.0, seed=0):
    n = int(SR * 0.09); rng = np.random.default_rng(seed)
    x = highpass(rng.standard_normal(n), 6000)
    e = np.minimum(np.linspace(0, 1, n) * 8, 1) * np.exp(-np.linspace(0, 6, n))
    return x * e * 0.07 * level

def snap(level=1.0, seed=0):
    n = int(SR * 0.18); rng = np.random.default_rng(seed); tt = np.arange(n) / SR
    x = bandpass(rng.standard_normal(n), 1200, 6000) * np.exp(-tt * 28)
    x += 0.4 * np.sin(2 * np.pi * 220 * tt) * np.exp(-tt * 30)
    return x * 0.18 * level

# ---------------- 仕上げ ----------------
def reverb(L, R, wet=0.25, decay=2.2, seed=0):
    rng = np.random.default_rng(seed); n = int(SR * decay)
    tt = np.arange(n) / SR
    irs = []
    for s in range(2):
        ir = rng.standard_normal(n) * np.exp(-tt * 6.9 / decay)
        ir = lowpass(ir, 6000); ir[: int(0.012 * SR)] = 0
        irs.append(ir / np.sqrt(np.sum(ir ** 2)))
    wl = fftconvolve(L, irs[0])[: len(L)]; wr = fftconvolve(R, irs[1])[: len(R)]
    return L * (1 - wet) + wl * wet * 1.4, R * (1 - wet) + wr * wet * 1.4

def save(L, R, path, seconds=None):
    if seconds: L, R = L[: int(seconds * SR)], R[: int(seconds * SR)]
    x = np.stack([L, R], 1)
    x = np.tanh(x / (np.max(np.abs(x)) * 0.95) * 1.1) / np.tanh(1.1) * 0.89
    # 最後を少しフェード
    fl = int(SR * 2); x[-fl:] *= np.linspace(1, 0, fl)[:, None]
    wav = path + ".wav"
    from scipy.io import wavfile
    wavfile.write(wav, SR, (x * 32767).astype(np.int16))
    # 音量をそろえる（2回に分けて測ってから、全体を同じだけ上げ下げする＝途中で音量がゆれない）
    import json, re
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "loudnorm=I=-18:TP=-1.5:LRA=20:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.loads(re.search(r"\{[^{}]*\}", r.stderr[r.stderr.rfind("[Parsed_loudnorm"):]).group(0))
    af = ("loudnorm=I=-18:TP=-1.5:LRA=20:linear=true:measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}"
          ":measured_thresh={input_thresh}:offset={target_offset}").format(**m)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", af, "-ar", "44100", "-c:a", "libvorbis", "-q:a", "5", path], check=True)
    os.remove(wav)

# ================= 追加の楽器 =================
def _t(n): return np.arange(n) / SR

def harmonics(f, tt, amps, vib=0.0, vib_rate=5.0, vib_delay=0.25, phase=0.0):
    vibr = 1 + vib * np.sin(2 * np.pi * vib_rate * tt) * np.clip((tt - vib_delay) / 0.3, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * vibr) / SR + phase
    x = np.zeros_like(tt)
    for h, a in enumerate(amps, 1):
        if a and f * h < SR / 2 - 500: x += a * np.sin(h * ph)
    return x

def marimba(m, dur):
    f = mtof(m); n = int(SR * (dur + 0.8)); tt = _t(n)
    x = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 4.5) + 0.35 * np.sin(2 * np.pi * f * 4 * tt) * np.exp(-tt * 14)
    x += 0.15 * np.sin(2 * np.pi * f * 9.9 * tt) * np.exp(-tt * 60)
    return x * 0.4

def koto(m, dur, seed=0):
    x = pluck(m, min(dur, 0.6), bright=0.95, seed=seed)
    tt = _t(len(x)); return x * (1 + 0.6 * np.exp(-tt * 30))

def epiano(m, dur):
    f = mtof(m); n = int(SR * (dur + 1.0)); tt = _t(n)
    idx = 1.6 * np.exp(-tt * 5)
    x = np.sin(2 * np.pi * f * tt + idx * np.sin(2 * np.pi * f * tt))
    x += 0.12 * np.sin(2 * np.pi * f * 14 * tt) * np.exp(-tt * 40)
    e = np.exp(-tt * 1.6); rel = int(SR * dur); e[rel:] *= np.exp(-np.linspace(0, 8, n - rel))
    return x * e * 0.3

def reed(m, dur, vib=0.005):
    """クラリネット（奇数倍音）"""
    f = mtof(m); n = int(SR * dur); r = 0.1; tt = _t(n + int(r * SR))
    x = harmonics(f, tt, [1, 0, 0.45, 0, 0.25, 0, 0.12, 0, 0.06], vib=vib)
    return lowpass(x, 4000) * env(n, 0.05, 0.1, 0.85, r) * 0.32

def oboe(m, dur, vib=0.007):
    f = mtof(m); n = int(SR * dur); r = 0.1; tt = _t(n + int(r * SR))
    x = harmonics(f, tt, [0.6, 1, 0.8, 0.5, 0.35, 0.2, 0.12, 0.08], vib=vib)
    return lowpass(x, 5000) * env(n, 0.04, 0.1, 0.8, r) * 0.22

def shaku(m, dur, seed=0):
    """尺八っぽい（息が多い・入りでしゃくる）"""
    f = mtof(m); n = int(SR * dur); r = 0.25; tt = _t(n + int(r * SR))
    bend = 1 - 0.03 * np.exp(-tt * 12)
    vibr = 1 + 0.008 * np.sin(2 * np.pi * 4.5 * tt) * np.clip((tt - 0.4) / 0.4, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * bend * vibr) / SR
    x = np.sin(ph) + 0.1 * np.sin(2 * ph)
    rng = np.random.default_rng(seed)
    x += 0.16 * bandpass(rng.standard_normal(len(tt)), f, min(f * 5, 15000))
    return x * env(n, 0.09, 0.2, 0.75, r) * 0.42

def brass(m, dur, bright=1.0):
    f = mtof(m); n = int(SR * dur); r = 0.12; tt = _t(n + int(r * SR))
    saw = harmonics(f, tt, [1 / h for h in range(1, 16)], vib=0.004)
    e = env(n, 0.06, 0.2, 0.8, r)
    dark, br = lowpass(saw, 700), lowpass(saw, 900 + 3500 * bright)
    mix = np.clip(e * 1.2, 0, 1)
    return (dark * (1 - mix) + br * mix) * e * 0.22

def strings(notes, dur, bright=3000, attack=0.5, seed=0):
    n = int(SR * dur); r = 0.8; tt = _t(n + int(r * SR)); x = np.zeros_like(tt)
    rng = np.random.default_rng(seed)
    for m in notes:
        for det in (-0.06, 0.0, 0.05):
            x += harmonics(mtof(m + det), tt, [1 / h for h in range(1, 12)], vib=0.004, vib_rate=5 + rng.uniform(-0.6, 0.6),
                           vib_delay=0.0, phase=rng.uniform(0, 6.28))
    return lowpass(x, bright) * env(n, attack, 0.3, 0.9, r) * 0.03

def choir(notes, dur, vowel="a", seed=0):
    F = {"a": (800, 1150, 2900), "o": (450, 800, 2830), "u": (325, 700, 2530)}[vowel]
    n = int(SR * dur); r = 0.8; tt = _t(n + int(r * SR)); x = np.zeros_like(tt)
    rng = np.random.default_rng(seed)
    for m in notes:
        for det in (-0.08, 0.0, 0.08):
            x += harmonics(mtof(m + det), tt, [1 / h ** 0.8 for h in range(1, 30)], vib=0.006, vib_rate=5.3 + rng.uniform(-0.5, 0.5), vib_delay=0.1,
                           phase=rng.uniform(0, 6.28))
    y = sum(bandpass(x, f * 0.85, f * 1.15) * g for f, g in zip(F, (1.0, 0.6, 0.25)))
    return y * env(n, 0.5, 0.3, 0.9, r) * 0.05

def square(m, dur, decay=6.0):
    f = mtof(m); n = int(SR * (dur + 0.1)); tt = _t(n)
    x = harmonics(f, tt, [1, 0, 1 / 3, 0, 1 / 5, 0, 1 / 7, 0, 1 / 9])
    e = np.exp(-tt * decay); e[: int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
    rel = int(SR * dur); e[rel:] *= np.exp(-np.linspace(0, 8, n - rel))
    return lowpass(x, 3500) * e * 0.25

def musicbox(m, dur):
    f = mtof(m); n = int(SR * (dur + 2.0)); tt = _t(n)
    x = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 1.8) + 0.4 * np.sin(2 * np.pi * f * 4.02 * tt) * np.exp(-tt * 6)
    x += 0.2 * np.sin(2 * np.pi * f * 6.8 * tt) * np.exp(-tt * 15)
    return x * 0.22

def glass(m, dur):
    f = mtof(m); n = int(SR * (dur + 3.0)); tt = _t(n)
    x = np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 2) + 0.25 * np.sin(2 * np.pi * f * 5.4 * tt) * np.exp(-tt * 4)
    a = np.minimum(tt / 0.02, 1)
    return x * a * np.exp(-tt * 0.9) * 0.15

def saw_bass(m, dur, drive=2.5, cutoff=900):
    f = mtof(m); n = int(SR * dur); r = 0.06; tt = _t(n + int(r * SR))
    x = harmonics(f, tt, [1 / h for h in range(1, 20)])
    x = np.tanh(x * drive); x = lowpass(x, cutoff)
    return x * env(n, 0.005, 0.2, 0.75, r) * 0.3

def drone(notes, dur, bright=600):
    n = int(SR * dur); tt = _t(n); x = np.zeros(n)
    for m in notes:
        for det in (-0.1, 0.1):
            x += harmonics(mtof(m + det), tt, [1 / h ** 1.5 for h in range(1, 10)])
    e = np.minimum(tt / 2.0, 1) * np.minimum((dur - tt) / 2.0, 1)
    return lowpass(x, bright) * e * 0.06

# ---- 打楽器 ----
def tom(freq, decay=10, level=1.0, noise=0.15, seed=0):
    n = int(SR * 0.7); tt = _t(n)
    f = freq * (1 + 0.5 * np.exp(-tt * 30))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * decay)
    rng = np.random.default_rng(seed)
    x += noise * lowpass(rng.standard_normal(n), 2000) * np.exp(-tt * 40)
    return x * 0.5 * level

def taiko(level=1.0, seed=0): return tom(62, decay=5, level=level * 1.3, noise=0.35, seed=seed)
def conga(high=True, level=1.0, seed=0): return tom(330 if high else 220, decay=16, level=level * 0.6, noise=0.1, seed=seed)
def timpani(m, level=1.0): return tom(mtof(m), decay=3.5, level=level, noise=0.05)

def woodblock(freq=1200, level=1.0):
    n = int(SR * 0.08); tt = _t(n)
    return (np.sin(2 * np.pi * freq * tt) + 0.4 * np.sin(2 * np.pi * freq * 2.6 * tt)) * np.exp(-tt * 70) * 0.25 * level

def doum(level=1.0): return tom(90, decay=9, level=level, noise=0.1)
def tek(level=1.0, seed=0):
    n = int(SR * 0.06); tt = _t(n); rng = np.random.default_rng(seed)
    return (bandpass(rng.standard_normal(n), 2500, 8000) * np.exp(-tt * 80) + 0.5 * np.sin(2 * np.pi * 700 * tt) * np.exp(-tt * 90)) * 0.25 * level

def heartbeat(level=1.0):
    a = tom(48, decay=14, level=level, noise=0.0); b = tom(44, decay=14, level=level * 0.7, noise=0.0)
    out = np.zeros(len(a) + int(0.22 * SR)); out[:len(a)] += a; out[int(0.22 * SR):] += b
    return out

def drop(m, level=1.0):
    f = mtof(m); n = int(SR * 0.25); tt = _t(n)
    fr = f * (1 + 0.8 * tt / 0.25)
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 22) * 0.25 * level

def hat(level=1.0, open_=False, seed=0):
    n = int(SR * (0.25 if open_ else 0.05)); tt = _t(n); rng = np.random.default_rng(seed)
    return highpass(rng.standard_normal(n), 7000) * np.exp(-tt * (12 if open_ else 70)) * 0.08 * level

def snare(level=1.0, seed=0):
    n = int(SR * 0.25); tt = _t(n); rng = np.random.default_rng(seed)
    x = bandpass(rng.standard_normal(n), 1500, 8000) * np.exp(-tt * 18) + 0.5 * np.sin(2 * np.pi * 190 * tt) * np.exp(-tt * 25)
    return x * 0.22 * level

def cymbal(level=1.0, seed=0):
    n = int(SR * 2.5); tt = _t(n); rng = np.random.default_rng(seed)
    return highpass(rng.standard_normal(n), 5000) * np.exp(-tt * 1.8) * 0.06 * level

def waves(dur, seed=0):
    n = int(SR * dur); tt = _t(n); rng = np.random.default_rng(seed)
    x = lowpass(rng.standard_normal(n), 900)
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * tt / 7.0 - 1.5)
    return x * lfo ** 2 * 0.09

def wind(dur, seed=0):
    n = int(SR * dur); tt = _t(n); rng = np.random.default_rng(seed)
    x = bandpass(rng.standard_normal(n), 300, 1400)
    return x * (0.4 + 0.6 * (0.5 + 0.5 * np.sin(2 * np.pi * tt / 9.0))) * 0.05

def delay(L, R, time, fb=0.35, wet=0.3):
    """ピンポンディレイ（左右に交互にこだまする）"""
    d = int(time * SR); oL, oR = L.copy(), R.copy(); mono = (L + R) / 2
    for k in range(1, 7):
        s = d * k
        if s >= len(L): break
        g = wet * fb ** (k - 1)
        if k % 2: oR[s:] += mono[:-s] * g
        else: oL[s:] += mono[:-s] * g
    return oL, oR

# ================= 曲を書くための道具 =================
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

def nm(s):
    """'C4' 'F#5' 'Bb3' → MIDI"""
    p = NOTE[s[0]]; i = 1
    while i < len(s) and s[i] in "#b":
        p += 1 if s[i] == "#" else -1; i += 1
    return p + 12 * (int(s[i:]) + 1)

QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "sus4": (0, 5, 7), "sus2": (0, 2, 7),
        "dim": (0, 3, 6), "aug": (0, 4, 8), "add9": (0, 4, 7, 14), "m9": (0, 3, 7, 10, 14), "6": (0, 4, 7, 9), "5": (0, 7)}

def chord(name):
    """'F#m7' → (ルート MIDI（36〜47）, 構成音)"""
    i = 1
    while i < len(name) and name[i] in "#b": i += 1
    root = nm(name[:i] + "2") % 12 + 36
    return root, QUAL[name[i:]]

def mel(text):
    """'A4:2 C5:2 F5:3 E5:1 | r:4 ...' → [(MIDI or None, 長さ(16分音符))]  長さを省略すると 2（8分音符）"""
    out = []
    for tok in text.split():
        if tok == "|": continue
        n, _, d = tok.partition(":")
        out.append((None if n == "r" else nm(n), int(d) if d else 2))
    return out

class Song:
    def __init__(self, bpm, beats=4, bars=32, tail=4):
        self.bpm, self.beats = bpm, beats
        self.bar = 60 / bpm * beats; self.s16 = self.bar / (beats * 4)
        self.bars = bars
        self.T = Track(bars * self.bar + tail)
    def t(self, bar, step=0):
        return bar * self.bar + step * self.s16
    def add(self, sig, bar, step=0, pan=0.0, gain=1.0, swing=0.0):
        sw = swing * self.s16 if step % 2 == 1 else 0
        self.T.add(sig, self.t(bar, step) + sw, pan=pan, gain=gain)
    def melody(self, inst, text, bar, gain=1.0, pan=0.0, octave=0, legato=0.95):
        step = 0
        for m, d in mel(text):
            if m is not None: self.add(inst(m + octave, d * self.s16 * legato), bar, step, pan=pan, gain=gain)
            step += d
        return step
    def length(self): return self.bars * self.bar

def voice(root, q, low=55):
    """コードを真ん中あたりの音にする"""
    out = []
    for i in q[:4]:
        n = root + 12 + i
        while n < low: n += 12
        out.append(n)
    return out
