#!/usr/bin/env python3
"""make test: everything, on the real ROM.

 1. explore   the game's own physics, compiled natively, searches the world with
              controller input: can every gadget be reached, in order, and the escape be made?
 2. replay    that exact route, played on the ROM by controller; Wick must end
              every leg on the predicted pixel, and every streamed tile must match the map
 3. features  weapons, gadgets, saves, bosses, death, escape, ending
 4. speed     updates per second in every room and boss phase
"""
import glob, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); os.chdir(ROOT)
ROM = 'wickfall.sms'; EMU = 'tests/smstest/smstest'
os.makedirs('shots', exist_ok=True); os.makedirs('build/dumps', exist_ok=True)
subprocess.run(['make', '-s', '-C', 'tests/smstest'], check=True)
fails = []
def step(name, cmd, keep, env=None):
    p = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **(env or {})})
    print(f'--- {name}'); [print('   ' + l) for l in p.stdout.split('\n') if re.search(keep, l)]
    if p.returncode: fails.append(name); print(p.stderr[-400:])
    return p.stdout
subprocess.run(['sh', 'tests/hostbuild.sh'], check=True)
step('explore', ['build/host/explore'], r'.')
open('tests/replay.txt', 'w').write('symbols wickfall.noi\nrun 300\ntap 1\nrun 60\ntap 1\nwaituntil game_state == 1 300 w1\nreplay tests/route.txt\nexpectpace 0\n')
for f in glob.glob('build/dumps/*'): os.remove(f)
step('replay', [EMU, ROM, 'tests/replay.txt'], r'route to|FAIL|RESULT|fast', {'REPLAY_DUMPS': 'build/dumps'})
step('scrolling', [sys.executable, 'tools/check_scroll.py', 'wickfall.noi'] + sorted(glob.glob('build/dumps/*.bin')), r'.')
subprocess.run([sys.executable, 'tests/make_features.py'], check=True); subprocess.run([sys.executable, 'tests/make_speed.py'], check=True)
step('features', [EMU, ROM, 'tests/features.txt'], r'^== |FAIL|RESULT')
out = step('speed', [EMU, ROM, 'tests/speed.txt'], r'FAIL')
rates = list(zip(re.findall(r'RATE (.*)', out), map(int, re.findall(r'upd_ct = (\d+)', out))))
print(f'   {len(rates)} samples, {sum(r >= 58 for _, r in rates)} at full speed; slowest: ' + ', '.join(f'{n} {r}/60' for n, r in sorted(rates, key=lambda t: t[1])[:4]))
if min(r for _, r in rates) < 30: fails.append('speed')
print('\nALL TESTS PASSED' if not fails else f'\nFAILED: {fails}'); sys.exit(bool(fails))
