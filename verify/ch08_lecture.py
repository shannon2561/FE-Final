"""ch08 課程講解的驗算。
1. 減縮部份權利金買權：價值 = alpha * BS，delta、Gamma、vega（有限差分）
2. 上限型買權：E1、E2 分解（蒙地卡羅）、R 測度機率 N(d1) 區間、delta、Gamma、vega（簡報 p.20）
3. 局部支付型：E1、E2 分解與價值（蒙地卡羅）
4. 抵付型：價值、delta（簡報 p.42）
5. 變化類型之一：價值
6. 變化類型之二：價值、delta（簡報 p.57）
"""
import math

import numpy as np
from ch08_lib import N, call, d1, d2, deductible, digital, mc_price, n

S0, K1, K2, H, r0, s0, tau0 = 100.0, 95.0, 110.0, 110.0, 0.04, 0.25, 0.75
al, y = 0.6, 8.0
e = math.exp(-r0 * tau0)
rt = math.sqrt(tau0)


def fd(f, x, h):
    return (f(x + h) - f(x - h)) / (2 * h)


def fd2(f, x, h):
    return (f(x + h) - 2 * f(x) + f(x - h)) / h**2


# ---- 1. alpha * call ----
f1 = lambda S=S0, s=s0: al * call(S, K1, r0, s, tau0)
dl = al * N(d1(S0, K1, r0, s0, tau0))
gm = al * n(d1(S0, K1, r0, s0, tau0)) / (s0 * S0 * rt)
vg = al * S0 * rt * n(d1(S0, K1, r0, s0, tau0))
assert abs(fd(lambda S: f1(S=S), S0, 1e-3) - dl) < 1e-6
assert abs(fd2(lambda S: f1(S=S), S0, 0.05) - gm) < 1e-5
assert abs(fd(lambda s: f1(s=s), s0, 1e-5) - vg) < 1e-5
mc, se = mc_price(lambda x: al * np.maximum(x - K1, 0), S0, r0, s0, tau0)
assert abs(mc - f1()) < 4 * se
print("1. 減縮部份權利金買權：價值、delta、Gamma、vega 通過")

# ---- 2. 上限型買權 ----
c2 = lambda S=S0, s=s0: call(S, K1, r0, s, tau0) - call(S, K2, r0, s, tau0)
D1 = [d1(S0, K, r0, s0, tau0) for K in (K1, K2)]
D2 = [d2(S0, K, r0, s0, tau0) for K in (K1, K2)]
rng = np.random.default_rng(5)
Z = rng.standard_normal(4_000_000)
Z = np.concatenate([Z, -Z])
ST = S0 * np.exp((r0 - 0.5 * s0**2) * tau0 + s0 * rt * Z)
w = (ST > K1) & (ST < K2)
E1 = e * ((ST - K1) * w).mean()
E2 = e * ((K2 - K1) * (ST > K2)).mean()
# R 測度下的機率 = E^Q[e^{-r tau} S_T/S_0 * 1]
pR = (np.exp(-r0 * tau0) * ST / S0 * w).mean()
print(f"2. R 測度機率：MC {pR:.5f}，N(d11)-N(d12) = {N(D1[0]) - N(D1[1]):.5f}")
assert abs(pR - (N(D1[0]) - N(D1[1]))) < 1e-3
assert abs(e * w.mean() - e * (N(D2[0]) - N(D2[1]))) < 1e-3
E1f = S0 * (N(D1[0]) - N(D1[1])) - K1 * e * (N(D2[0]) - N(D2[1]))
E2f = (K2 - K1) * e * N(D2[1])
print(f"   E1：MC {E1:.4f}，公式 {E1f:.4f}；E2：MC {E2:.4f}，公式 {E2f:.4f}")
assert abs(E1 - E1f) < 0.02 and abs(E2 - E2f) < 0.02
assert abs(E1f + E2f - c2()) < 1e-10
dl = N(D1[0]) - N(D1[1])
gm = (n(D1[0]) - n(D1[1])) / (s0 * S0 * rt)
vg = S0 * rt * (n(D1[0]) - n(D1[1]))
assert abs(fd(lambda S: c2(S=S), S0, 1e-3) - dl) < 1e-6
assert abs(fd2(lambda S: c2(S=S), S0, 0.05) - gm) < 1e-5
assert abs(fd(lambda s: c2(s=s), s0, 1e-5) - vg) < 1e-5
print("   上限型買權：E1+E2 = 兩買權相減；delta、Gamma、vega（簡報 p.20）通過")

# ---- 3. 局部支付型 ----
beta = y - al * K1
E1p = al * e * (ST * w).mean()
E2p = e * beta * w.mean()
E1f = al * S0 * (N(D1[0]) - N(D1[1]))
E2f = beta * e * (N(D2[0]) - N(D2[1]))
print(f"3. E1：MC {E1p:.4f}，公式 {E1f:.4f}；E2：MC {E2p:.4f}，公式 {E2f:.4f}")
assert abs(E1p - E1f) < 0.02 and abs(E2p - E2f) < 0.02
print("   局部支付型 價值分解通過（delta 在 ch08_ex03.py 與簡報核對）")

# ---- 4. 抵付型 ----
K, HH = 95.0, 110.0
mc, se = mc_price(lambda x: np.where(x > HH, x - K, 0.0), S0, r0, s0, tau0)
assert abs(mc - deductible(S0, K, HH, r0, s0, tau0)) < 4 * se
print("4. 抵付型：價值通過（delta 在 ch08_ex05.py 與簡報核對）")

# ---- 5. 變化類型之一 ----
a5 = 0.4
mc, se = mc_price(lambda x: np.where(x <= K, 0.0, np.where(x <= HH, x - K, a5 * (x - K))), S0, r0, s0, tau0)
assert abs(mc - (call(S0, K, r0, s0, tau0) - (1 - a5) * deductible(S0, K, HH, r0, s0, tau0))) < 4 * se
print("5. 變化類型之一：價值通過")

# ---- 6. 變化類型之二 ----
a6, y6 = 0.5, 6.0
pr = lambda S=S0: y6 * e * (N(d2(S, K1, r0, s0, tau0)) - N(d2(S, K2, r0, s0, tau0))) + a6 * call(S, K2, r0, s0, tau0)
mc, se = mc_price(lambda x: np.where(x <= K1, 0.0, np.where(x <= K2, y6, a6 * (x - K2))), S0, r0, s0, tau0)
assert abs(mc - pr()) < 4 * se
dl = y6 * e * (n(D2[0]) - n(D2[1])) / (S0 * s0 * rt) + a6 * N(D1[1])
assert abs(fd(lambda S: pr(S=S), S0, 1e-3) - dl) < 1e-6
print("6. 變化類型之二：價值、delta 通過")
print("全部通過")
