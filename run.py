#!/usr/bin/env python3
# コメントは手打ち不要。P1 → P5 の順。例: ./run.py -j judge.py b.py
# US 配列では ' に Shift は不要。s はソース、f は入力ファイル、d はその内容、j はジャッジ。

# ---- P1: コンパイルと手入力実行 ----
import sys, shutil
from os import path
from subprocess import call, run  # P1 は call だけ。P2 で run を足す

def make(s):
    if s.endswith('.py'):
        return ['pypy3', s]
    exe = path.abspath(s + '.out')  # A.cpp の実行ファイルとサンプル展開先 A/ を別名にする
    if call('g++ -g -O2 -std=gnu++20 -static -o'.split() + [exe, s]):
        sys.exit(1)
    return [exe]


s = sys.argv[-1]
cmd = make(s)

# ---- P2: 問題名とサンプル zip ----
p = path.basename(s)[0].upper()
z = 'samples-' + p + '.zip'

t = ['timeout', '10']

# ---- P5: -j はスペシャルジャッジ、-t は秒数 ----
from getopt import getopt
j = 0
for k, v in getopt(sys.argv[1:], 'j:t:')[0]:
    if k == '-t':
        t[1] = v
    else:
        j = make(v)

# ---- P3: 深い再帰用にスタック制限を外す (手入力にも効くよう、zip の確認より前) ----
import resource as rs
rs.setrlimit(rs.RLIMIT_STACK, (-1, -1))

# ---- P2: zip が無い場合だけ手入力 ----
if not path.isfile(z):
    # ---- P1: P1 だけなら次の行を左端から打つ ----
    sys.exit(call(cmd))

# ---- P2: 入力ファイルを順に実行 ----
from glob import glob
shutil.unpack_archive(z, p)
for f in sorted(glob(p + '/*.in')):
    print('==', f, '==', flush = 1)
    a = f[:-2] + 'ans'

    # ---- P2: 通常実行 ----
    r = run(t + cmd, stdin = open(f), capture_output = 1, text = 1)
    out = r.stdout

    # ---- P3: 終了コードを出力より先に見る ----
    c = r.returncode
    if c == 124:
        print('TLE')
    elif c:
        print('RE', c)
        print(r.stderr, end = '')
    elif not out:
        print('NO-OUTPUT')

    # ---- P5: スペシャルジャッジに入力と出力を続けて渡す。.ans は使わない ----
    elif j:
        d = open(f).read().rstrip() + '\n'
        q = run(j, input = d + out, text = 1).returncode
        print('WA' if q else 'AC')

    # ---- P2: 最初は if out == open(a).read(): と打つ ----
    # P3 を足すとき if を elif に、P4 で左右に .split() を足す。
    elif out.split() == open(a).read().split():
        print('AC')
    else:
        print('WA', flush = 1)
        run(['diff', a, '-'], input = out, text = 1)
