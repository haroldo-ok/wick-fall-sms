"""Music, all original. Four voices: bass, lead, harmony (gives way to sound
effects) and drums. Eight bars of sixteen steps, then loop.

A tune is: speed (frames per step), chords (one per bar), a bass shape, a
harmony shape, a drum bar and a lead written in eighth notes.
  lead notes  A4  C#5 ...     .  keep holding     -  silence
"""
NOTE = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
LOW = 44                                       # note number 1 = MIDI 45 (A2), the PSG's lowest
def midi(n): return 12 * (int(n[-1]) + 1) + NOTE[n[:-1]]
def period(i): return min(1023, round(3579545 / (32 * 440 * 2 ** ((i + LOW - 69) / 12))))
PERIODS = [0] + [period(i) for i in range(1, 64)]
HOLD, OFF = 0, 255
QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), 's': (0, 5, 7), 'd': (0, 3, 6), '7': (0, 4, 10), 'M': (0, 4, 11), '5': (0, 7, 12), 'n': (0, 3, 10)}
def chord(c):
    root = c[:2] if len(c) > 1 and c[1] == '#' else c[:1]
    return NOTE[root], QUAL[c[len(root):]]

def fit(m, lo):
    while m < lo: m += 12
    while m >= lo + 12: m -= 12
    return m - LOW
def tune(speed, chords, bass, harm, drums, lead):
    """bass: 16 characters  1 root, 5 fifth, 8 octave, . hold, - off; harm: digits 0-5 walk the chord; drums k s h"""
    B, H, L, D = [], [], [], []
    chords = chords.split()
    assert len(chords) == 8 and len(bass) == 16 and len(harm) == 16 and len(drums) == 16
    for c in chords:
        root, q = chord(c)
        for s in range(16):
            b = bass[s]; r = fit(root, 45)
            B.append(HOLD if b == '.' else OFF if b == '-' else r + {'1': 0, '3': q[1], '5': q[2], '8': 12}[b])
            h = harm[s]
            H.append(HOLD if h == '.' else OFF if h == '-' else fit(root, 57) + q[int(h) % 3] + 12 * (int(h) // 3))
            D.append({'k': 1, 's': 2, 'h': 3}.get(drums[s], 0))
    n = lead.split(); assert len(n) == 64, len(n)
    for x in n: L += [HOLD if x == '.' else OFF if x == '-' else midi(x) - LOW, HOLD]
    assert all(v in (0, 255) or 0 < v < 64 for t in (B, H, L) for v in t)
    return speed, B, L, H, D

TRACKS = {
    'TITLE': tune(9, 'Dm A# F C Dm A# Gm A', '1.......5.......', '0...1...2...1...', '................',
        'D5 . . F5 E5 . D5 . A#4 . . D5 C5 . A#4 . A4 . . C5 F5 . E5 . G5 . E5 . C5 . . - '
        'D5 . . F5 A5 . G5 . F5 . D5 . A#4 . . . G4 . A#4 . D5 . G5 . E5 . . . C#5 . - -'),
    'GUTTERS': tune(8, 'Am Am F G Am Am Dm Em', '1...1.5.1...8.5.', '--0-1-2---0-2-1-', 'k.....h.s.....h.',
        'A4 . . E4 . . C5 . B4 . . A4 . . . - F4 . A4 . C5 . . B4 G4 . B4 . D5 . . - '
        'E5 . . C5 . . A4 . C5 . . B4 . . . - A4 . F4 . D4 . F4 . G4 . B4 . E5 . - -'),
    'CLOCKWORKS': tune(6, 'Gm Gm D# F Gm Gm Cm D', '1-8-1-8-1-8-5-8-', '0-2-1-2-0-2-1-2-', 'k.h.s.h.k.h.s.hh',
        'G4 . A#4 D5 . A#4 G4 . D5 . C5 A#4 . A4 A#4 . D#5 . D5 C5 . A#4 C5 . A4 . C5 F5 . D#5 D5 . '
        'G5 . F5 D5 . A#4 D5 . G5 . A5 A#5 . A5 G5 . D#5 . G5 C5 . D#5 D5 C5 A4 . D5 F#5 . A5 - -'),
    'GLASSHOUSE': tune(8, 'EM AM EM BM C#m AM F#m B7', '1.....5.1.......', '0.1.2.3.2.1.0.1.', '......h.......h.',
        'G#4 . B4 . D#5 . E5 . C#5 . . B4 A4 . . . G#4 . B4 . E5 . F#5 . D#5 . . . B4 . . - '
        'E5 . D#5 . C#5 . G#4 . A4 . C#5 . E5 . . . F#5 . E5 . C#5 . A4 . B4 . D#5 . A4 . - -'.replace('D#5 . E5', 'D#5 . E5')),
    'CISTERNS': tune(10, 'F#m F#m DM DM Bm Bm C#s C#', '1...............', '0..1..2..3..2..1', '................',
        'C#5 . . . . . A4 . B4 . . . . . - - F#5 . . . E5 . C#5 . D5 . . . . . - - '
        'B4 . . D5 . . F#5 . E5 . . D5 . . B4 . C#5 . . . F#5 . . . F5 . . . C#5 . - -'),
    'FOUNDRY': tune(7, 'Em Em C D Em Em F# B', '1.1.8.1.1.1.5.3.', '0-0-1-0-2-0-1-0-', 'k..kS.k.k.k.s.ks'.replace('S', 's'),
        'E4 . G4 . B4 . A4 G4 E4 . . G4 F#4 . E4 . C5 . B4 . G4 . E4 . A4 . F#4 . D4 . . - '
        'E5 . D5 . B4 . G4 B4 E5 . . G5 F#5 . E5 . A#4 . C#5 . F#5 . E5 . D#5 . B4 . F#4 . - -'),
    'NIGHTWELL': tune(9, 'Cm Cd G#M G Cm Cd F#d G', '1.......1...5...', '0.....1.....2...', 'k...............',
        'C5 . . . D#5 . F#5 . F5 . . . C5 . - - G#4 . . C5 . . D#5 . D5 . . . B4 . - - '
        'G5 . . . F#5 . D#5 . C5 . . . A4 . - - A#4 . C5 . A4 . F#4 . G4 . . . D5 . B4 .'),
    'BOSS': tune(5, 'Dm Dm D# D# Dm Dm A# A', '1.1.8.1.1.8.1.3.', '2-1-0-2-1-0-2-1-', 'k.h.s.hkk.h.s.ss',
        'D5 - D5 F5 - E5 D5 - A4 . . D5 . F5 E5 . D#5 - D#5 G5 - F5 D#5 - A#4 . D#5 . G5 . F5 . '
        'D5 - D5 A5 - G5 F5 - D5 . F5 . A5 . G5 F5 A#5 . A5 F5 . D5 F5 . E5 . C#5 . A4 . C#5 E5'),
    'ESCAPE': tune(5, 'Bm G A F#m Bm G Em F#', '1.8.1.8.1.8.1.8.', '0-1-2-1-0-1-2-3-', 'k.h.s.h.k.k.s.hs',
        'B4 . D5 F#5 . E5 D5 . B4 . D5 G5 . F#5 E5 . C#5 . E5 A5 . G5 E5 . F#5 . C#5 . A4 . B4 C#5 '
        'D5 . F#5 B5 . A5 F#5 . G5 . F#5 D5 . B4 D5 . E5 . G5 B5 . A5 G5 . F#5 . E5 . C#5 . A#4 .'),
}
TRACK_NAMES = list(TRACKS)
