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
             f"file://{HERE}/{cards_file}{'&' if '?' in cards_file else '?'}card={n}"])
        paths.append(out)
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="+")
    ap.add_argument("-o", "--out", default=os.path.join(HERE, "winter-reel.mp4"))
    ap.add_argument("--cards", default="cards.html", help="card wording file in this folder")
    ap.add_argument("--music", help="use this track instead of the v4 beat: PATH or PATH@seconds-to-skip "
                                    "(line its big hit up with the logo cut)")
    ap.add_argument("--hook", help="HTML@seconds: show this caption alone from the start for that long, "
                                   "then fade it out as the first card fades in (cards fit the rest)")
    ap.add_argument("--card-lens", help="seconds each card stays up, e.g. 2.2,2.2,2.2,3.8 "
                                        "(must add up to the clip time after the hook)")
    ap.add_argument("--hold", type=float, default=1.2, help="seconds to hold the last logo frame")
    ap.add_argument("--black-after", type=float, help="seconds after the last card appears: the clips fade to black "
                                                       "behind it so the card reads on black until the logo")
    ap.add_argument("--badge-card", type=int, default=4, help="which card carries the --badge billboard (1-4)")
    ap.add_argument("--badge", help="X,Y: that card's billboard layer (cards file &part=badge) punches in "
                                    "0.25s after the card and keeps a slow pulse; X,Y is its centre")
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
        hook_html, _, hook_len = (a.hook or "").partition("@")
        hook_len = float(hook_len or 0)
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
        f = (total - hook_len) / 15.1       # shorter cut or a hook up front: cards scale to fit
        if a.card_lens:
            lens = [float(x) for x in a.card_lens.split(",")]
            if abs(sum(lens) - (total - hook_len)) > 0.01:
                sys.exit(f"card lengths add up to {sum(lens):.2f}s, need {total - hook_len:.2f}s")
            edges = [hook_len + sum(lens[:i]) for i in range(len(lens) + 1)]
            times = [(n, edges[i], edges[i + 1]) for i, (n, _, _) in enumerate(CARDS)]
        else:
            times = [(n, hook_len + t0 * f, hook_len + t1 * f) for n, t0, t1 in CARDS]
        if a.black_after is not None:
            tb = times[-1][1] + a.black_after
            chains[-1] = chains[-1].replace("[base]", "[base0]")
            chains.append(f"[base0]fade=t=out:st={tb:.3f}:d=0.45[base]")
        for j, (n, t0, t1) in enumerate(times):
            if j == 0 and hook_len:         # first card fades in as the hook fades out
                inputs += ["-loop", "1", "-t", f"{t1:.3f}", "-i", cards[j]]
                chains.append(f"[{k + j}:v]format=rgba,fade=t=in:st={t0:.3f}:d=0.3:alpha=1[c0]")
                chains.append(f"[{last}][c0]overlay=0:0:enable='between(t,{t0 - 0.2:.3f},{t1 - 0.001:.3f})'[o{j}]")
            else:
                inputs += ["-i", cards[j]]
                chains.append(f"[{last}][{k + j}:v]overlay=0:0:enable='between(t,{t0},{t1 - 0.001})'[o{j}]")
            last = f"o{j}"
        o = k + len(CARDS)
        if hook_len:
            hook_png = os.path.join(tmp, "hook.png")
            run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                 "--default-background-color=00000000", "--virtual-time-budget=6000",
                 "--window-size=1080,1920", f"--screenshot={hook_png}", f"file://{HERE}/{hook_html}"])
            inputs += ["-loop", "1", "-t", f"{hook_len + 0.1:.3f}", "-i", hook_png]
            # pop in: starts 12% larger and settles over 0.25s, anchored on the text (y about 430)
            pop = "if(lt(t,0.25),1.12-0.48*t,1)"
            chains.append(f"[{o}:v]format=rgba,fade=t=in:st=0:d=0.15:alpha=1,"
                          f"fade=t=out:st={hook_len - 0.3:.3f}:d=0.3:alpha=1,"
                          f"scale=w='trunc(1080*{pop}/2)*2':h='trunc(1920*{pop}/2)*2':eval=frame[hk]")
            chains.append(f"[{last}][hk]overlay=x='(W-w)/2':y='430*(1-h/1920)':eof_action=pass[hko]")
            last = "hko"
            o += 1
        if a.badge:
            bx, by = (float(v) for v in a.badge.split(","))
            badge_png = os.path.join(tmp, "badge.png")
            q = '&' if '?' in a.cards else '?'
            run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                 "--default-background-color=00000000", "--virtual-time-budget=6000",
                 "--window-size=1080,1920", f"--screenshot={badge_png}", f"file://{HERE}/{a.cards}{q}card={a.badge_card}&part=badge"])
            _, b0, b1 = times[a.badge_card - 1]
            b0 += 0.25
            inputs += ["-loop", "1", "-t", f"{b1:.3f}", "-i", badge_png]
            # punch in from 135% to 100% in 0.2s, then breathe +-3% every 0.9s
            sc = (f"if(lt(t,{b0:.3f}),1.35,if(lt(t,{b0 + 0.2:.3f}),1.35-1.75*(t-{b0:.3f}),"
                  f"1+0.03*sin(2*PI*(t-{b0 + 0.2:.3f})/0.9)))")
            chains.append(f"[{o}:v]format=rgba,fade=t=in:st={b0:.3f}:d=0.08:alpha=1,"
                          f"scale=w='trunc(1080*{sc}/2)*2':h='trunc(1920*{sc}/2)*2':eval=frame[bd]")
            chains.append(f"[{last}][bd]overlay=x='{bx}*(1-w/1080)':y='{by}*(1-h/1920)':"
                          f"enable='between(t,{b0:.3f},{b1 - 0.001:.3f})'[bdo]")
            last = "bdo"
            o += 1
        music, _, skip = (a.music or AUDIO).partition("@")
        inputs += ["-i", OUTRO, "-ss", skip or "0", "-i", music]
        # logo ending lands with a hit: white flash and a zoom punch from 135% down to 100% in 0.35s
        zs = "(1+0.35*max(0,1-t/0.35))"
        # the outro's own fade-out (after 2.4s) is cut; its logo frame is held so the motto can come in later
        chains.append(f"[{o}:v]scale=1080:1920,setsar=1,fps=30,"
                      f"scale=w='trunc(1080*{zs}/2)*2':h='trunc(1920*{zs}/2)*2':eval=frame,crop=1080:1920,"
                      f"fade=t=in:st=0:d=0.3:color=white,trim=duration=2.4,tpad=stop_mode=clone:stop_duration={a.hold}[out]")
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
