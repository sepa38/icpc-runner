# C.py から flush を外し、読み込みを sys.stdin.readline にしたもの → TLE (-t 2 を付けると早く終わる)
# input() は読む前に stdout を flush するので、flush を外しただけでは止まらない。
# readline は flush しないので、クエリが提出のバッファに残ったまま、提出とジャッジが互いの入力を待って止まる
import sys
input = sys.stdin.readline
n = int(input())
k = 1
for i in range(2, n + 1):
    print('?', k, i)
    if input().strip() == '<':
        k = i
print('!', k)
