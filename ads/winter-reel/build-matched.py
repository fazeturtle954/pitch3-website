#!/usr/bin/env python3
"""Build the 4 Spring Ready hook ads, each with its own beat and with shots matched to its text.

Shot slots sit under the text like this (template times, before snapping to the beat):
  1-2  0.0-3.0   hook
  3    3.0-4.8   card 1 (the hook's first payoff line)
  4    4.8-6.6   card 1 -> card 2
  5    6.6-8.0   card 2
  6    8.0-9.4   "PITCH3 has coached 3 MLB first-round picks"
  7-8  9.4-13.2  "Spring Ready" program card, then the logo on the beat's big hit

Each cut is moved to the nearest drum hit of that ad's own beat, so every version stays on its beat.
Each shot is (file, peak, lo, hi): the moment of the main action and the usable window around it;
the shot is placed so the action lands just past its middle.

Usage: python3 build-matched.py [a b c d]
"""
import os, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
S = 'clips/sdr/'
TEMPLATE = [1.8, 3.4, 5.4, 7.4, 9.0, 10.6, 13.2, 14.8]  # cut times; the last one is the logo
CARDS = [2.8, 2.4, 2.4]   # first 3 text cards; the Spring Ready card gets the rest (about 4.2s)
BADGE = '541,1150'        # centre of the Holiday Special billboard on card 1 (the offer, right after the hook)
HOOK = 3.0

# ---- every usable moment we have, by what it shows ----
COPY_DELIVERY = ('clips/IMG_copy.MOV', 1.9, 0.3, 3.0)        # full delivery on the mound, close
LEGLIFT = (S + 'IMG_8095.mov', 6.7, 4.8, 8.25)               # leg lift, stride, release: the whole sequence
MOUND_SCREEN = (S + 'IMG_1496.mov', 3.2, 1.4, 4.75)          # delivery off the mound, screen behind
COACH_WATCH = (S + 'IMG_1498.mov', 3.2, 1.2, 4.5)           # delivery with the coach watching
BULLPEN = (S + 'IMG_0098.mov', 32.4, 30.8, 34.2)            # bullpen pitch
COACH_PITCH = (S + 'IMG_2737.mov', 65.5, 63.9, 66.9)        # pitch with the coach standing by
CLOSE_THROW = (S + 'IMG_2772.mov', 1.2, 0.2, 2.7)           # right behind the arm as he throws hard
BACKPEDAL = (S + 'KASS_backpedal.mov', 1.6, 0.1, 2.2)       # backpedal into a throw
LONG_TOSS = (S + 'IMG_8115.mov', 3.8, 1.0, 6.3)             # crow-hop throws on the grass
THROW_0323 = (S + 'IMG_0323.mov', 6.5, 5.55, 7.35)          # throw on the field
SHUFFLE = (S + 'IMG_0613.mov', 6.8, 4.9, 8.2)               # shuffle, both drop low, explode into the sprint
SPRINT = (S + 'IMG_0613.mov', 10.0, 9.0, 11.9)              # sprints
BANDS = (S + 'IMG_9898.mov', 3.0, 0.3, 6.2)                 # band arm care
HANDS_ON = (S + 'IMG_4651.mov', 11.0, 6.2, 16.0)            # coach hands-on with an arm care drill
# D only: the 4 clips for "99% of big leaguers"
D_THROW1 = (S + 'IMG_3086.mov', 2.5, 1.4, 3.6)              # hop and throw
D_THROW2 = (S + 'IMG_3086.mov', 6.2, 5.0, 7.35)             # second hop and throw
D_STICK_THROW1 = (S + 'IMG_3085.mov', 6.2, 5.0, 7.2)        # full throwing motion with the stick
D_STICK_THROW2 = (S + 'IMG_3085.mov', 11.3, 9.6, 12.25)     # second throwing motion
D_STICK_PATH1 = (S + 'IMG_3085.mov', 3.6, 2.5, 4.6)         # arm path drill
D_STICK_PATH2 = (S + 'IMG_3085.mov', 8.4, 7.3, 9.3)         # arm path drill
D_KNEEL = (S + 'IMG_3081.mov', 1.95, 0.6, 2.3)              # half-kneeling throw
D_SEATED = (S + 'IMG_3079.mov', 2.35, 1.2, 3.4)              # seated throw: building from the ground up
D_FACE = (S + 'IMG_2772_face_zoom.mov', 3.63, 0.0, 3.633)      # throw, then he turns to the camera (zoom baked in); ends on his face

ADS = {
    # If your son pitches, know this before spring tryouts: opens on the hard throw right behind the arm
    # -> Tryout coaches look for VELOCITY COMMAND CLEAN MECHANICS -> The time to build them IS NOW
    # 'before' is boxed in the hook; each card about 3s, changing on a cut
    'a': dict(beat='gen/beat3.mp3', skip=2.0, norm=False, cuts=[2.4, 3.6, 5.2, 6.8, 8.4, 10.0, 12.8, 14.6, 16.6],
              card_cuts=[1, 3, 5, 6],
              hook="lead=If%20your%20son%20pitches%2C&mid=know%20this%20before&big=spring%20tryouts&em=before",
              shots=[CLOSE_THROW, COPY_DELIVERY, LEGLIFT, MOUND_SCREEN, BANDS, HANDS_ON, COACH_PITCH, BULLPEN, LONG_TOSS]),
    # Velocity stuck? Here's how to throw harder
    # -> Velocity starts low (crow-hop jumps, sprints): LEGS · HIPS THEN THE ARM -> Fix the sequence (pitching)
    # Text changes sit on cuts (card_cuts) and each card gets about 3s; one long shot per card in the middle
    'b': dict(beat='gen/beat-b.mp3', skip=0.2, norm=True, cuts=[1.6, 3.0, 4.6, 6.0, 9.2, 12.2, 14.0, 15.8],
              card_cuts=[1, 3, 4, 5],
              hook="lead=Velocity%20stuck%3F&mid=here's%20how%20to&big=throw%20harder",
              shots=[CLOSE_THROW, BACKPEDAL, LONG_TOSS, SPRINT, LEGLIFT, MOUND_SCREEN, HANDS_ON, BULLPEN]),
    # Nobody tells parents this about velocity
    # -> More throwing won't fix it: VELOCITY IS BUILT -> It comes from MECHANICS STRENGTH A HEALTHY ARM
    'c': dict(beat='gen/beat-c1.mp3', skip=2.7, norm=False, cuts=[1.6, 3.0, 6.0, 7.6, 9.2, 12.0, 14.0, 15.8],
              card_cuts=[1, 2, 4, 5],   # each card about 3s, changing on a cut
              hook="lead=Nobody%20tells%20parents&mid=this%20about&big=velocity",
              shots=[COACH_WATCH, THROW_0323, SHUFFLE, BANDS, HANDS_ON, COACH_PITCH, COPY_DELIVERY, LONG_TOSS]),
    # 99% of big leaguers do this before spring: only its own 4 clips, 7 shots, every cut on a beat
    # -> They build the arm up WEEKS BEFORE THE FIRST PITCH -> With a real plan THROWING · STRENGTH ARM CARE
    # opens on the face clip for the whole hook; text changes on cuts; the drop (12.4) cuts to the last throw
    # the face clip plays to its last frame (3.6s); the beat's drop (video 12.0) starts the Spring Ready card
    'd': dict(beat='gen/beat-d2a.mp3', skip=0.0, norm=True, cuts=[3.6, 5.0, 6.4, 8.0, 9.6, 11.0, 12.4, 14.2, 16.2],
              card_cuts=[0, 2, 4, 6],
              hook="lead=99%25%20of%20big%20leaguers&mid=do%20this%20before&big=spring",
              shots=[D_FACE, D_THROW1, D_STICK_THROW1, D_SEATED, D_KNEEL, COACH_PITCH, MOUND_SCREEN, BULLPEN, LEGLIFT]),  # every clip file used once
    # Holiday Special: same look as the Spring ads, its own beat; the beat's drop lands on the Holiday Special card
    'h': dict(beat='gen/beat-d2b.mp3', skip=0.6, norm=False,
              cuts=[1.6, 3.0, 4.4, 5.8, 7.2, 8.6, 10.9, 12.9, 14.8], card_cuts=[1, 3, 5, 6],
              hook="lead=Keep%20him%20throwing&mid=over%20the&big=holidays",
              shots=[COPY_DELIVERY, MOUND_SCREEN, LEGLIFT, BANDS, COACH_WATCH, LONG_TOSS, COACH_PITCH, HANDS_ON, BULLPEN]),
}


def onsets(path, skip):
    """Drum hits of the beat, in video time (seconds after the skip)."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(skip), '-i', path, '-ac', '1', '-ar', '22050',
                          '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    sr, h = 22050, 256
    fr = np.lib.stride_tricks.sliding_window_view(x, 1024)[::h]
    spec = np.abs(np.fft.rfft(fr * np.hanning(1024), axis=1))
    fl = np.maximum(np.diff(np.log1p(spec), axis=0), 0).sum(1)
    fl = (fl - fl.mean()) / fl.std()
    t = np.arange(len(fl)) * h / sr
    return [(t[i], fl[i]) for i in range(1, len(fl) - 1) if fl[i] > fl[i - 1] and fl[i] >= fl[i + 1] and fl[i] > 1.0]


def snap(cuts, hits):
    """Move each cut to the strongest hit within 0.15s, on whole frames."""
    out = []
    for c in cuts:
        near = [(s, t) for t, s in hits if abs(t - c) <= 0.15]
        t = max(near)[1] if near else c
        out.append(round(t * 30) / 30)
    return out


def place(shot, length):
    f, p, lo, hi = shot
    if hi - lo < length - 1e-6:
        sys.exit(f'{f} window {hi - lo:.2f}s is shorter than its {length:.2f}s slot')
    s = min(max(p - length * 0.55, lo), hi - length)
    return f'{f}@{s:.3f}+{length:.3f}'


# no-text versions are shorter, and differ in length from each other to test what holds attention:
# h: 4 shots (about 10s with the logo ending), c: 5 shots (about 13s); the text versions run about 19-20s
NOTEXT_SHOTS = {'h': 4, 'c': 5}


def build(v):
    # "cn" = ad c with no text on screen at all (no hook, no cards): same clips and beat,
    # the caption carries the words; it still ends on the logo, motto, Instagram and location
    notext = v.endswith('n')
    ad = ADS[v[0]]
    cuts = snap(ad.get('cuts', TEMPLATE), onsets(os.path.join(HERE, ad['beat']), ad['skip']))
    if notext:   # shorter cut: only the first shots, the logo lands on the next cut
        cuts = cuts[:NOTEXT_SHOTS[v[0]]]
    lens = [round(b - a, 3) for a, b in zip([0] + cuts[:-1], cuts)]
    logo = cuts[-1]
    clips = [place(s, L) for s, L in zip(ad['shots'], lens)]
    hook = HOOK
    if notext:   # no hook; four blank cards just fill the clip time
        hook = 0
        cards = [round(logo / 4, 3)] * 3
        cards.append(round(logo - sum(cards), 3))
    elif 'card_cuts' in ad:   # each card starts exactly on one of the cuts
        edges = [cuts[i] for i in ad['card_cuts']] + [logo]
        hook = edges[0]
        cards = [round(y - x, 3) for x, y in zip(edges, edges[1:])]
    else:
        cards = list(CARDS)
        cards.append(round(logo - HOOK - sum(cards), 3))
    print(f'{v}: cuts {cuts}\n   ' + '\n   '.join(clips), flush=True)
    music = ad['beat']
    with tempfile.TemporaryDirectory() as tmp:
        if ad['norm']:   # the quiet intro of this beat is brought up to the level of the rest
            music = os.path.join(tmp, 'beat.wav')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', ad['beat'], '-af',
                            'dynaudnorm=f=200:g=31:p=0.9', music], check=True)
        base = os.path.join(tmp, 'base.mp4')
        subprocess.run(['python3', 'build-reel.py', *clips, '--music', f"{music}@{ad['skip']}",
                        *(['--cards', 'cards-hooks.html?blank=1', '--card-lens', ','.join(str(round(c, 3)) for c in [hook + cards[0]] + cards[1:])]
                          if notext else
                          ['--hook', f"hook.html?{ad['hook']}@{hook}", '--cards', f'cards-hooks.html?v={v}',
                           '--card-lens', ','.join(str(c) for c in cards), '--badge', BADGE, '--badge-card', '1',
                           '--black-after', '0.8']),
                        '--hold', '1.6', '-o', base],
                       check=True, stdout=subprocess.DEVNULL)
        end = logo + 4.0   # logo, the motto about a second later, then the Instagram + location line
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', base, '-loop', '1', '-t', f'{end:.3f}', '-i', 'motto.png', '-loop', '1', '-t', f'{end:.3f}', '-i', 'social.png',
                        '-filter_complex',
                        f'[1:v]format=rgba,fade=in:st={logo + 1.1:.3f}:d=0.35:alpha=1,fade=out:st={logo + 3.6:.3f}:d=0.4:alpha=1[m];'
                        f'[2:v]format=rgba,fade=in:st={logo + 1.6:.3f}:d=0.35:alpha=1[s];'
                        # the motto rises 70px into place as it fades in
                        f"[0:v][m]overlay=x=0:y='70*max(0,1-(t-{logo + 1.1:.3f})/0.4)':shortest=1[vm];"
                        f"[vm][s]overlay=x=0:y='40*max(0,1-(t-{logo + 1.6:.3f})/0.4)':shortest=1,fade=t=out:st={end - 0.45:.3f}:d=0.45[v];"
                        f'[0:a]afade=t=out:st={end - 0.6:.3f}:d=0.6[a]',
                        '-map', '[v]', '-map', '[a]', '-t', f'{end:.3f}', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
                        '-preset', 'medium', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'spring-ad-{v}.mp4'], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', '1.2', '-i', f'spring-ad-{v}.mp4', '-frames:v', '1',
                    '-q:v', '2', f'spring-ad-{v}-thumb.jpg'], check=True)
    print(f'done {v}', flush=True)


if __name__ == '__main__':
    os.chdir(HERE)
    for v in sys.argv[1:] or 'abcd':
        build(v)
