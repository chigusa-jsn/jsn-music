"""jsn-Music のフィールド曲。  python3 songs.py [曲名 ...] [--out フォルダ]
曲はすべてこのスクリプトで一から作ったオリジナル（著作権の心配なし）。"""
import sys, os
from synth import *

SONGS = {}
def song(name, wet=0.28, decay=2.4, echo=None):
    def deco(f):
        SONGS[name] = (f, wet, decay, echo); return f
    return deco

def check(text, steps, name):
    for i, bar in enumerate(text.split("|")):
        n = sum(d for _, d in mel(bar))
        assert n == steps, f"{name}: {i + 1}小節目が {n}（{steps} のはず）: {bar}"

def M(S, inst, bars_text, bar0, steps, name, **kw):
    check(bars_text, steps, name)
    S.melody(inst, bars_text, bar0, **kw)

def arp(S, bar, ch, inst, pat, octave=12, gain=0.4, spread=0.3, seed=0, step_len=2, swing=0.0):
    """pat: (ステップ, ルートからの半音) のリスト。ルートからの半音は構成音の番号でなく音程"""
    r, q = chord(ch)
    for k, (st, iv) in enumerate(pat):
        m = r + octave + (q[iv] if isinstance(iv, int) and iv < len(q) and iv >= 0 and not isinstance(iv, bool) else 0)
        S.add(inst(m, S.s16 * step_len * 1.5) if inst is not pluck else pluck(m, S.s16 * step_len * 1.5, bright=0.45, seed=seed + k),
              bar, st, pan=spread if k % 2 else -spread, gain=gain, swing=swing)

def tones(ch, idx, octave):
    """構成音の番号（0,1,2,3 と、+10で1オクターブ上）"""
    r, q = chord(ch); o = idx // 10; i = idx % 10
    return r + octave + 12 * o + q[i % len(q)]

def broken(S, bar, ch, inst, steps_idx, octave=12, gain=0.4, spread=0.3, dur_steps=3, seed=0, swing=0.0):
    for k, (st, idx) in enumerate(steps_idx):
        m = tones(ch, idx, octave)
        sig = inst(m, S.s16 * dur_steps, seed=seed + k) if inst in (pluck, koto) else inst(m, S.s16 * dur_steps)
        S.add(sig, bar, st, pan=spread if k % 2 else -spread, gain=gain, swing=swing)

def padbar(S, bar, ch, inst=pad, bars=1, gain=1.0, **kw):
    r, q = chord(ch)
    S.add(inst(voice(r, q), S.bar * bars * 0.98, **kw), bar, gain=gain)

def bassn(S, bar, ch, step, length, iv=0, inst=bass, octave=0, gain=1.0):
    r, q = chord(ch); m = r + octave + iv
    while m > 47: m -= 12
    S.add(inst(m, S.s16 * length * 0.92), bar, step, gain=gain)

# =====================================================================
@song("forest", wet=0.3, decay=2.6)
def forest():
    S = Song(84, beats=3, bars=36)
    intro = "G C G D".split(); A = "G D Em C G C D D".split(); B = "Em C G D Em C Am D".split(); A2 = "G D Em C G C D G".split()
    outro = "C D G G".split()
    ch = intro + A + B + A2 + outro
    for b, c in enumerate(ch):
        padbar(S, b, c, strings, bright=2200, attack=0.7, seed=b, gain=0.9 if 4 <= b < 32 else 0.6)
        broken(S, b, c, pluck, [(0, 0), (2, 2), (4, 11), (6, 12), (8, 11), (10, 2)], octave=12, gain=0.42, seed=b * 10)
        if b >= 4: bassn(S, b, c, 0, 11)
        if 12 <= b < 32:
            for st in (4, 8): S.add(shaker(0.8, seed=b * 3 + st), b, st, pan=0.4)
    A_m = "D5:4 B4:2 G4:2 B4:2 D5:2 | A4:6 F#4:2 A4:2 D5:2 | G4:4 E4:2 G4:2 B4:2 E5:2 | E5:6 D5:2 C5:2 B4:2 | D5:4 G5:2 F#5:2 E5:2 D5:2 | E5:4 C5:4 G4:4 | A4:2 B4:2 C5:2 D5:2 E5:2 F#5:2 | F#5:4 E5:2 D5:6"
    B_m = "B4:6 G4:2 E4:4 | E4:2 G4:2 C5:6 B4:2 | D5:6 B4:2 G4:4 | A4:2 B4:2 A4:2 F#4:6 | E5:6 D5:2 B4:4 | C5:2 D5:2 E5:6 G5:2 | A5:4 G5:2 E5:2 C5:2 E5:2 | D5:6 C5:2 A4:4"
    A2_m = A_m.rsplit("|", 1)[0] + "| B4:2 A4:2 G4:8"
    M(S, reed, A_m, 4, 12, "forest A")
    M(S, lambda m, d: flute(m, d, seed=m), B_m, 12, 12, "forest B")
    M(S, reed, A2_m, 20, 12, "forest A2", gain=0.8)
    M(S, lambda m, d: flute(m, d, seed=m), A2_m, 20, 12, "forest A2f", octave=12, gain=0.55, pan=0.2)
    for b in (28, 29, 30, 31):
        S.add(bell(tones(ch[b], 12, 24), 1.0), b, 6, pan=-0.4, gain=0.35)
    return S

@song("cherry", wet=0.32, decay=3.0)
def cherry():
    S = Song(70, bars=26)
    A = "Dsus2 Gsus2 Em7 Asus4 Dsus2 Gsus2 Em7 Dsus2".split(); B = "Gsus2 Asus4 Em7 Em7 Gsus2 Asus4 Dsus2 Dsus2".split()
    ch = ["Dsus2", "Dsus2"] + A + B + A
    for b, c in enumerate(ch):
        padbar(S, b, c, pad, bright=1300, seed=b, gain=0.8)
        pat = [(0, 0), (4, 2), (6, 11), (10, 1), (12, 12)] if b % 2 == 0 else [(0, 0), (3, 2), (6, 11), (8, 12), (11, 1), (14, 2)]
        broken(S, b, c, koto, pat, octave=12, gain=0.4, dur_steps=4, seed=b * 7)
        if b >= 2: bassn(S, b, c, 0, 15, gain=0.7)
        if b in (2, 10, 18): S.add(taiko(0.5, seed=b), b, 0)
        if b >= 2 and b % 2 == 1: S.add(woodblock(900, 0.6), b, 12, pan=0.3)
    S.add(wind(S.length() + 2, seed=3), 0, gain=0.8)
    sh = lambda m, d: shaku(m, d, seed=m)
    A_m = "A4:6 B4:2 D5:8 | E5:4 D5:4 B4:8 | A4:4 B4:4 G4:4 E4:4 | D4:2 E4:2 A4:12 | A4:6 B4:2 D5:4 E5:4 | G5:6 E5:2 D5:8 | B4:4 D5:2 B4:2 A4:4 G4:4 | E4:4 D4:12"
    B_k = "D5:2 E5:2 G5:4 E5:2 D5:2 B4:4 | A4:2 B4:2 D5:4 E5:8 | G5:2 E5:2 D5:2 B4:2 D5:4 E5:4 | B4:4 A4:4 G4:8 | D5:2 E5:2 G5:4 A5:4 G5:4 | E5:4 D5:4 E5:8 | A5:4 G5:2 E5:2 D5:8 | D5:16"
    B_s = "B4:16 | A4:16 | G4:16 | B4:16 | D5:16 | E5:16 | A4:16 | A4:16"
    M(S, sh, A_m, 2, 16, "cherry A")
    M(S, lambda m, d: koto(m, d, seed=m), B_k, 10, 16, "cherry Bk", gain=1.1, pan=0.15)
    M(S, sh, B_s, 10, 16, "cherry Bs", gain=0.5, octave=-12)
    M(S, sh, A_m, 18, 16, "cherry A2")
    M(S, lambda m, d: koto(m, d, seed=m), A_m, 18, 16, "cherry A2k", octave=12, gain=0.45, pan=-0.3)
    return S

@song("jungle", wet=0.2, decay=1.6)
def jungle():
    S = Song(112, bars=36)
    A = "Am7 D Am7 D C G Am7 D".split(); B = "Em7 D Em7 D C D Em7 Em7".split()
    ch = "Am7 D Am7 D".split() + A + B + A + "Am7 D Am7 Am7".split()
    for b, c in enumerate(ch):
        broken(S, b, c, marimba, [(0, 10), (3, 2), (6, 10), (8, 11), (10, 2), (12, 3), (14, 2)], octave=12, gain=0.5, dur_steps=2)
        if 4 <= b < 32:
            padbar(S, b, c, pad, bright=1600, seed=b, gain=0.6)
            for st, iv, ln in ((0, 0, 4), (6, 7, 2), (8, 0, 4), (14, 10 if "7" in c else 7, 2)):
                bassn(S, b, c, st, ln, iv=iv)
        for st in range(16): S.add(shaker(0.9 if st % 2 else 0.4, seed=b * 16 + st), b, st, pan=0.45)
        for st in (0, 8, 11): S.add(conga(False, 0.9, seed=b + st), b, st, pan=-0.25)
        for st in (2, 6, 10, 14): S.add(conga(True, 0.7 if st != 6 else 1.0, seed=b + st), b, st, pan=0.25)
        if 4 <= b < 32:
            S.add(kick(0.7), b, 0); S.add(kick(0.5), b, 8)
        if b % 4 == 3 and 4 <= b < 32:
            for st in (12, 13, 14, 15): S.add(tom(160 - st * 6, 12, 0.6, seed=st), b, st)
    pan = lambda m, d: flute(m, d, breath=0.12, seed=m)
    A_m = "E5:3 E5:1 D5:2 E5:2 G5:4 E5:4 | F#5:3 E5:1 D5:4 A4:8 | E5:3 E5:1 D5:2 E5:2 A5:4 G5:4 | F#5:2 G5:2 F#5:2 D5:2 E5:8 | G5:3 E5:1 C5:4 E5:4 G5:4 | D5:3 B4:1 G4:4 B4:2 D5:2 G5:4 | A5:6 G5:2 E5:4 D5:4 | E5:2 F#5:2 E5:2 D5:2 A4:8"
    B_m = "B5:2 G5:2 E5:2 G5:2 B5:4 D6:4 | A5:2 F#5:2 D5:2 F#5:2 A5:8 | B5:2 G5:2 E5:2 G5:2 B5:2 A5:2 G5:2 E5:2 | F#5:4 A5:4 D5:8 | E5:2 G5:2 C6:4 B5:2 G5:2 E5:4 | F#5:2 A5:2 D6:4 C6:2 A5:2 F#5:4 | G5:4 E5:4 B4:4 D5:4 | E5:16"
    M(S, pan, A_m, 4, 16, "jungle A")
    M(S, marimba, B_m, 12, 16, "jungle B", gain=1.3, pan=0.1)
    M(S, pan, A_m, 20, 16, "jungle A2")
    M(S, marimba, A_m, 20, 16, "jungle A2m", octave=12, gain=0.6, pan=-0.2)
    return S

@song("desert", wet=0.3, decay=2.8)
def desert():
    S = Song(90, bars=30)
    A = "D D Gm D Eb D Cm D".split(); B = "Gm Gm D D Cm Cm D D".split()
    ch = "D D D D".split() + A + B + A + ["D", "D"]
    S.add(drone([nm("D2"), nm("A2")], S.length() + 2, bright=500), 0, gain=1.0)
    oud_pat = [0, None, 0, 1, 4, None, 5, 4, 1, None, 0, None, -5, None, -2, None]
    for b, c in enumerate(ch):
        if c == "D":
            for st, iv in enumerate(oud_pat):
                if iv is not None: S.add(pluck(nm("D4") + iv, S.s16 * 1.5, bright=0.65, seed=b * 16 + st), b, st, pan=-0.2, gain=0.42)
        else:
            broken(S, b, c, pluck, [(0, 0), (4, 2), (8, 11), (12, 2)], octave=24, gain=0.42, dur_steps=3, seed=b)
        if b >= 4: padbar(S, b, c, pad, bright=1200, seed=b, gain=0.55)
        if b < 28:
            for st, lv in ((0, 1.0), (6, 0.7), (8, 1.0)): S.add(doum(lv), b, st)
            for st in (2, 5, 10, 12, 14): S.add(tek(0.8 if st in (2, 12) else 0.45, seed=b * 16 + st), b, st, pan=0.3)
        if b >= 4 and b < 28: bassn(S, b, c, 0, 6); bassn(S, b, c, 8, 6)
    ney = lambda m, d: shaku(m, d, seed=m)
    A_m = "A4:4 Bb4:2 A4:2 G4:2 F#4:2 G4:4 | A4:6 G4:2 F#4:2 Eb4:2 D4:4 | D4:2 G4:2 Bb4:4 A4:2 G4:2 Bb4:4 | A4:12 r:4 | G4:2 Bb4:2 Eb5:4 D5:2 C5:2 Bb4:4 | A4:4 Bb4:2 A4:2 G4:2 F#4:2 Eb4:4 | C5:4 Eb5:4 D5:2 C5:2 Bb4:4 | A4:4 F#4:2 Eb4:2 D4:8"
    B_m = "G4:2 A4:2 Bb4:2 C5:2 D5:4 C5:2 Bb4:2 | Bb4:2 A4:2 G4:2 A4:2 Bb4:8 | A4:2 Bb4:2 C5:2 Bb4:2 A4:4 G4:2 F#4:2 | A4:16 | C5:2 D5:2 Eb5:2 D5:2 C5:4 Bb4:2 A4:2 | G4:2 A4:2 Bb4:2 C5:2 Eb5:8 | D5:2 C5:2 Bb4:2 A4:2 G4:2 F#4:2 Eb4:2 F#4:2 | D4:16"
    M(S, ney, A_m, 4, 16, "desert A")
    M(S, lambda m, d: pluck(m, d, bright=0.7, seed=m), B_m, 12, 16, "desert B", gain=0.9, pan=0.15)
    M(S, ney, "D5:16 | D5:16 | A4:16 | A4:16 | G4:16 | G4:16 | A4:16 | A4:16", 12, 16, "desert Bn", gain=0.45, pan=-0.2)
    M(S, ney, A_m, 20, 16, "desert A2")
    return S

@song("swamp", wet=0.3, decay=2.4)
def swamp():
    S = Song(80, bars=26)
    A = "Em Em C B7 Em Em Am B7".split(); B = "Am Em F#dim B7 C B7 Em Em".split()
    ch = ["Em", "Em"] + A + B + A
    rng = np.random.default_rng(5)
    for b, c in enumerate(ch):
        # ゆれるベース（スウィング）
        for k, (st, idx) in enumerate(((0, 0), (4, 2), (8, 10), (12, 2))):
            S.add(pluck(tones(c, idx, 0) if tones(c, idx, 0) >= 36 else tones(c, idx, 12), S.s16 * 3.5, bright=0.25, seed=b * 4 + k), b, st, gain=0.75)
        if b >= 2:
            for st in (2, 6, 10, 14):
                r, q = chord(c)
                for m in voice(r, q, 56): S.add(epiano(m, S.s16 * 1.2), b, st, gain=0.33, pan=0.25, swing=0.33)
            for st in (4, 12): S.add(snare(0.35, seed=b + st), b, st, pan=-0.1)
            for st in range(0, 16, 2): S.add(hat(0.6 if st % 4 else 0.3, seed=b * 8 + st), b, st + 1 if st % 4 == 2 else st, pan=0.35, swing=0.33)
            S.add(kick(0.6), b, 0); S.add(kick(0.4), b, 10)
        # カエルの声
        if rng.random() < 0.7:
            st = int(rng.integers(0, 15))
            S.add(drop(int(rng.choice([40, 43, 45])), 0.9), b, st, pan=float(rng.uniform(-0.7, 0.7)))
            S.add(drop(int(rng.choice([40, 43, 45])), 0.7), b, min(15, st + 1), pan=float(rng.uniform(-0.7, 0.7)))
    A_m = "B4:3 G4:1 E4:4 r:2 F#4:2 G4:4 | A4:3 G4:1 F#4:4 E4:8 | G4:3 E4:1 C5:4 B4:2 A4:2 G4:4 | F#4:2 A4:2 D#5:4 B4:8 | E5:3 D5:1 B4:4 r:2 A4:2 G4:4 | B4:3 A4:1 G4:4 E4:8 | C5:3 B4:1 A4:4 E5:4 C5:4 | B4:2 C5:2 B4:2 A4:2 F#4:2 D#4:2 B3:4"
    B_m = "E5:6 D5:2 C5:4 A4:4 | B4:6 A4:2 G4:4 E4:4 | A4:4 C5:4 D#5:4 C5:4 | B4:12 r:4 | G5:4 E5:4 C5:4 E5:4 | F#5:4 D#5:4 B4:8 | E5:8 B4:8 | E4:16"
    M(S, reed, A_m, 2, 16, "swamp A")
    M(S, oboe, B_m, 10, 16, "swamp B")
    M(S, reed, A_m, 18, 16, "swamp A2")
    M(S, oboe, A_m, 18, 16, "swamp A2o", octave=12, gain=0.4, pan=0.3)
    return S

@song("snow", wet=0.38, decay=3.4)
def snow():
    S = Song(72, bars=26)
    A = "Amaj7 E F#m7 Dmaj7 Amaj7 E Dmaj7 Esus4".split(); B = "Dmaj7 E C#m7 F#m7 Dmaj7 E Asus2 Amaj7".split()
    ch = ["Amaj7", "Dmaj7"] + A + B + A
    for b, c in enumerate(ch):
        padbar(S, b, c, strings, bright=1800, attack=1.0, seed=b, gain=0.75)
        broken(S, b, c, musicbox, [(0, 10), (2, 11), (4, 12), (6, 13), (8, 12), (10, 11), (12, 12), (14, 11)], octave=12, gain=0.32, dur_steps=2)
        if b >= 2: bassn(S, b, c, 0, 16, gain=0.55)
    S.add(wind(S.length() + 2, seed=11), 0, gain=1.0)
    A_m = "E5:6 C#5:2 G#5:8 | F#5:4 E5:4 B4:8 | C#5:6 E5:2 A5:8 | G#5:4 F#5:4 E5:4 C#5:4 | E5:6 C#5:2 B5:8 | G#5:4 F#5:4 E5:8 | F#5:4 A5:4 C#6:4 B5:4 | A5:8 B5:8"
    B_m = "F#5:4 E5:2 D5:2 C#5:8 | B4:4 C#5:2 E5:2 B4:8 | G#4:4 B4:4 E5:8 | A5:6 G#5:2 F#5:8 | A5:4 C#6:4 B5:4 A5:4 | G#5:6 F#5:2 E5:8 | B5:4 A5:4 E5:8 | A5:16"
    M(S, glass, A_m, 2, 16, "snow A", gain=1.6)
    M(S, lambda m, d: flute(m, d, seed=m), B_m, 10, 16, "snow B", gain=0.8)
    M(S, glass, B_m, 10, 16, "snow Bg", octave=12, gain=0.6, pan=0.3)
    M(S, glass, A_m, 18, 16, "snow A2", gain=1.6)
    M(S, musicbox, A_m, 18, 16, "snow A2m", octave=12, gain=0.5, pan=-0.3)
    return S

@song("mountain", wet=0.3, decay=3.0)
def mountain():
    S = Song(88, bars=28)
    A = "Dm Bb F C Dm Bb C C".split(); B = "Bb C Dm Dm Bb C F A".split(); A2 = "Dm Bb F C Dm Bb C Dm".split()
    ch = "Dm Bb F C".split() + A + B + A2
    for b, c in enumerate(ch):
        padbar(S, b, c, strings, bright=2600 if b >= 12 else 1800, attack=0.4, seed=b, gain=1.0)
        broken(S, b, c, pluck, [(st, (0, 2, 10, 2)[k % 4]) for k, st in enumerate(range(0, 16, 2))], octave=12, gain=0.35, dur_steps=1)
        bassn(S, b, c, 0, 8, inst=lambda m, d: saw_bass(m, d, drive=1.5, cutoff=500)); bassn(S, b, c, 8, 8, inst=lambda m, d: saw_bass(m, d, drive=1.5, cutoff=500))
        r, q = chord(c)
        S.add(timpani(r - 12 if r - 12 >= 36 else r, 0.9), b, 0)
        if b % 4 == 3:
            for st in (12, 13, 14, 15): S.add(timpani(r, 0.5), b, st)
        if b >= 12 and b < 20:
            for st in (4, 12): S.add(snare(0.5, seed=b + st), b, st)
            for st in (6, 7): S.add(snare(0.25, seed=b * 3 + st), b, st)
        if b in (4, 12, 20): S.add(cymbal(1.0, seed=b), b, 0)
    S.add(wind(S.length() + 2, seed=21), 0, gain=0.7)
    A_m = "A4:6 D5:2 F5:4 E5:4 | D5:6 C5:2 Bb4:8 | A4:4 C5:4 F5:4 A5:4 | G5:12 r:4 | A5:6 G5:2 F5:4 E5:4 | D5:4 F5:4 Bb5:8 | A5:4 G5:4 E5:4 C5:4 | E5:4 F5:4 G5:8"
    B_m = "F5:6 D5:2 Bb4:8 | G5:6 E5:2 C5:8 | A5:6 F5:2 D5:4 F5:4 | A5:16 | Bb5:6 A5:2 F5:8 | C6:6 Bb5:2 G5:8 | A5:4 F5:4 C5:4 F5:4 | E5:4 C#5:4 A4:8"
    A2_m = A_m.rsplit("|", 1)[0] + "| D5:16"
    M(S, brass, A_m, 4, 16, "mountain A", octave=-12, gain=1.0)
    M(S, lambda m, d: choir([m], d, "o", seed=m), B_m, 12, 16, "mountain Bc", gain=1.4)
    M(S, brass, B_m, 12, 16, "mountain B", octave=-12, gain=0.7)
    M(S, brass, A2_m, 20, 16, "mountain A2", octave=-12, gain=1.0)
    M(S, lambda m, d: flute(m, d, seed=m), A2_m, 20, 16, "mountain A2f", gain=0.6, pan=0.2)
    return S

@song("ocean", wet=0.35, decay=3.2)
def ocean():
    S = Song(99, beats=3, bars=36)
    ch = "E E A A".split() + "E E C#m C#m A A B B E E C#m C#m A B E E".split() + "A A B B G#m G#m C#m C#m".split() + "A A B B E E E E".split()
    for b, c in enumerate(ch):
        padbar(S, b, c, pad, bright=1500, seed=b, gain=0.8)
        broken(S, b, c, pluck, [(0, 0), (2, 2), (4, 10), (6, 11), (8, 10), (10, 2)], octave=12, gain=0.4, dur_steps=4, seed=b)
        bassn(S, b, c, 0, 12, gain=0.8)
    S.add(waves(S.length() + 3, seed=2), 0, gain=1.3)
    A_m = ("B4:4 G#4:2 B4:4 E5:2 | D#5:4 E5:2 B4:6 | C#5:4 B4:2 C#5:4 E5:2 | G#5:6 E5:6 | F#5:4 E5:2 C#5:4 A4:2 | B4:6 C#5:6 | D#5:4 C#5:2 B4:4 F#4:2 | B4:12 | "
           "B4:4 G#4:2 B4:4 E5:2 | G#5:4 F#5:2 E5:6 | E5:4 D#5:2 C#5:4 G#4:2 | C#5:12 | C#5:4 E5:2 A5:4 G#5:2 | F#5:6 D#5:6 | E5:12 | r:12")
    B_m = "A5:6 G#5:6 | F#5:6 E5:6 | D#5:6 F#5:6 | B5:12 | B5:6 G#5:6 | D#5:6 E5:6 | F#5:6 E5:6 | C#5:12"
    A2_m = "C#5:4 E5:2 A5:4 G#5:2 | F#5:12 | D#5:4 F#5:2 B5:4 A5:2 | G#5:6 F#5:6 | E5:4 G#5:2 B5:6 | G#5:12 | E5:12 | r:12"
    M(S, epiano, A_m, 4, 12, "ocean A", gain=1.3)
    M(S, glass, B_m, 20, 12, "ocean B", gain=1.5)
    M(S, lambda m, d: strings([m], d, bright=3000, attack=0.3, seed=m), B_m, 20, 12, "ocean Bs", gain=4.0, octave=-12)
    M(S, epiano, A2_m, 28, 12, "ocean A2", gain=1.3)
    M(S, glass, A2_m, 28, 12, "ocean A2g", octave=12, gain=0.5, pan=0.3)
    return S

@song("mushroom", wet=0.22, decay=1.8)
def mushroom():
    S = Song(120, bars=30)
    A = "C G7 C G7 F C D7 G7".split(); B = "Am E7 Am E7 F G7 C C".split(); A2 = A[:7] + ["C"]
    ch = "C G7 C G7".split() + A + B + A2 + ["C", "C"]
    for b, c in enumerate(ch):
        r, q = chord(c)
        if b < 28:
            S.add(square(r - 12 if r >= 43 else r, S.s16 * 2, decay=10), b, 0, gain=0.9)
            S.add(square(r - 12 + q[2] if r - 12 + q[2] >= 31 else r + q[2], S.s16 * 2, decay=10), b, 8, gain=0.8)
            for st in (4, 12):
                for m in voice(r, q, 60): S.add(marimba(m, S.s16), b, st, gain=0.32, pan=0.2)
            for st in (2, 6, 10, 14): S.add(woodblock(1400 if st % 4 == 2 else 1000, 0.8), b, st, pan=-0.35)
            S.add(kick(0.6), b, 0); S.add(kick(0.6), b, 8)
            S.add(hat(0.7, seed=b), b, 4); S.add(hat(0.7, seed=b + 1), b, 12)
    lead = lambda m, d: square(m, d, decay=3.0)
    A_m = "E5:2 G5:2 E5:2 C5:2 D#5:1 E5:3 r:4 | D5:2 F5:2 D5:2 B4:2 C#5:1 D5:3 r:4 | E5:2 G5:2 C6:2 B5:2 A5:2 G5:2 E5:4 | F5:2 E5:2 D5:2 B4:2 G4:8 | A4:2 C5:2 F5:4 E5:2 F5:2 A5:4 | G5:2 E5:2 C5:4 G4:8 | F#5:2 A5:2 F#5:2 D5:2 C5:4 A4:4 | B4:2 C5:2 C#5:2 D5:2 G5:8"
    B_m = "A3:2 r:2 C4:2 r:2 E4:2 r:2 A4:4 | G#4:2 r:2 B4:2 r:2 D5:2 r:2 E5:4 | C5:2 B4:2 A4:2 G#4:2 A4:4 E4:4 | B3:4 D4:4 G#4:4 E4:4 | F4:2 A4:2 C5:2 F5:2 E5:2 C5:2 A4:4 | G4:2 B4:2 D5:2 F5:2 E5:2 D5:2 B4:4 | C5:2 E5:2 G5:2 C6:2 r:8 | r:4 G4:2 G4:2 C5:8"
    A2_m = A_m.rsplit("|", 1)[0] + "| B4:2 C5:2 C#5:2 D5:2 C5:8"
    M(S, lead, A_m, 4, 16, "mushroom A")
    M(S, lambda m, d: reed(m, d * 0.6), B_m, 12, 16, "mushroom B", gain=1.2)
    M(S, lead, A2_m, 20, 16, "mushroom A2")
    M(S, marimba, A2_m, 20, 16, "mushroom A2m", octave=12, gain=0.5, pan=0.3)
    S.add(bell(nm("C6"), 1.0), 28, 0, gain=0.5); S.add(bell(nm("G6"), 1.0), 28, 4, gain=0.4); S.add(bell(nm("C7"), 1.5), 28, 8, gain=0.4)
    return S

@song("cave", wet=0.4, decay=3.6, echo=(0.42, 0.4, 0.28))
def cave():
    S = Song(72, bars=22)
    ch = "Dm9 Dm9 Bbmaj7 Bbmaj7".split() + ("Dm9 Dm9 Bbmaj7 Bbmaj7 Gm7 Gm7 Asus4 A".split()) * 2 + ["Dm9", "Dm9"]
    rng = np.random.default_rng(9)
    for b, c in enumerate(ch):
        padbar(S, b, c, pad, bright=900, seed=b, gain=1.0)
        bassn(S, b, c, 0, 16, gain=0.6)
        if b % 2 == 0: broken(S, b, c, pluck, [(0, 0), (6, 2), (10, 11)], octave=12, gain=0.3, dur_steps=4, seed=b)
        for _ in range(int(rng.integers(1, 4))):
            S.add(drop(int(rng.choice([74, 77, 79, 81, 84, 86])), 0.8), b, int(rng.integers(0, 16)), pan=float(rng.uniform(-0.8, 0.8)))
    A_m = "r:4 A4:4 C5:4 E5:4 | D5:12 r:4 | r:4 F4:4 A4:4 D5:4 | C5:12 r:4 | r:4 Bb4:4 D5:4 F5:4 | E5:8 D5:8 | E5:16 | C#5:16"
    M(S, epiano, A_m, 4, 16, "cave A", gain=1.3)
    M(S, glass, A_m, 12, 16, "cave A2", octave=12, gain=1.3)
    M(S, lambda m, d: flute(m, d, breath=0.1, seed=m), A_m, 12, 16, "cave A2f", gain=0.4, pan=-0.3)
    return S

@song("deep_dark", wet=0.45, decay=4.0)
def deep_dark():
    S = Song(60, bars=18)
    S.add(drone([nm("C#1"), nm("G#1"), nm("C#2")], S.length() + 3, bright=300), 0, gain=1.4)
    rng = np.random.default_rng(13)
    for b in range(18):
        S.add(heartbeat(0.9 if b < 12 else 1.1), b, 0)
        if b >= 12: S.add(heartbeat(0.8), b, 8)
        if b % 2 == 0 and b >= 2:
            S.add(strings([nm("C#6"), nm("D6")], S.bar * 1.8, bright=5000, attack=1.5, seed=b), b, 0, gain=0.5, pan=float(rng.uniform(-0.5, 0.5)))
        for _ in range(int(rng.integers(1, 3))):
            S.add(woodblock(float(rng.uniform(180, 320)), 0.9), b, int(rng.integers(0, 16)), pan=float(rng.uniform(-0.8, 0.8)))
    lowr = lambda m, d: oboe(m, d, vib=0.003)
    M(S, lowr, "C#3:4 D3:4 C#3:8", 5, 16, "dd1", gain=0.9)
    M(S, lowr, "G2:4 G#2:12", 9, 16, "dd2", gain=0.9)
    M(S, lowr, "C#3:4 E3:4 D#3:8 | D3:16", 13, 16, "dd3", gain=0.9)
    return S

@song("nether", wet=0.25, decay=2.2)
def nether():
    S = Song(100, bars=30)
    A = "Cm Cm Db Db Cm Cm Bb Db".split(); B = "Cm Db Cm Db Ab Bb Cm Cm".split()
    ch = "Cm Cm Cm Cm".split() + A + B + A + ["Cm", "Cm"]
    ost = [0, None, 0, 1, None, 0, None, -5, 0, None, 0, 1, None, 3, 1, None]
    for b, c in enumerate(ch):
        r, q = chord(c)
        if b < 28:
            for st, iv in enumerate(ost):
                if iv is not None: S.add(saw_bass(r + iv if r + iv >= 31 else r + iv + 12, S.s16 * 0.9, drive=3.0, cutoff=700), b, st, gain=0.9)
            for st, lv in ((0, 1.0), (6, 0.7), (8, 0.9), (11, 0.6)): S.add(taiko(lv, seed=b + st), b, st)
            if b % 4 == 3:
                for st in (12, 13, 14, 15): S.add(tom(120 - (st - 12) * 15, 9, 0.8, seed=st), b, st)
        if b >= 4:
            S.add(choir(voice(r, q, 55), S.bar * 0.98, "a", seed=b), b, gain=1.2)
            if b < 12 or b >= 20:
                S.add(brass(voice(r, q, 55)[0], S.s16 * 2, bright=1.0), b, 0, gain=0.7); S.add(brass(voice(r, q, 55)[1], S.s16 * 2), b, 0, gain=0.6)
        if b in (4, 12, 20): S.add(cymbal(1.2, seed=b), b, 0)
    B_m = "C5:6 Db5:2 C5:4 G4:4 | Ab4:6 F4:2 Db5:8 | Eb5:4 Db5:4 C5:4 Bb4:4 | Ab4:8 F4:8 | Eb5:6 C5:2 Ab4:8 | F5:6 D5:2 Bb4:8 | G5:6 F5:2 Eb5:4 Db5:4 | C5:16"
    M(S, brass, B_m, 12, 16, "nether B", octave=-12, gain=1.2)
    M(S, brass, B_m, 20, 16, "nether B2", octave=-12, gain=1.0)
    M(S, lambda m, d: choir([m], d, "o", seed=m), B_m, 20, 16, "nether B2c", gain=1.6)
    return S

@song("end", wet=0.5, decay=4.5, echo=(0.47, 0.45, 0.3))
def end():
    S = Song(64, bars=20)
    A = "Bmaj7 C# Bmaj7 C# G#m7 Emaj7 F#sus4 F#".split(); B = "Emaj7 F# D#m7 G#m7 Emaj7 F# Bmaj7 Bmaj7".split()
    ch = ["Bmaj7", "C#"] + A + B + ["Bmaj7", "Bmaj7"]
    for b, c in enumerate(ch):
        padbar(S, b, c, strings, bright=2000, attack=1.2, seed=b, gain=0.9)
        if b >= 2 and b < 18: padbar(S, b, c, choir, vowel="u", seed=b, gain=0.8)
        broken(S, b, c, epiano, [(st, (0, 1, 2, 3, 12, 3, 2, 1)[k]) for k, st in enumerate(range(0, 16, 2))], octave=24, gain=0.3, dur_steps=2)
        bassn(S, b, c, 0, 16, gain=0.6)
    A_m = "F#5:8 A#5:8 | G#5:8 E#5:8 | D#5:8 F#5:4 A#5:4 | G#5:16 | B5:8 G#5:8 | D#6:8 B5:8 | B5:8 C#6:8 | A#5:16"
    B_m = "G#5:4 B5:4 D#6:8 | C#6:8 A#5:8 | F#5:8 A#5:8 | B5:16 | G#5:4 B5:4 E6:8 | C#6:8 A#5:8 | F#5:8 D#6:8 | B5:16"
    M(S, glass, A_m, 2, 16, "end A", gain=1.8)
    M(S, glass, B_m, 10, 16, "end B", gain=1.8)
    M(S, lambda m, d: flute(m, d, seed=m), B_m, 10, 16, "end Bf", octave=-12, gain=0.5, pan=-0.2)
    return S

@song("title", wet=0.3, decay=2.8)
def title():
    S = Song(100, bars=32)
    A = "D A Bm G D A G A".split(); B = "G A F#m Bm G A D D".split(); A2 = "D A Bm G Em A D D".split()
    ch = "D A Bm G".split() + A + B + A2 + "G A D D".split()
    for b, c in enumerate(ch):
        padbar(S, b, c, strings, bright=2600 if 12 <= b < 28 else 1800, attack=0.5, seed=b, gain=1.0)
        broken(S, b, c, pluck, [(0, 0), (2, 2), (4, 10), (6, 11), (8, 12), (10, 11), (12, 10), (14, 2)], octave=12, gain=0.38, dur_steps=3, seed=b)
        if 4 <= b < 28:
            bassn(S, b, c, 0, 6); bassn(S, b, c, 6, 2, iv=7); bassn(S, b, c, 8, 8)
        if 12 <= b < 28:
            S.add(kick(0.8), b, 0); S.add(kick(0.6), b, 8); S.add(kick(0.4), b, 10)
            S.add(snare(0.6, seed=b), b, 4); S.add(snare(0.6, seed=b + 50), b, 12)
            for st in range(0, 16, 2): S.add(hat(0.6, seed=b * 8 + st), b, st, pan=0.3)
        if b in (4, 12, 20): S.add(cymbal(1.0, seed=b), b, 0); S.add(timpani(nm("D2"), 1.0), b, 0)
        if b == 27:
            for st in range(8, 16): S.add(snare(0.3 + st * 0.04, seed=st), b, st)
    fl = lambda m, d: flute(m, d, seed=m)
    A_m = "F#5:4 A5:4 D6:6 C#6:2 | B5:4 A5:4 E5:8 | F#5:4 G5:2 A5:2 B5:4 D6:4 | B5:6 A5:2 G5:8 | F#5:4 A5:4 D6:4 E6:4 | F#6:6 E6:2 C#6:8 | D6:4 B5:4 G5:4 B5:4 | A5:16"
    B_m = "B4:6 D5:2 G5:8 | A5:6 G5:2 E5:8 | F#5:6 E5:2 C#5:8 | D5:4 C#5:4 B4:8 | B4:4 D5:4 G5:4 A5:4 | B5:4 C#6:4 A5:8 | A5:6 F#5:2 D5:8 | E5:4 F#5:4 A5:8"
    A2_m = A_m.split("|"); A2_m = "|".join(A2_m[:4]) + "| G5:4 B5:4 E6:4 D6:4 | C#6:6 B5:2 A5:8 | D6:16 | r:16"
    M(S, fl, A_m, 4, 16, "title A")
    M(S, lambda m, d: bell(m, d), A_m, 4, 16, "title Ab", gain=0.35, pan=0.3)
    M(S, lambda m, d: strings([m], d, bright=3500, attack=0.15, seed=m), B_m, 12, 16, "title B", gain=5.0)
    M(S, fl, B_m, 12, 16, "title Bf", octave=12, gain=0.45, pan=-0.2)
    M(S, brass, A2_m, 20, 16, "title A2b", octave=-12, gain=1.1)
    M(S, fl, A2_m, 20, 16, "title A2f", gain=0.8)
    for b in range(28, 32): S.add(bell(tones(ch[b], 12, 24), 1.2), b, 0, gain=0.35)
    return S

@song("dungeon", wet=0.32, decay=3.0)
def dungeon():
    S = Song(96, bars=28)
    A = "Am Am F E Am Am Dm E".split(); B = "Dm Am E Am F Dm E E".split()
    ch = "Am Am F E".split() + A + B + A
    for b, c in enumerate(ch):
        r, q = chord(c)
        low = r - 12 if r - 12 >= 33 else r
        for k, st in enumerate(range(0, 16, 2)):
            iv = (0, 12, 0, 7, 0, 12, 3 if "m" in c else 4, 7)[k]
            S.add(pluck(low + iv, S.s16 * 1.2, bright=0.3, seed=b * 8 + k), b, st, gain=0.6, pan=-0.15 if k % 2 else 0.15)
        padbar(S, b, c, strings, bright=1400, attack=0.8, seed=b, gain=0.8)
        S.add(timpani(low, 0.8), b, 0)
        if b % 2 == 1: S.add(timpani(low, 0.5), b, 12)
        if b >= 4:
            S.add(snare(0.25, seed=b), b, 4); S.add(snare(0.25, seed=b + 7), b, 12)
            for st in range(0, 16, 4): S.add(hat(0.4, seed=b * 4 + st), b, st + 2, pan=0.3)
        if b in (4, 12, 20): S.add(cymbal(0.8, seed=b), b, 0)
        if 12 <= b < 20: S.add(brass(voice(r, q, 50)[0], S.bar * 0.9, bright=0.6), b, 0, gain=0.5)
    A_m = "A4:6 C5:2 B4:4 A4:4 | E5:8 D5:4 C5:4 | C5:6 D5:2 C5:4 A4:4 | G#4:8 B4:8 | A4:6 C5:2 E5:4 A5:4 | G5:4 F5:4 E5:8 | F5:6 E5:2 D5:4 C5:4 | B4:8 G#4:8"
    B_m = "D5:8 F5:8 | E5:8 C5:8 | B4:6 C5:2 D5:8 | C5:16 | A4:8 C5:8 | D5:8 F5:8 | E5:4 F5:4 G#5:8 | B5:16"
    M(S, oboe, A_m, 4, 16, "dungeon A")
    M(S, brass, B_m, 12, 16, "dungeon B", octave=-12, gain=1.0)
    M(S, oboe, A_m, 20, 16, "dungeon A2")
    M(S, lambda m, d: flute(m, d, seed=m), A_m, 20, 16, "dungeon A2f", octave=12, gain=0.35, pan=0.3)
    return S

@song("boss", wet=0.22, decay=2.0)
def boss():
    S = Song(150, bars=40)
    A = "Dm Bb C Am Dm Bb C A".split(); B = "Bb C Dm Dm Bb C A A".split()
    ch = "Dm Dm Bb A".split() + A + B + A + B + "Dm Bb A Dm".split()
    for b, c in enumerate(ch):
        r, q = chord(c)
        low = r - 12 if r - 12 >= 31 else r
        for st in range(0, 16, 2):
            S.add(saw_bass(low + (12 if st in (6, 14) else 0), S.s16 * 1.6, drive=2.5, cutoff=900), b, st, gain=0.75)
        S.add(kick(1.0), b, 0); S.add(kick(0.8), b, 6); S.add(kick(1.0), b, 8); S.add(kick(0.6), b, 11)
        S.add(snare(0.8, seed=b), b, 4); S.add(snare(0.8, seed=b + 50), b, 12)
        for st in range(0, 16, 2): S.add(hat(0.7 if st % 4 else 0.4, seed=b * 8 + st), b, st, pan=0.35)
        if b % 4 == 3:
            for st in (12, 13, 14, 15): S.add(tom(140 - (st - 12) * 18, 10, 0.8, seed=st), b, st)
        if b >= 4 and b < 36:
            broken(S, b, c, pluck, [(st, (0, 2, 10, 11)[st % 4]) for st in range(16)], octave=12, gain=0.22, dur_steps=1)
            padbar(S, b, c, choir, vowel="a", seed=b, gain=0.9)
            S.add(brass(voice(r, q, 55)[0], S.s16 * 2), b, 0, gain=0.5); S.add(brass(voice(r, q, 55)[1], S.s16 * 2), b, 0, gain=0.45)
        if b in (4, 12, 20, 28, 36): S.add(cymbal(1.2, seed=b), b, 0)
    A_m = "D5:4 A4:4 D5:2 E5:2 F5:4 | F5:4 E5:4 D5:8 | E5:4 C5:4 E5:2 F5:2 G5:4 | A5:12 r:4 | D6:4 C6:2 A5:2 F5:4 D5:4 | F5:4 G5:4 A5:4 Bb5:4 | G5:4 E5:4 C5:4 E5:4 | C#5:8 E5:8"
    B_m = "D5:8 F5:8 | E5:8 G5:8 | F5:8 A5:8 | D6:16 | Bb5:8 A5:8 | G5:8 E5:8 | E5:8 C#5:8 | A4:16"
    for start in (4, 20):
        M(S, brass, A_m, start, 16, "boss A", octave=-12, gain=1.2)
        M(S, lambda m, d: flute(m, d, seed=m), A_m, start, 16, "boss Af", gain=0.4, pan=0.2)
    for start in (12, 28):
        M(S, lambda m, d: strings([m], d, bright=4000, attack=0.1, seed=m), B_m, start, 16, "boss B", gain=5.0)
        M(S, brass, B_m, start, 16, "boss Bb", octave=-12, gain=0.8)
    return S

def render(name, out):
    f, wet, decay, echo = SONGS[name]
    S = f()
    L, R = S.T.L, S.T.R
    if echo: L, R = delay(L, R, *echo)
    L, R = reverb(L, R, wet=wet, decay=decay, seed=hash(name) % 1000)
    save(L, R, out, seconds=S.length() + 3)
    return S.length() + 3

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    outdir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "."
    if outdir in args: args.remove(outdir)
    for n in (args or list(SONGS)):
        sec = render(n, os.path.join(outdir, n + ".ogg"))
        print(f"{n}: {sec:.0f}秒")
