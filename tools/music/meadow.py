"""草原（Meadow）：F メジャー、96 BPM。のどかで明るい。"""
import numpy as np, sys
from synth import *

BPM = 96; BEAT = 60 / BPM; BAR = BEAT * 4; E8 = BEAT / 2
# コード（ルートの MIDI, 構成音のずれ）
MAJ, MIN, DOM = (0, 4, 7), (0, 3, 7), (0, 4, 7, 10)
F, C, Dm, Bb, Gm, Am = (53, MAJ), (48, MAJ), (50, MIN), (46, MAJ), (43, MIN), (45, MIN)
C7 = (48, DOM)

intro = [F, C, Bb, C]
A = [F, C, Dm, Bb, F, C, Bb, C]
B = [Dm, Bb, F, C, Dm, Bb, Gm, C7]
A2 = [F, C, Dm, Bb, F, C, Bb, F]
outro = [Bb, C, F, F]
chords = intro + A + B + A2 + outro

melA = [[(69,2),(72,2),(77,3),(76,1)], [(74,2),(72,2),(67,4)], [(69,2),(70,1),(72,1),(74,3),(72,1)], [(70,2),(69,2),(65,4)],
        [(69,2),(72,2),(77,2),(79,2)], [(79,3),(77,1),(76,4)], [(74,2),(77,2),(76,2),(74,2)], [(72,6),(-1,2)]]
melB = [[(74,3),(72,1),(69,4)], [(70,2),(72,2),(74,4)], [(72,3),(69,1),(65,4)], [(67,2),(69,2),(72,4)],
        [(77,3),(76,1),(74,4)], [(74,2),(76,2),(77,4)], [(79,3),(77,1),(74,2),(70,2)], [(72,4),(76,2),(79,2)]]
melA2 = melA[:7] + [[(77,8)]]

total = len(chords) * BAR
T = Track(total + 4)

def voicing(ch):
    r, q = ch
    notes = [r + 12 + i for i in q[:3]]
    return [n if n >= 57 else n + 12 for n in notes]   # 真ん中あたりに寄せる

for b, ch in enumerate(chords):
    t0 = b * BAR; r, q = ch
    sec = "intro" if b < 4 else "A" if b < 12 else "B" if b < 20 else "A2" if b < 28 else "outro"
    # パッド
    T.add(pad(voicing(ch), BAR * 0.98, bright=1500 if sec in ("intro", "outro") else 2200, seed=b), t0, gain=1.0)
    # アルペジオ（ハープっぽい）
    tones = [r, r + q[2], r + 12, r + 12 + q[1], r + 12 + q[2], r + 12 + q[1], r + 12, r + q[2]]
    for k, m in enumerate(tones):
        T.add(pluck(m + 12, E8 * 1.5, bright=0.45, seed=b * 8 + k), t0 + k * E8, pan=-0.35 if k % 2 else 0.25,
              gain=0.55 if k % 4 == 0 else 0.4)
    # ベース
    if sec != "intro":
        pat = [(0, 3), (3, 1), (4, 2), (6, 2)] if sec != "outro" else [(0, 8)]
        for (pos, ln) in pat:
            m = r - 12 + (q[2] if pos == 4 else 0)
            T.add(bass(m if m >= 34 else m + 12, ln * E8 * 0.9), t0 + pos * E8)
    # リズム（やさしめ）
    if sec in ("A", "B", "A2"):
        for k in range(8):
            T.add(shaker(1.0 if k % 2 else 0.55, seed=b * 8 + k), t0 + k * E8 + (0.012 if k % 2 else 0), pan=0.4)
        T.add(kick(0.8), t0); T.add(kick(0.55), t0 + 2 * BEAT + E8 * 0)
        T.add(snap(0.6, seed=b), t0 + BEAT); T.add(snap(0.6, seed=b + 99), t0 + 3 * BEAT)

def play(mel, start_bar, inst, gain, pan=0.0, octave=0):
    for i, bar in enumerate(mel):
        t = (start_bar + i) * BAR
        for (m, ln) in bar:
            if m > 0: T.add(inst(m + octave, ln * E8 * 0.95), t, pan=pan, gain=gain)
            t += ln * E8

fl = lambda m, d: flute(m, d, seed=int(m * 7 + d * 100))
play(melA, 4, fl, 1.0)
play(melB, 12, fl, 1.0)
play(melA2, 20, fl, 0.9)
play(melA2, 20, bell, 0.6, pan=0.3, octave=12)      # 最後のAはベルを重ねて明るく
# B の後半にベルのあいづち
for i, (b, m) in enumerate([(16, 81), (17, 82), (18, 86), (19, 84)]):
    T.add(bell(m, 1.0), b * BAR + 3 * BEAT, pan=-0.4, gain=0.5)

L, R = reverb(T.L, T.R, wet=0.28, decay=2.4)
save(L, R, sys.argv[1] if len(sys.argv) > 1 else "meadow.ogg", seconds=total + 3)
print("ok", round(total + 3, 1), "sec")
