#!/usr/bin/env python3
# run.py の P1 と P2 だけを打った版。照合は完全一致で、RE / TLE は区別しない (stderr も出ない)。
import sys, shutil
from os import path
from subprocess import call, run

def make(s):
    if s.endswith('.py'):
        return ['pypy3', s]
    exe = path.abspath(s + '.out')
    if call('g++ -g -O2 -std=gnu++20 -static -o'.split() + [exe, s]):
        sys.exit(1)
    return [exe]


s = sys.argv[-1]
cmd = make(s)

p = path.basename(s)[0].upper()
z = 'samples-' + p + '.zip'
t = ['timeout', '10']

if not path.isfile(z):
    sys.exit(call(cmd))

from glob import glob
shutil.unpack_archive(z, p)
for f in sorted(glob(p + '/*.in')):
    print('==', f, '==')
    a = f[:-2] + 'ans'

    r = run(t + cmd, stdin = open(f), capture_output = 1, text = 1)
    out = r.stdout

    if out == open(a).read():
        print('AC')
    else:
        print('WA', flush = 1)
        run(['diff', a, '-'], input = out, text = 1)
