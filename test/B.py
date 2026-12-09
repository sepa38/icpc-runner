n = int(input())
lo, hi = 1, n
while lo < hi:
    m = (lo + hi) // 2
    print('?', m, flush=True)
    if input() == 'Yes':
        hi = m
    else:
        lo = m + 1
print('!', lo, flush=True)
