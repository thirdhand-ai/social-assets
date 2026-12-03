import sys, os, re, json, shutil, subprocess
reel = sys.argv[1]; REPO = '/home/claude/social-assets/reels'; W = f'/tmp/duet_{reel}'
T = json.load(open(f'/tmp/work/vo/{reel}_timing_v1.json'))
if os.path.exists(W): shutil.rmtree(W)
shutil.copytree(f'{REPO}/{reel}/src', W)
starts = [0.0] + [round(T[str(k)]['start'] - 0.12, 2) for k in (2,3,4,5,6,7)]   # scene 7 starts at key 7
total = round(T['total'] + 1.3, 2)
scenes = [(starts[i], starts[i+1] if i < 6 else total) for i in range(7)]
b = open(f'{W}/build.py').read()
b = re.sub(r'^SCENES = \[.*\]$', 'SCENES = ' + repr(scenes), b, count=1, flags=re.M)
b = b.replace('def caption(lines, lt', 'TNOW = [9.0]\ndef caption(lines, lt', 1) if 'TNOW' not in b else b
# gate caption opacity by global time (clean first frame)
b = re.sub(r'(\n    [ok] = ease\(\(lt - 0\.\d+\) / 0\.\d+\))', r'\1 * max(0.0, min(1.0, (TNOW[0] - 0.7) / 0.3))', b, count=1)
b = b.replace('def frame_svg(t):\n', 'def frame_svg(t):\n    TNOW[0] = t\n', 1)
if not re.search(r'def scene1\(lt, t\):\n    lt = lt \+', b): b = b.replace('def scene1(lt, t):\n', 'def scene1(lt, t):\n    lt = lt + 1.0  # cover fully built at t=0\n', 1)
b = b.replace('x = 60 - 1000 * (1 - k)', 'x = 60 - 1100 * (1 - k)')
open(f'{W}/build.py', 'w').write(b)
# music: new duration + scene pings
m = open(f'{W}/music.py').read()
m = re.sub(r'(\bD\s*=\s*float\(sys\.argv\[1\]\) if len\(sys\.argv\) > 1 else )[\d.]+', r'\g<1>' + str(total), m)
m = re.sub(r'\bDUR = [\d.]+', f'DUR = {total}', m)
m = re.sub(r'for st in \[[\d., ]+\]:', 'for st in ' + repr([0.05] + starts[1:]) + ':', m)
open(f'{W}/music.py', 'w').write(m)
env = dict(os.environ, FRAMEDIR=f'{W}/frames', FRAMES_DIR=f'{W}/frames')
subprocess.run([sys.executable, 'fonts.py'], cwd=W, env=env, check=True)
os.makedirs(f'{W}/frames', exist_ok=True)
subprocess.run([sys.executable, 'build.py'], cwd=W, env=env, check=True)
margs = [str(total), f'{W}/music.wav'] if 'float(sys.argv[1])' in m else [f'{W}/music.wav']
subprocess.run([sys.executable, 'music.py'] + margs, cwd=W, env=env, check=True)
vo = f'/tmp/work/vo/{reel}_voiceover_v1.wav'
fc = ('[1:a]asplit[v1][v2];[2:a]volume=0.55[m];[m][v1]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=350[d];'
      '[d][v2]amix=inputs=2:weights=0.55 1:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-i', f'{W}/frames/f%04d.png', '-i', vo, '-i', f'{W}/music.wav',
                '-filter_complex', fc, '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '192k', '-t', str(total), '-movflags', '+faststart', f'{W}/reel.mp4'], check=True)
print('done', total)
