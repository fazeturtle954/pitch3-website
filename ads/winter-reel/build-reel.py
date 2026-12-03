#!/usr/bin/env python3
"""Rebuild the Winter story reel (v4 template) with new clips.

Usage:
  python3 ads/winter-reel/build-reel.py CLIP1 CLIP2 ... CLIP7 [-o out.mp4]

Each clip can be "path" or "path@start" (seconds into the clip to start from),
or "path@start+length" to set each shot's own length (all must add to 15.1s or 10.7s),
or "path@start+length~0.5" to also play it in slow motion (0.5 = half speed).
iPhone HDR clips must be converted first or they look flat and grey:
  swift ads/winter-reel/hdr2sdr.swift IN.MOV clips/sdr/OUT.mov
Clips are cropped to fill 1080x1920. Cut lengths, text cards, beat and the
PITCH3 logo ending all match v4 (ads/winter-reel/v4-reference.mp4).
"""
import argparse, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# v4 timing: 7 shots totalling 15.1s, then the 3s logo ending
SHOTS = [1.9, 1.9, 2.1, 2.1, 2.2, 2.9, 2.0]
CARDS = [(1, 0.0, 3.9), (2, 3.9, 7.8), (3, 7.8, 11.7), (4, 11.7, 15.1)]
AUDIO = os.path.join(HERE, "v4-audio.m4a")          # beat + sound logo, 18.1s
OUTRO = os.path.join(ROOT, "brand/outro/pitch3-outro-vertical.mp4")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"failed: {' '.join(cmd)}\n{r.stderr[-1500:]}")


def render_cards(tmp, cards_file="cards.html"):
    paths = []
    for n, _, _ in CARDS:
        out = os.path.join(tmp, f"card{n}.png")
        run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
             "--default-background-color=00000000", "--virtual-time-budget=6000",
             "--window-size=1080,1920", f"--screenshot={out}",
             f"file://{HERE}/{cards_file}?card={n}"])
        paths.append(out)
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="+")
    ap.add_argument("-o", "--out", default=os.path.join(HERE, "winter-reel.mp4"))
    ap.add_argument("--cards", default="cards.html", help="card wording file in this folder")
    ap.add_argument("--music", help="use this track instead of the v4 beat: PATH or PATH@seconds-to-skip "
                                    "(line its big hit up with the logo cut)")
    a = ap.parse_args()
    clips = list(a.clips)
    shots = SHOTS
    if all("+" in c.rpartition("@")[2] for c in clips):
        # every clip gives its own length: "path@start+length"; they must add up to 15.1s
        # optional "~speed" after the length, e.g. "+1.2~0.5" = 1.2s on screen at half speed
        tails = [c.rpartition("+")[2] for c in clips]
        shots = [float(t.partition("~")[0]) for t in tails]
        speeds = [float(t.partition("~")[2] or 1) for t in tails]
        clips = [c.rpartition("+")[0] for c in clips]
        total = sum(shots)
    else:
        speeds = [1.0] * len(SHOTS)
        total = 15.1
        if len(clips) < len(SHOTS):        # reuse clips in order if fewer than 7
            clips = [clips[i % len(clips)] for i in range(len(SHOTS))]
        clips = clips[:len(SHOTS)]

    with tempfile.TemporaryDirectory() as tmp:
        cards = render_cards(tmp, a.cards)
        inputs, chains = [], []
        for i, (spec, dur, sp) in enumerate(zip(clips, shots, speeds)):
            path, _, start = spec.rpartition("@") if "@" in spec else (spec, "", "")
            inputs += ["-ss", start or "0", "-t", f"{dur * sp + 0.1:.3f}", "-i", path]
            slow = ("" if sp == 1 else
                    f"minterpolate=fps={30 / sp:.0f}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,setpts=PTS/{sp},")
            chains.append(f"[{i}:v]setpts=PTS-STARTPTS,{slow}scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
                          f"crop=1080:1920,setsar=1,fps=30,trim=duration={dur},setpts=PTS-STARTPTS[v{i}]")
        k = len(shots)
        chains.append("".join(f"[v{i}]" for i in range(k)) + f"concat=n={k}:v=1:a=0[base]")
        last = "base"
        f = total / 15.1                    # shorter cut: cards scale to fit
        for j, (n, t0, t1) in enumerate(CARDS):
            t0, t1 = t0 * f, t1 * f
            inputs += ["-i", cards[j]]
            chains.append(f"[{last}][{k + j}:v]overlay=0:0:enable='between(t,{t0},{t1 - 0.001})'[o{j}]")
            last = f"o{j}"
        o = k + len(CARDS)
        music, _, skip = (a.music or AUDIO).partition("@")
        inputs += ["-i", OUTRO, "-ss", skip or "0", "-i", music]
        chains.append(f"[{o}:v]scale=1080:1920,setsar=1,fps=30[out]")
        chains.append(f"[{last}][out]concat=n=2:v=1:a=0[v]")
        # beat for the clip section, then the sound logo exactly on the logo cut
        # Short cut: jump from the 9.62s drum hit to the identical 14.02s hit in v4, so the
        # beat never skips. That puts the logo cut at 9.62 + (15.1 - 14.02) = 10.70s.
        if a.music:
            chains.append(f"[{o + 1}:a]asetpts=PTS-STARTPTS,apad[a]")
        else:
          cut, resume = (15.1, 15.1) if abs(total - 15.1) < 0.01 else (9.62, 14.02)
          if abs(total - (cut + 15.1 - resume)) > 0.05:
              sys.exit(f"clips add up to {total:.2f}s; they must add up to 15.1s or 10.7s to stay on the beat")
          chains.append(f"[{o + 1}:a]asplit=2[a1][a2];[a1]atrim=0:{cut + 0.01},asetpts=PTS-STARTPTS[ab];"
                      f"[a2]atrim={resume - 0.01},asetpts=PTS-STARTPTS[al];[ab][al]acrossfade=d=0.02:c1=tri:c2=tri[a]")
        run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chains),
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-crf", "16", "-preset", "slow", "-color_primaries", "bt709",
             "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k",
             "-movflags", "+faststart", "-shortest", a.out])
    print(a.out)


if __name__ == "__main__":
    main()
