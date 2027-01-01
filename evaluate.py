"""Before/after check for stops along a route. Usage: evaluate.py before|after <log> [tasks]
before = drag to the target handle, as the published android-directions.md says
after  = drag a third of a row past the target handle, as the new guide says
Needs phone-cli and adb on PATH (or PHONE_CLI) and DEVICE, Maps signed out and already opened once."""
import json, os, re, shlex, shutil, subprocess, sys, time
CLI = os.environ.get('PHONE_CLI') or shutil.which('phone-cli') or sys.exit('Set PHONE_CLI')
DEV = os.environ.get('DEVICE', 'emulator-5554')
arm, logname = sys.argv[1:3]
assert arm in ('before', 'after')
only = sys.argv[3] if len(sys.argv) > 3 else '123'
calls = 0; secs = 0.0
GAS = 'OK De Meern Utrecht⛽'
URL = 'https://www.google.com/maps/dir/?api=1&origin=Utrecht+Centraal&destination=Rotterdam+Centraal&travelmode=driving'

def phone(*a, ok=True):
    global calls, secs
    t = time.monotonic()
    p = subprocess.run([CLI, '-d', DEV, *a], capture_output=True, text=True, timeout=25)
    e = time.monotonic() - t; calls += 1; secs += e
    with open(logname, 'a') as f: print(f'{e:.3f}s  exit={p.returncode}  phone {shlex.join(a)}', file=f)
    if ok and p.returncode: raise RuntimeError(p.stdout + p.stderr)
    return p.stdout

def until(pattern, tries=12):
    for _ in range(tries):
        s = phone('snapshot', ok=False)
        if re.search(pattern, s): return s
        time.sleep(.5)
    raise RuntimeError('never saw ' + pattern)

def nodes(x):
    if isinstance(x, dict):
        yield x
        for v in x.values(): yield from nodes(v)
    elif isinstance(x, list):
        for v in x: yield from nodes(v)

def handle(label, tree):
    for n in nodes(tree):
        if 'Drag stop ' + label in [v for v in n.values() if isinstance(v, str)] and 'frame' in n:
            x, y, w, h = n['frame']; return x + w // 2, y + h // 2, h
    raise RuntimeError('no handle ' + label)

def start():
    phone('open', 'com.google.android.apps.maps'); time.sleep(1)
    phone('open', URL)
    s = until(r'Driving mode: \d+'); assert 'Destination, Rotterdam Centraal' in s, s
    until('"Add stops"'); return minutes(s)

def minutes(s):
    m = re.search(r'Driving mode: (?:(\d+) hours? ?)?(?:(\d+) minutes?)?', s)
    return int(m[1] or 0) * 60 + int(m[2] or 0)

def along(category, index, shot):
    phone('tap', '--text', 'Add stops'); until(f'text "{category}"')
    phone('tap', '--text', category); until('view "Add stop"'); time.sleep(1)
    phone('snapshot', '--screenshot', shot)   # names are only in the picture
    phone('tap', '--desc', 'Add stop', '--index', str(index))
    until(r'Driving mode: \d+'); time.sleep(1); return until(r'Driving mode: \d+')

def edit():
    phone('tap', '--desc', 'Overflow menu'); until('Edit stops')
    phone('tap', '--text', 'Edit stops'); return until('Total trip')

def order(s): return [x for x in re.findall(r'"Drag stop ([^"]+)"', s) if x != 'Choose destination']

def drag(src, dst):
    tree = json.loads(phone('snapshot', '--json'))
    x, y, h = handle(src, tree); _, y2, _ = handle(dst, tree)
    if arm == 'after': y2 += (h // 3) * (1 if y2 > y else -1)
    phone('swipe', str(x), str(y), str(x), str(y2), '--ms', '1200'); time.sleep(1.3)
    return until('Total trip')

def task1():
    """First gas station along the route rated 4.0 or more, and the added minutes."""
    a = start(); s = along('Gas stations', 2, f'{arm}-1-list.png')
    assert GAS in s, s
    return True, f'{a} to {minutes(s)} min'

def task2():
    """Gas station plus coffee near the start, in driving order."""
    start(); along('Gas stations', 2, f'{arm}-2-gas.png')
    s = along('Coffee shops', 0, f'{arm}-2-coffee.png'); a = minutes(s)
    s = edit(); coffee = order(s)[2]
    s = drag(coffee, GAS); got = order(s)
    phone('tap', '--text', 'Done'); time.sleep(1); s = until(r'Driving mode: \d+')
    phone('screenshot', f'{arm}-2-end.png')
    return got == ['Utrecht Centraal', coffee, GAS, 'Rotterdam Centraal'], f'{" > ".join(got)}, {a} to {minutes(s)} min'

def task3():
    """Named stop added by hand, destination kept."""
    start(); edit()
    phone('tap', '--text', 'Choose destination'); time.sleep(1)
    phone('type', 'Gouda Station'); phone('press', 'enter'); until('view "Add stop"'); time.sleep(1)
    phone('snapshot', '--screenshot', f'{arm}-3-list.png')
    phone('tap', '--desc', 'Add stop', '--index', '0'); s = until('Drag stop Station Gouda')
    name = order(s)[-1]; s = drag(name, 'Rotterdam Centraal'); got = order(s)
    phone('screenshot', f'{arm}-3-end.png')
    return got == ['Utrecht Centraal', name, 'Rotterdam Centraal'], ' > '.join(got)

for i, t in enumerate((task1, task2, task3), 1):
    if str(i) not in only: continue
    calls = 0; secs = 0.0
    try: ok, note = t()
    except Exception as e: ok, note = False, 'ERROR ' + str(e)[-600:]
    print(f'{arm} task{i} {"PASS" if ok else "FAIL"} {calls} commands {secs:.1f}s | {note}', flush=True)
