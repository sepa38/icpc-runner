#!/bin/bash
# ICPC 用ランナー。セクション先頭の P1→P5 の優先順に打ち込む。
# どの P まで打った時点でも一応動く（P の番号とファイル内の位置は一致しない）。
#   P1: コンパイル+手入力実行   P2: サンプル自動照合(zip)   P3: RE/TLE/NO-OUTPUT 表示
#   P4: 空白・空行ゆるめ比較    P5: スペシャルジャッジ(-j)・インタラクティブ(-i)・制限秒(-t)
# 使い方: ./run.sh a.cpp   /   ./run.sh -j judge.py -t 2 a.cpp   /   ./run.sh -i judge.py a.cpp
# 変数: s=ソース n=名前 cmd=実行 p=問題 z=zip i=入力 a=正解
#       tl=制限秒 j=ジャッジ jc=ジャッジ実行 rc=終了コード
#       it=インタラクティブ r=パイプ各段の終了コード
# 一時ファイル: .o=出力 .e=stderr .w=作業用 .f=FIFO (ドット始まりなので a.cpp → ./a などの実行ファイルとぶつからない)
# ※ コメント行は本番では打たない。ファイル名に空白が無い前提で引用符は最小限。

# ---- P2: 制限秒。1ケースがここで打ち切られる (-t で上書き) ----
tl=10

# ---- P5a: オプション解析。-j ジャッジ  -i インタラクティブ用ジャッジ  -t 制限秒 ----
while getopts i:j:t: x; do
    case $x in j) j=$OPTARG;; i) j=$OPTARG; it=1;; t) tl=$OPTARG;; esac
done
shift $((OPTIND-1))

# ---- P1: コンパイル。py は PyPy3 優先、他は本番と同じオプションの g++ ----
s=$1
n=${s%.*}
if [ "${s##*.}" = py ]; then
    cmd="$(which pypy3 || echo python3) $s"
else
    g++ -g -O2 -std=gnu++20 -static $s -o $n || exit
    cmd=./$n
fi

# ---- P5b: ジャッジの実行コマンド jc を組む (py / cpp / 実行ファイル) ----
jc=$j
[ "${j##*.}" = py ] && jc="python3 $j"
[ "${j##*.}" = cpp ] && { g++ -g -O2 -std=gnu++20 -static $j -o ${j%.*} || exit; jc=./${j%.*}; }

# ---- P5d: -i のときの対話。引数 $1 は入力ファイル。提出とジャッジを FIFO で双方向につなぐ ----
#        ジャッジの stdin には入力→(逐次)提出の出力、ジャッジの stdout は提出の stdin へ。
#        判定はジャッジの終了コード。ただし本番は提出の終了コードを先に見るので、
#        提出が落ちていれば AC にはせず RE (ジャッジも拒否なら WA と併記。どちらが先かは不明)
#        r[0]=提出 r[2]=ジャッジ  124=timeout 141=SIGPIPE(相手が先に終了)
#        待ち合い (flush 忘れ) ではどちらの timeout が先に切れるか決まらないので、どれかが 124 なら TLE
talk() {
    [ -p .f ] || mkfifo .f
    timeout $tl $cmd <.f 2>.e | { awk 1 $1; cat; } | timeout $tl $jc >.f
    r=(${PIPESTATUS[@]})
    [[ ${r[*]} =~ 124 ]] && { echo TLE; return; }
    [ ${r[2]} = 0 ] || echo WA
    [ $r = 0 ] || [ $r = 141 ] || { echo RE $r; cat .e; return; }
    [ ${r[2]} = 0 ] && echo AC
}

# ---- P2a: 問題名 p とサンプル zip 名 z (a.cpp → samples-A.zip) ----
p=${n^}
z=samples-$p.zip

# ---- P3: スタック無制限。本番の C/C++ はメモリ 2GB の枠内でスタック無制限なので、
#        手元の既定 8MB のままだと深い再帰が手元だけ RE になる。
#        手入力実行や zip なしの対話にも効くよう、zip の確認より前に置く ----
ulimit -s unlimited

# ---- P5e: -i で zip が無ければ、手入力にせず空の入力 (/dev/null) でジャッジと 1 回だけ対話する ----
[ -f "$z" ] || [ -z "$it" ] || { talk /dev/null; rm -f .e .f; exit; }

# ---- P1: 手入力実行。P2a を打つと「zip が無い時だけ」に変わる ----
[ -f "$z" ] || { $cmd; exit; }

# ---- P2b: 展開して全ケース照合 ----
unzip -oq $z -d $p
for i in $p/*.in; do
    echo "== ${i##*/} =="
    a=${i%in}ans
    # ---- P5d: -i なら対話 (talk) して次のケースへ ----
    [ -n "$it" ] && { talk $i; continue; }

    # ---- P2b: 実行 ----
    timeout $tl $cmd <$i >.o 2>.e

    # ---- P3: 終了コードで RE / TLE を区別 (124 = timeout)。出力が空なら NO-OUTPUT ----
    #        本番も出力の照合より先に終了コードを見る (非 0 終了は出力が正しくても RE)
    rc=$?
    [ $rc = 124 ] && { echo TLE; continue; }
    [ $rc = 0 ] || { echo RE $rc; cat .e; continue; }
    [ -s .o ] || { echo NO-OUTPUT; continue; }

    # ---- P5c: -j があればジャッジに委譲。入力→出力を連結して stdin に渡す ----
    #        ジャッジは入力を普通に読み、残り(= 提出の出力)を読む。
    [ -n "$j" ] && { { cat $i; echo; cat .o; } | $jc && echo AC || echo WA; continue; }

    # ---- P4: 空白のぶれと空行を消してから比較 (偽 WA 防止) ----
    for f in $a .o; do awk 'NF{$1=$1;print}' $f >.w && mv .w $f; done

    # ---- P2b: 照合 ----
    diff -q $a .o >/dev/null && echo AC || { echo WA; diff $a .o; }
done

rm -f .o .e .f
