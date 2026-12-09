n = int(input())
k = 1  # ここまでの最大値の位置
for i in range(2, n + 1):
    print('?', k, i, flush=True)
    if input() == '<':
        k = i
print('!', k, flush=True)
