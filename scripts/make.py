"""3D sentence reel.
  make.py check                          what is installed
  make.py new <job>                      a new job folder
  make.py look <job> <scene> <second>    one picture of a scene's object (scenes count from 1)
  make.py build <job> [--draft] [--fresh]"""
import glob
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
FPS, HALF = 30, .17                 # HALF: half of the change between two scenes
READY = ('chain', 'stairs', 'beads', 'flag', 'rope', 'tree', 'candle')
WIN = os.name == 'nt'


def run(*a, **k):
    r = subprocess.run([str(x) for x in a], **k)
    if r.returncode:
        sys.exit(f'failed: {" ".join(str(x) for x in a)[:300]}')
    return r


def blender():
    spots = [os.environ.get('BLENDER', ''), shutil.which('blender') or '', '/Applications/Blender.app/Contents/MacOS/Blender']
    for root in (os.environ.get('ProgramFiles', r'C:\Program Files'), r'D:\Program Files'):
        spots += sorted(glob.glob(root + r'\Blender Foundation\Blender *\blender.exe'), reverse=True)
    return next((s for s in spots if s and os.path.isfile(s)), None)


def check():
    bad = 0
    for n, ok in (('ffmpeg', shutil.which('ffmpeg')), ('ffprobe', shutil.which('ffprobe')), ('Node.js', shutil.which('node')), ('npx', shutil.which('npx')), ('Blender', blender())):
        print(f'{"ok     " if ok else "MISSING"} {n} {ok or ""}')
        bad += not ok
    for m in ('numpy', 'cv2', 'rembg', 'onnxruntime'):
        ok = not subprocess.run([sys.executable, '-c', f'import {m}'], capture_output=True).returncode
        print(f'{"ok     " if ok else "MISSING"} Python package {m}')
        bad += not ok
    return bad


def load(job):
    d = json.loads((job / 'reel.json').read_text('utf-8-sig'))
    sc, err = d['scenes'], []
    if not (job / d['video']).is_file():
        err.append(f'no clip: {d["video"]}')
    if sc[0]['at'] != 0:
        err.append('the first scene must start at 0')
    for i, s in enumerate(sc):
        end = sc[i + 1]['at'] if i + 1 < len(sc) else d['end']
        if end - s['at'] < .6:
            err.append(f'scene {i + 1} is shorter than 0.6 s, or out of order')
        o = s.get('object')
        if o and o not in READY and not (job / o).is_file():
            err.append(f'scene {i + 1}: no object {o}')
        if o and not s['at'] <= s.get('hit', -1) <= end:
            err.append(f'scene {i + 1}: "hit" must lie inside the scene ({s["at"]} to {end})')
        for g in s['text']:
            for l in g['lines']:
                if l['tone'] not in ('soft', 'hero', 'accent'):
                    err.append(f'scene {i + 1}: unknown tone {l["tone"]}')
                for t, w in l['words']:
                    if not s['at'] - .3 <= t <= end:
                        err.append(f'scene {i + 1}: "{w}" at {t} is outside the scene')
    if err:
        sys.exit('reel.json:\n  ' + '\n  '.join(err))
    return d


def span(d, i):
    sc = d['scenes']
    a = max(0, sc[i]['at'] - HALF) if i else 0
    b = (sc[i + 1]['at'] if i + 1 < len(sc) else d['end']) + HALF
    return a, b


def objects(job, d, i, draft, only=None):
    """Render scene i's object. Returns a running process, or None when it is already done."""
    s = d['scenes'][i]
    a, b = span(d, i)
    first = round(a * FPS)
    n, hit = round(b * FPS) - first + 1, s['hit'] - first / FPS
    o = s['object']
    code = (job / o).read_bytes() if o not in READY else b''
    mark = hashlib.sha1(json.dumps([o, n, round(hit, 3), draft]).encode() + code).hexdigest()
    out = job / 'public' / 'objects' / f's{i + 1}'
    if only is None:
        if (out / 'mark').is_file() and (out / 'mark').read_text() != mark:
            shutil.rmtree(out)
        out.mkdir(parents=True, exist_ok=True)
        (out / 'mark').write_text(mark)
        if len(list(out.glob('[0-9][0-9][0-9][0-9].png'))) >= n:
            return None
    else:
        out = job / 'out' / 'look'
        out.mkdir(parents=True, exist_ok=True)
    log = open(job / 'work' / f'object-{i + 1}.log', 'w', encoding='utf-8')
    args = [blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', HERE / 'objects.py', '--', o if o in READY else (job / o).resolve(), n, hit, out.resolve(), 12 if draft else 48, 50 if draft else 100]
    if only is not None:
        args.append(round((only - a) * FPS))
    return subprocess.Popen([str(x) for x in args], stdout=log, stderr=subprocess.STDOUT)


def wait(job, jobs):
    for i, p in jobs:
        if p and p.wait():
            tail = (job / 'work' / f'object-{i + 1}.log').read_text('utf-8', 'replace')[-1500:]
            for _, q in jobs:
                if q and q.poll() is None:
                    q.terminate()
            sys.exit(f'Blender failed in scene {i + 1}:\n{tail}')


def build(job, draft, fresh):
    d, t0 = load(job), time.time()
    say = lambda x: print(f'[{time.time() - t0:5.0f} s] {x}', flush=True)
    if not blender() and any(s.get('object') for s in d['scenes']):
        sys.exit('Blender not found. Install it from blender.org, or set BLENDER to its full path.')
    work, pub, out = job / 'work', job / 'public', job / 'out'
    if fresh:
        for p in (pub / 'objects', pub / 'speaker', work):
            shutil.rmtree(p, ignore_errors=True)
    for p in (work, pub, out):
        p.mkdir(exist_ok=True)
    clip, sp = work / 'clip.mp4', d.get('speaker', {})
    src = job / d['video']
    sign = f'{src.stat().st_size} {d["end"]} {sp}'
    if not clip.is_file() or not (work / 'sign').is_file() or (work / 'sign').read_text('utf-8') != sign:
        shutil.rmtree(pub / 'speaker', ignore_errors=True)
        run('ffmpeg', '-v', 'error', '-y', '-i', src, '-t', d['end'] + 2, '-vf', f'fps={FPS},scale=640:-2', '-an', '-crf', '14', clip)
        run('ffmpeg', '-v', 'error', '-y', '-i', src, '-t', d['end'] + 2, '-vn', '-ac', '1', '-ar', '48000', work / 'voice.wav')
        (work / 'sign').write_text(sign, 'utf-8')
    have = int(run('ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', clip, capture_output=True, text=True).stdout.strip().strip(','))
    if have / FPS < d['end'] - .1:
        sys.exit(f'the clip is only {have / FPS:.1f} s long, but "end" is {d["end"]}')
    say('clip ready')

    who = [i for i, s in enumerate(d['scenes']) if s.get('speaker')]
    cuts = []
    if who:
        (pub / 'speaker').mkdir(exist_ok=True)
        ranges = ','.join(f'{round(a * FPS)}-{min(have - 1, round(b * FPS))}' for a, b in (span(d, i) for i in who))
        k = max(1, min(4, (os.cpu_count() or 4) // 4))
        cuts = [subprocess.Popen([sys.executable, str(HERE / 'cutout.py'), str(clip), str(pub / 'speaker'), str(int(sp.get('gray', True))), str(sp.get('cropBottom', 0)), ranges, str(j), str(k)]) for j in range(k)]
    todo = [i for i, s in enumerate(d['scenes']) if s.get('object')]
    for c in range(0, len(todo), 2):                    # two Blenders at a time
        wait(job, [(i, objects(job, d, i, draft)) for i in todo[c:c + 2]])
        say(f'objects {min(c + 2, len(todo))} of {len(todo)}')
    if any([p.wait() for p in cuts]):
        sys.exit('the cut-out failed, see the message above')
    say('speaker cut out')
    run(sys.executable, HERE / 'sound.py', job / 'reel.json', work / 'voice.wav', work / 'mix.wav')
    npm, npx = ('npm.cmd', 'npx.cmd') if WIN else ('npm', 'npx')
    if not (job / 'node_modules').is_dir():
        say('installing Remotion, only the first time')
        run(npm, 'install', '--no-audit', '--no-fund', '--loglevel=error', cwd=job)
    name = 'draft' if draft else 'reel'
    run(npx, 'remotion', 'render', 'src/index.ts', 'Reel', 'work/film.mp4', '--muted', '--log=error', '--crf=17', *(['--scale=0.5'] if draft else []), cwd=job)
    say('film rendered')
    run('ffmpeg', '-v', 'error', '-y', '-i', work / 'film.mp4', '-i', work / 'mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out / f'{name}.mp4')
    run('ffmpeg', '-v', 'error', '-y', '-i', out / f'{name}.mp4', '-vf', f'fps={12 / (d["end"] + 2):.4f},scale=270:-2,tile=6x2', '-frames:v', '1', out / f'{name}-sheet.jpg')
    print(run('ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,width,height:format=duration', '-of', 'csv=p=0', out / f'{name}.mp4', capture_output=True, text=True).stdout)
    say(f'done: {out / name}.mp4 and {name}-sheet.jpg')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if not a or a[0] == 'check':
        sys.exit(1 if check() else 0)
    job = pathlib.Path(a[1]).resolve()
    if a[0] == 'new':
        if job.exists() and any(job.iterdir()):
            sys.exit(f'{job} is not empty')
        shutil.copytree(HERE.parent / 'template', job, dirs_exist_ok=True)
        (job / 'public').mkdir(exist_ok=True)
        print(f'created {job}\nnow add clip.mp4 and fill in reel.json')
    elif a[0] == 'look':
        d, i = load(job), int(a[2]) - 1
        (job / 'work').mkdir(exist_ok=True)
        wait(job, [(i, objects(job, d, i, False, float(a[3])))])
        print(job / 'out' / 'look')
    elif a[0] == 'build':
        build(job, '--draft' in sys.argv, '--fresh' in sys.argv)
    else:
        sys.exit(__doc__)


main()
