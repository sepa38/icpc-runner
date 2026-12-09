# 入力 "n x" を読み、n を提出に送る。提出は "? m" (x <= m か) を 7 回まで聞き "! x" で答える
n, x = map(int, input().split())
print(n, flush=True)
for _ in range(8):
    t, m = input().split()
    if t == '!':
        assert int(m) == x
        exit()
    print('Yes' if x <= int(m) else 'No', flush=True)
exit(1)
