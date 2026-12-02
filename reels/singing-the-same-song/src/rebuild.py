#!/usr/bin/env python3
"""Rebuild this reel from source on any machine (Linux, macOS, WSL).

Needs: Python 3 with pillow, numpy, fonttools and brotli
       (pip install pillow numpy fonttools brotli), plus rsvg-convert (librsvg)
       and ffmpeg on PATH, and Node.js/npm the first time, to fetch the fonts.
       Debian/Ubuntu: apt-get install librsvg2-bin ffmpeg nodejs npm
       macOS:         brew install librsvg ffmpeg node

python3 rebuild.py [OUTDIR]    default OUTDIR is src/out/
python3 build.py stills 1.2 4.5 ...    one PNG per time in seconds (STILLDIR sets where)

Optional environment variables:
  FONTSRC   folder holding the @fontsource packages (skips the npm download)
  FONTDIR   where the converted fonts go (default src/fonts/)
  FRAMEDIR  where the video frames go (default src/frames/)
"""
import os, sys, re, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
SLUG = 'thirdhandai-reel-singing-the-same-song'
PY = sys.executable


def need(tool, hint):
    if not shutil.which(tool):
        sys.exit(f'rebuild.py: {tool} not found. {hint}')


def run(cmd, **kw):
    print('+', ' '.join(cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, 'out')
    os.makedirs(out, exist_ok=True)
    need('rsvg-convert', 'Install librsvg (apt-get install librsvg2-bin, or brew install librsvg).')
    need('ffmpeg', 'Install ffmpeg (apt-get install ffmpeg, or brew install ffmpeg).')
    src = open(os.path.join(HERE, 'build.py')).read()
    if 'FRAMEDIR' in src or 'FRAMES_DIR' in src:
        frames = os.path.abspath(os.environ.get('FRAMEDIR') or os.environ.get('FRAMES_DIR') or os.path.join(HERE, 'frames'))
    else:
        frames = os.path.join(HERE, 'frames')  # this build.py always writes to src/frames/
    env = dict(os.environ, FRAMEDIR=frames, FRAMES_DIR=frames)
    m = re.search(r'^FPS\s*=\s*(\d+)', src, re.M)
    fps = int(m.group(1)) if m else 30

    run([PY, 'fonts.py'], cwd=HERE, env=env)
    if os.path.isdir(frames):
        for f in os.listdir(frames):
            if re.fullmatch(r'f\d{4}\.png', f):
                os.remove(os.path.join(frames, f))
    run([PY, 'build.py'], cwd=HERE, env=env)
    wav = os.path.join(HERE, 'music.wav')
    dur = subprocess.run([PY, '-c', 'import build; print(build.DUR)'], cwd=HERE, env=env,
                         check=True, capture_output=True, text=True).stdout.split()[-1]
    msrc = open(os.path.join(HERE, 'music.py')).read()
    if 'float(sys.argv[1])' in msrc:
        margs = [dur, wav]          # music.py SECONDS OUT.wav
    elif 'float(sys.argv[2])' in msrc:
        margs = [wav, dur]          # music.py OUT.wav SECONDS
    else:
        margs = [wav]               # music.py OUT.wav (length is set inside)
    run([PY, 'music.py'] + margs, cwd=HERE, env=env)

    vin = ['-framerate', str(fps), '-i', os.path.join(frames, 'f%04d.png')]
    vout = (['-r', '30'] if fps != 30 else []) + ['-c:v', 'libx264', '-crf', '18', '-preset', 'slow',
                                                 '-pix_fmt', 'yuv420p', '-movflags', '+faststart']
    run(['ffmpeg', '-y', '-v', 'error'] + vin + ['-i', wav] + vout +
        ['-c:a', 'aac', '-b:a', '192k', '-shortest', os.path.join(out, SLUG + '.mp4')])
    run(['ffmpeg', '-y', '-v', 'error'] + vin + vout + [os.path.join(out, SLUG + '-silent.mp4')])
    print('done:', os.path.join(out, SLUG + '.mp4'), 'and', SLUG + '-silent.mp4')


if __name__ == '__main__':
    main()
