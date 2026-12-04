"""Bake a zoom onto the pitcher's face at the end of IMG_2772_face, frame by frame.
The face position over time was traced from the clip (1080x1920 frame coordinates)."""
import subprocess, numpy as np
from PIL import Image
SRC, OUT = 'clips/sdr/IMG_2772_face.mov', 'clips/sdr/IMG_2772_face_zoom.mov'
W, H, FPS = 1080, 1920, 30
TRACK = [(2.8, 340, 900), (3.0, 300, 845), (3.2, 320, 835), (3.4, 380, 860), (3.65, 430, 870)]
T0, T1, ZMAX = 2.8, 3.55, 2.8          # zoom eases in over these seconds, up to 2.8x
TARGET = (540, 1000)                    # where the face ends up on screen

def face(t):
    ts = [p[0] for p in TRACK]
    return np.interp(t, ts, [p[1] for p in TRACK]), np.interp(t, ts, [p[2] for p in TRACK])

dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-vf',
    f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS}',
    '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
    '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '12', '-preset', 'slow', '-pix_fmt', 'yuv420p',
    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', OUT], stdin=subprocess.PIPE)
i = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    t = i / FPS
    u = min(max((t - T0) / (T1 - T0), 0), 1)
    e = u * u * (3 - 2 * u)
    z = 1 + (ZMAX - 1) * e
    img = Image.frombytes('RGB', (W, H), buf)
    if z > 1.001:
        fx, fy = face(t)
        sx, sy = fx + (TARGET[0] - fx) * e, fy + (TARGET[1] - fy) * e   # face's spot on screen
        cw, ch = W / z, H / z
        x0 = min(max(fx - sx / z, 0), W - cw)
        y0 = min(max(fy - sy / z, 0), H - ch)
        img = img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
    enc.stdin.write(img.tobytes())
    i += 1
enc.stdin.close(); enc.wait(); dec.wait()
print(i, 'frames')
