"""ch01 習題 2：同一棵樹的美式賣權。簡報答案：A=5.0894, B=1.4147, C=12.0。"""
import sympy as sp

r, K, S0, u, d = sp.Rational(5, 100), 52, 50, sp.Rational(6, 5), sp.Rational(4, 5)
q = (sp.exp(r) - d) / (u - d)
disc = sp.exp(-r)


def node(S, fu, fd):
    hold = disc * (q * fu + (1 - q) * fd)
    ex = max(K - S, 0)
    return max(hold, ex), hold, ex


PT = {"D": 0, "E": 4, "F": 20}
B, Bh, Be = node(S0 * u, PT["D"], PT["E"])
C, Ch, Ce = node(S0 * d, PT["E"], PT["F"])
A, Ah, Ae = node(S0, B, C)
print(f"B 繼續持有 {float(Bh):.4f} vs 立刻履約 {Be} -> {float(B):.4f}")
print(f"C 繼續持有 {float(Ch):.4f} vs 立刻履約 {Ce} -> {float(C):.4f}")
print(f"A 繼續持有 {float(Ah):.4f} vs 立刻履約 {Ae} -> {float(A):.4f}")
# 精確 A=5.0896；簡報 5.0894 同樣是用 q=0.6282 算的
assert abs(float(B) - 1.4148) < 5e-5 and C == 12 and abs(float(A) - 5.0896) < 5e-5
qr = sp.Rational(6282, 10000)
Br = disc * (1 - qr) * 4; Ar = disc * (qr * Br + (1 - qr) * 12)
assert round(float(Br), 4) == 1.4147 and round(float(Ar), 4) == 5.0894
print("q 四捨五入成 0.6282 時：B=1.4147，A=5.0894，和簡報相同")
assert Be == 0 and Ae == 2 and Ch < Ce and Ah > Ae

# 歐式 4.1923，美式多出的提前履約價值
Eur = disc * (q * disc * (q * 0 + (1 - q) * 4) + (1 - q) * disc * (q * 4 + (1 - q) * 20))
print(f"歐式 {float(Eur):.4f}，美式 {float(A):.4f}，提前履約權利值 {float(A - Eur):.4f}")
assert abs(float(A - Eur) - 0.8970) < 1e-3

# 獨立檢查：枚舉所有「停止策略」，在風險中立測度下取最大期望折現報酬
# 策略：在 t=1 的每個節點各自選 履約/繼續；t=0 選 履約/繼續
import itertools
best = 0
nodes = {"B": (S0 * u, PT["D"], PT["E"]), "C": (S0 * d, PT["E"], PT["F"])}
for ex_B, ex_C, ex_A in itertools.product([0, 1], repeat=3):
    val = {}
    for name, ex in (("B", ex_B), ("C", ex_C)):
        S, fu, fd = nodes[name]
        val[name] = max(K - S, 0) if ex else disc * (q * fu + (1 - q) * fd)
    v0 = max(K - S0, 0) if ex_A else disc * (q * val["B"] + (1 - q) * val["C"])
    best = max(best, v0)
assert abs(float(best - A)) < 1e-12
print("枚舉所有履約策略取最大：與倒推相同，通過")
print("ch01 習題 2 驗算：通過")
