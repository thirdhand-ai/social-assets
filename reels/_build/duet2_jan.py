import sys, os, re, json, shutil, subprocess
reel = sys.argv[1]; REPO = '/home/claude/social-assets/reels'; W = f'/tmp/duet_{reel}'
T = json.load(open(f'/tmp/work/vo/{reel}_timing_v1.json'))
REMUX = bool(os.environ.get('REMUX'))
if not REMUX and os.path.exists(W): shutil.rmtree(W)
if not REMUX: shutil.copytree(f'/tmp/w_{reel}', W, ignore=shutil.ignore_patterns('frames', 'st', '__pycache__'))
starts = [0.0] + [round(T[str(k)]['start'] - 0.12, 2) for k in (2, 3, 4, 5, 6, 7)]
total = round(T['total'] + 1.3, 2)
scenes = [(starts[i], starts[i + 1] if i < 6 else total) for i in range(7)]
b = open(f'{W}/build.py').read()
b = re.sub(r'^SCENES = \[.*\]$', 'SCENES = ' + repr(scenes), b, count=1, flags=re.M)
# wrapper: clean first frame (scene 1 already built at t=0), captions gated until 0.7s
m = re.search(r'^def frame_svg\((\w+)(, n=0)?\):', b, flags=re.M)
arg = m.group(1)
extra = ', n' if m.group(2) else ''
conv = 'n / FPS' if arg == 'n' else 'n'
wrapper = f'''TNOW = [9.0]
_cap_orig = caption
def caption(*a, **k):
    s = _cap_orig(*a, **k)
    g = max(0.0, min(1.0, (TNOW[0] - 0.7) / 0.3))
    return s if g >= 1.0 else (f'<g opacity="{{g:.3f}}">' + s + '</g>' if g > 0 else '')
def frame_svg({arg}{m.group(2) or ""}):
    t_real = {conv.replace('n', arg)}
    TNOW[0] = t_real
    S1 = SCENES[0][1]
    OFF = float(os.environ.get('OFF', '1.0'))
    t2 = t_real if t_real >= S1 else OFF + t_real * (S1 - OFF) / S1
    return _frame_svg_orig({'t2 * FPS' if arg == 'n' else 't2'}{extra})
def _frame_svg_orig({arg}{m.group(2) or ""}):'''
b = b.replace(m.group(0), wrapper, 1)
if not REMUX: open(f'{W}/build.py', 'w').write(b)
env = dict(os.environ, FRAMEDIR=f'{W}/frames', FRAMES_DIR=f'{W}/frames')
os.makedirs(f'{W}/frames', exist_ok=True)
if not REMUX: subprocess.run([sys.executable, 'build.py'], cwd=W, env=env, check=True)
mp = f'{W}/music.wav'
if reel in ('shop-with-no-story', 'review-bowl'): margs = [mp, str(total)]
elif reel == 'website-heist': margs = [str(total), mp, str(round(starts[5] + 2.2, 2))]
elif reel == 'speak-customer': margs = [str(total), mp, str(starts[4])]
else: margs = [str(total), mp]
if not REMUX: subprocess.run([sys.executable, 'music.py'] + margs, cwd=W, env=env, check=True)
vo = f'/tmp/work/vo/{reel}_voiceover_v1.wav'
_r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mp, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
_mi = float(_r.split('Integrated loudness:')[1].split('I:')[1].split('LUFS')[0])
fc = (f'[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0[v];[2:a]aresample=48000,acompressor=threshold=-24dB:ratio=3:attack=20:release=300,volume={-32 - _mi + 1.5:.2f}dB,afade=t=in:st=0:d=1.0[m];'
      '[m][v]amix=inputs=2:weights=1 1:normalize=0,alimiter=limit=0.84:attack=4:release=80:level=false,aresample=48000[a]')
_b = open(f'{W}/build.py').read(); _m = re.search(r'^W, H, FPS = \d+, \d+, (\d+)', _b, re.M) or re.search(r'^FPS = (\d+)', _b, re.M); fps = _m.group(1)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', fps, '-i', f'{W}/frames/f%04d.png', '-i', vo, '-i', mp,
                '-filter_complex', fc, '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-r', '30', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '224k', '-ar', '48000', '-t', str(total), '-movflags', '+faststart', f'{W}/reel.mp4'], check=True)
print('done', total)
