# 入力ファイルを使わない対話ジャッジ。zip を置かずに -i judge-C.py で使い、秘密の並び p を直書きする
# 提出に n を送る。提出は "? i j" を n-1 回まで聞き (p_i < p_j なら "<"、でなければ ">")、"! k" で最大値の位置 k を答える
p = [0, 3, 1, 4, 8, 5, 2, 7, 6]  # p[1..n] が秘密。最大値 8 は 4 番目
n = len(p) - 1
print(n, flush=True)
for q in range(n):
    t, *k = input().split()
    k = [int(x) for x in k]
    assert all(1 <= x <= n for x in k)  # 範囲外の位置 → WA (Python の負の添字はエラーにならない)
    if t == '!':
        assert p[k[0]] == n             # 最大値の位置なら正常終了 → AC
        exit()
    assert q < n - 1                    # n 回目のクエリ → WA
    i, j = k
    print('<' if p[i] < p[j] else '>', flush=True)
