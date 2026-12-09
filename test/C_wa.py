# C.py の比較の向きを逆にしたもの → WA
# 最小値の位置を答えるので、ジャッジの assert が失敗する。提出は正常終了するので WA だけが出る
n = int(input())
k = 1
for i in range(2, n + 1):
    print('?', k, i, flush=True)
    if input() == '>':
        k = i
print('!', k, flush=True)
