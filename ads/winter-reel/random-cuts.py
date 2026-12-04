#!/usr/bin/env python3
"""Pick a random clip series for a Spring Ready hook ad.

The 8 cut lengths stay fixed so every cut still lands on a hit in gen/beat3.mp3.
Each pool entry is (file, peak, lo, hi): the moment of the action and the usable window around it.
Usage: python3 random-cuts.py SEED  -> prints build-reel.py clip args
"""
import random, sys

LENS = [1.6, 1.4, 1.8, 1.8, 1.4, 1.4, 2.4, 1.4]
S = 'clips/sdr/'
NEW = [
    (S+'IMG_1496.mov', 3.2, 1.6, 4.6),        # delivery off the mound, screen behind
    (S+'IMG_1498.mov', 3.2, 1.3, 4.4),        # delivery with coach watching
    (S+'IMG_8095.mov', 6.6, 5.0, 8.1),        # leg lift to release
    (S+'IMG_8115.mov', 3.8, 1.0, 6.2),        # throwing drill on the grass
    (S+'KASS_backpedal.mov', 1.4, 0.1, 2.2),  # backpedal and throw
    (S+'IMG_0613.mov', 5.6, 4.0, 7.4),        # side shuffle drill
    (S+'IMG_0098.mov', 32.4, 30.8, 34.0),     # bullpen pitch
]
OLD = [
    ('clips/IMG_copy.MOV', 2.2, 1.15, 3.15),
    (S+'IMG_0323.mov', 6.5, 5.55, 7.35),
    (S+'IMG_4651.mov', 11.6, 10.4, 12.6),
    (S+'IMG_0339.mov', 3.8, 2.6, 4.8),
    (S+'IMG_2772.mov', 1.7, 0.7, 2.5),
    (S+'IMG_9898.mov', 1.9, 0.9, 2.7),
    (S+'IMG_2737.mov', 65.5, 64.0, 66.8),
    (S+'IMG_0300.mov', 1.5, 0.5, 2.3),
]

def place(c, L):
    f, p, lo, hi = c
    s = min(max(p - L * 0.55, lo), hi - L)
    return f'{f}@{s:.2f}+{L}'

def pick(seed):
    r = random.Random(seed)
    while True:
        clips = r.sample(NEW, 5) + r.sample(OLD, 3)   # mostly new footage, a few proven shots
        r.shuffle(clips)
        # never open on A's first shot, so every ad starts differently
        if clips[0][0] != 'clips/IMG_copy.MOV' and all(c[3] - c[2] >= L - 1e-9 for c, L in zip(clips, LENS)):
            return [place(c, L) for c, L in zip(clips, LENS)]

if __name__ == '__main__':
    print(' '.join(pick(int(sys.argv[1]))))
