// C.py の C++ 版。endl で改行と flush をする
// 高速入出力の cin.tie(nullptr) を足して endl を "\n" にすると、cin で読む前に cout が
// flush されなくなり、C_noflush.py と同じく TLE になる
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    int k = 1;  // ここまでの最大値の位置
    for (int i = 2; i <= n; i++) {
        cout << "? " << k << " " << i << endl;
        string r;
        cin >> r;
        if (r == "<") k = i;
    }
    cout << "! " << k << endl;
}
