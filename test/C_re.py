# C.py と同じく正しく答えたあと、来ない返事を読もうとするもの → RE 1
# ジャッジは答えを受け取って正常終了するので、input() が EOFError で落ちる。
# ジャッジが認めても、本番は提出の終了コードを先に見るので RUN-ERROR になる
n = int(input())
k = 1
for i in range(2, n + 1):
    print('?', k, i, flush=True)
    if input() == '<':
        k = i
print('!', k, flush=True)
input()
