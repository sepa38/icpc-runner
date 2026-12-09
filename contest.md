# 本番用メモ (リハーサルと本番当日)

紙で持っていくメモ。リハーサル (本番前日) では「リハーサルでやること」を上から順に進める。本番中は、必要になった節だけを読む。

## まず覚えること

1. ランナーは P1 から順に打つ。P2 まで打てば、サンプル照合ができる。
2. サンプルを照合する前に、`unzip -l samples-A.zip` で zip の中身を見る。
3. インタラクティブ問題は、`/opt/problems/<問題>/run-tool` で試す。提出は出力のたびに flush する。

## リハーサルでやること

リハーサルでは任意のファイルを印刷できる。本番 PC で試して分かったことを、紙にして持ち帰る。

1. 作業用のディレクトリを作り、ランナーを紙から打つ。`./run.py` で実行できるように `chmod +x run.py` する。
2. 練習問題のサンプルをダウンロードする。保存された場所とファイル名を確かめ、作業用のディレクトリに `samples-A.zip` (問題 A の場合) の名前で置く。zip で配られないときは、どう配られたかを書き留める。
3. `unzip -l samples-A.zip` で中身を見る。`1.in` / `1.ans` の形でなければ、「zip の中身が違うとき」に沿ってランナーを直す。
4. 解を Python と C++ の両方で書き、ランナーで照合する。本番 PC で PyPy と `g++ -static` が動くかを、ここで確かめておく。
5. リハーサルにはインタラクティブ問題が出る ([Information from the Judges](https://icpc.jp/2026/regional/information-from-the-judges/))。zip は無く、`/opt/problems/Q/` にテストツール `run-tool` とサンプル入力があった (「スペシャルジャッジとインタラクティブ」)。
6. 次の「環境を調べるコマンド」を打ち、`env.txt` を作る。
7. ランナーがうまく動かなかったら、`./run.py a.py 2>&1 | tee -a log.txt` のように実行し直す。画面に出た内容が `log.txt` にも残る。
8. `env.txt` と `log.txt`、打ったランナーのソースを印刷して持ち帰る。

## 環境を調べるコマンド

作業用のディレクトリで打つ。どちらも改行せずに 1 行で打つ。

```sh
for c in runpython3 runcpp compilepython3 compilecpp; do echo "== $c"; type $c; f=$(which $c) && file $f && grep -I '' $f; done > env.txt 2>&1
{ type pypy3 python3 g++ unzip timeout diff; pypy3 --version; python3 --version; g++ --version | head -1; ulimit -s; ulimit -Hs; echo $PATH; ls ~; } >> env.txt 2>&1
```

1 行目は、本番 PC の `runpython3` などの場所と中身を書き出す。中身がシェルスクリプトなら全文が出る。バイナリなら `grep -I` は何も出さず、`file` の行で種類だけが分かる。

2 行目は、ランナーが使うコマンドの場所とバージョン、スタックの上限、`PATH`、ホームのフォルダ一覧を書き出す。スタックは `ulimit -s` が今の値で、`ulimit -Hs` が上げられる上限。フォルダ一覧は、ダウンロードの保存先を探すのに使う。

## 持ち帰ってから

印刷した紙を写真に撮って LLM に見せ、本番の前に直すところが無いかを相談する。たとえば次のように聞く。

> 添付は、ICPC 本番 PC の環境情報 (env.txt)、手打ちしたサンプル照合ランナー、その実行ログです。本番 PC でランナーが正しく動くように直すべき箇所と、その理由を教えてください。

ランナーを直したら、README の「印刷用 PDF」の手順で PDF を作り直し、印刷して本番に持っていく。

## うまく動かないとき

| 症状 | 直し方 |
|---|---|
| `./run.py: Permission denied` | `chmod +x run.py` するか、`python3 run.py a.py` で実行する |
| 何も表示されず、入力待ちで止まる | zip が見つからず、手入力実行になっている。`ls` で、zip が作業用のディレクトリにあるか、名前がソースと合っているか (`a.py` なら `samples-A.zip`、`run.sh` では `a2.py` → `samples-A2.zip`) を確かめる |
| `ValueError: not allowed to raise maximum limit` | スタックの上限を外せない環境。`setrlimit` の行を消す。手元のスタックは既定の大きさのままになる |
| `ulimit: stack size: cannot modify limit` (`run.sh`) | 上と同じ原因。`run.sh` は止まらずに続くので、放っておいてよい |
| `FileNotFoundError: ... 'A/1.ans'` | 正解の拡張子が `.ans` でない。「zip の中身が違うとき」 |
| `run.py` が何も表示せずに終わる | `A/*.in` に入力が無い。zip の中にフォルダが 1 段あるか、入力の拡張子が違う。「zip の中身が違うとき」 |
| `run.sh` が `== *.in ==` のあと `RE 1` | 上と同じ |
| `unzip: command not found` (`run.sh`) | `unzip -oq $z -d $p` を `python3 -m zipfile -e $z $p` に書き換える |
| インタラクティブで止まる | flush 忘れ。提出で、出力のたびに flush する (`judge.md` の「flush」)。テストツールは制限時間を掛けないので、Ctrl-C で止める |
| 小数を出力する問題で WA、差は誤差だけ | ランナーは文字列として比べるので、誤差の許容を見ない。diff を目で見て判断する |

## zip の中身が違うとき

最初に `unzip -l samples-A.zip` で中身を確かめる。直すのは、各ランナーで入力ファイルを探す `*.in` の部分と、正解ファイル名 `a` を作る行だけ。

ランナーは、リハーサルで見た `1.in` / `1.ans` の形に合わせてある。正解の拡張子が `.ans` でない (`.out` など) なら、`a` を作る行の `ans` を書き換える。

| ファイル | 元の行 | `.out` のとき |
|---|---|---|
| `run.sh` | `a=${i%in}ans` | `a=${i%in}out` |
| `run.py`、`run_p2.py` | `a = f[:-2] + 'ans'` | `a = f[:-2] + 'out'` |

`${i%in}` と `f[:-2]` は、入力ファイル名の末尾の `in` を取り除く (`A/1.in` → `A/1.`)。`-j` / `-i` は正解ファイルを読まないので、直さなくてよい。

ほかの形式では次のように直す。

| zip の中身 | `run.py` | `run.sh` |
|---|---|---|
| 入力の拡張子も違う (`1.txt` / `1.ans`) | `glob(p + '/*.txt')` と `a = f[:-3] + 'ans'` | `$p/*.txt` と `a=${i%txt}ans` |
| 入力と正解が別フォルダ (`in/1.txt` / `out/1.txt`) | `glob(p + '/in/*')` と `a = f.replace('/in/', '/out/')` | `$p/in/*` と `a=$p/out/${i##*/}` |
| zip の中にフォルダが 1 段ある (`samples/1.in`) | `glob(p + '/*/*.in')` | `$p/*/*.in` |

## 判定の見方

| 表示 | 意味 |
|---|---|
| `AC` | 正解 |
| `WA` + diff | 不正解。diff の `<` の行が正解、`>` の行が自分の出力 |
| `RE <code>` | 実行時エラー。終了コードと stderr を表示する |
| `TLE` | 制限時間 (既定 10 秒、`-t` で変える) を超えた |
| `NO-OUTPUT` | 正常終了したが、標準出力が空 |

本番と同じく、終了コードを出力の照合より先に見る。出力が正しくても、終了コードが 0 以外なら RE になる。

シグナルで終わると、`run.py` は負の数を、`run.sh` は 128 + シグナル番号を出す。よく見るのは次のもの。

| `run.py` | `run.sh` | 原因 |
|---|---|---|
| `RE 1` | `RE 1` | Python の例外。stderr にトレースバックが出る |
| `RE -11` | `RE 139` | セグメンテーション違反。配列の範囲外や、深すぎる再帰 |
| `RE -6` | `RE 134` | abort。C++ の `assert` の失敗や、捕まえていない例外 |

## スペシャルジャッジとインタラクティブ

スペシャルジャッジは `-j judge.py` で渡す。ジャッジの終了コードが 0 なら AC、0 以外なら WA。ジャッジの書き方と、ジャッジが満たす要件は `judge.md` にまとめた。

インタラクティブ問題は、配られたテストツールで試す。`run.py` には `-i` が無い (`run.sh` にはある)。リハーサルでは、問題 Q のツールとサンプル入力が `/opt/problems/Q/` にあった。本番では Q を問題の記号に読み替える。ツールを引数なしで実行すると、使い方の説明が出る。

```sh
/opt/problems/Q/run-tool /opt/problems/Q/1.in runpython3 q.py
compilecpp q.cpp && /opt/problems/Q/run-tool /opt/problems/Q/1.in runcpp
```

- 本物のジャッジと同じコードで判定する。ただし、制限時間もメモリ制限も掛からない。flush を忘れると止まったままになるので、Ctrl-C で止める。
- ジャッジと提出の出力が stderr に出る。入力ファイルの前に `--silent` を付けると出なくなる。
- C++ は、`compilecpp` で `a.out` を作ってから `runcpp` を渡す。`runcpp` の中身は `./a.out "$@"` なので、ツールの説明の例にある `runcpp main.out` も、`main.out` ではなく `./a.out` を実行する。
- 入力ファイルの形式は問題ごとに違い、ツールの説明に書いてある。サンプル入力は `ls /opt/problems/Q/` で見る。自分で書いた入力ファイルも渡せる。

## 本番で再現しない制限

サンプルが通っても、本番では次の制限で通らないことがある。

- メモリ 2 GB (超過は RUN-ERROR) と出力 8 MB (超過は OUTPUT-LIMIT)。
- ファイルの open / 作成 / 書き込みは RUN-ERROR。デバッグ用の `freopen` や `open()` は提出前に必ず消す。外部コマンドの実行 (`system()` など) も不可。
- Python は構文エラーだけが COMPILER-ERROR (ペナルティなし)。`NameError` などは RUN-ERROR で 20 分のペナルティが付く。サンプルで通らない分岐の打ち間違いは、ランナーでは見つからない。
- 制限時間は問題ごとに違う。ランナーの既定 10 秒は無限ループ検出用なので、必要なら `-t` で合わせる。本番のジャッジマシンは GCE の `c4-highcpu-2` で、手元の PC とは速度が違う。

## 打つ順番 (P1〜P5)

ランナーのソースは `# ---- P<n>: ...` のマーカーで区切ってある。P1 から順に打てば、どの P まで打った時点でも一応動く。P の番号とファイル内の位置は、必ずしも一致しない。

| 優先 | セクション | 打ち終えた時点でできること |
|---|---|---|
| P1 | コンパイル + 手入力実行 | ソースをコンパイルして手入力で動作確認 |
| P2 | サンプル自動照合 | zip があれば全ケース AC/WA (無ければ手入力) |
| P3 | RE / TLE / NO-OUTPUT の区別 | クラッシュや無限ループ、出力なしを WA と区別して表示 |
| P4 | 空白ゆるめ比較 | 行末空白や空行の差による偽 WA を解消 |
| P5 | オプション (`-j` / `-t`) | スペシャルジャッジ、制限時間の変更 (`run.sh` は `-i` も) |

- P5 は、その場でスペシャルジャッジを書かないなら打たなくてよい。答えが複数ある問題は、diff を目で見て判断する。
- P3 の `setrlimit` の 2 行は、ターミナルで `ulimit -s unlimited` を 1 回打つのと同じ (本番 PC はスタックの上限が unlimited)。ただし、新しく開いたターミナルでは打ち直す。

## 本番 PC について

[公式の環境のページ](https://icpc.jp/2026/regional/environment/)と [Compiler Options](https://icpc.jp/2026/regional/environment/compiler-options/) による。コマンドの中身とバージョンは、リハーサル (2026-12-05) の `env.txt` で確かめた。

- OS は Ubuntu 24.04。キーボードは US 配列で、日本語配列のキーボードは用意されない。
- Python は PyPy 7.3.15 (Python 3.9.18 相当)。`runpython3` は `exec /usr/local/bin/pypy3 "$@"` だけのスクリプト。`pypy3` は PATH にあるので、ランナーも同じ PyPy で実行する。
- C++ は `compilecpp` が `g++ -x c++ -g -O2 -std=gnu++20 -static ${DEST:+"-o${DEST}"}` でコンパイルし、`runcpp` が `./a.out` を実行する。g++ は 13.3.0。ランナーは `-x c++` を付けないが、拡張子が `.cpp` なら同じ。
- シェルで打つ `python3` は、`runpython3` を使うよう促す警告を stderr に 1 行出してから `/usr/bin/python3` (3.12.3) を呼ぶ関数。`./run.py` はシバンから `/usr/bin/python3` を直接呼ぶので、警告は出ない。`python3 run.py` で起動すると警告が出るが、動作は変わらない。
- スタックは今の値が 8192 KB、上限が unlimited。ランナーの `setrlimit` はエラーにならない。
- `unzip`、`timeout`、`diff` は `/usr/bin` にある。
- サンプル zip の中身は `1.in` / `1.ans` の形。インタラクティブ問題には zip が無く、`/opt/problems/<問題>/` にテストツール `run-tool` とサンプル入力が置かれる。

最終更新: 2026-12-09
