"""ch01 習題 4：N→∞（Δt→0）時二項樹買權趨近 Black-Scholes（Cox-Ross-Rubinstein）。
u = e^{σ√dt}, d = 1/u。
sympy：2q-1 的展開、對數報酬的平均與變異數的極限；
數值：N 增加時誤差縮小，並檢查收斂速度約 1/N。
"""
import math

import sympy as sp

h, r, sig, T, N = sp.symbols("h r sigma T N", positive=True)   # h = sqrt(dt)
u = sp.exp(sig * h)
d = 1 / u
q = (sp.exp(r * h**2) - d) / (u - d)

# 2q-1 ~ (r - sigma^2/2) h / sigma
ser = sp.series(2 * q - 1, h, 0, 2).removeO()
print("2q-1 ≈", sp.simplify(ser))
assert sp.simplify(ser - (r - sig**2 / 2) * h / sig) == 0

# 對數報酬 X = sigma*h*(2J-N)：E[X]=N*sigma*h*(2q-1)，Var[X]=4*N*sigma^2*h^2*q(1-q)，Nh^2=T
mean_per = sig * h * (2 * q - 1)
var_per = 4 * sig**2 * h**2 * q * (1 - q)
mean_total = sp.limit((mean_per / h**2).subs(h, sp.Symbol("e", positive=True)) , sp.Symbol("e", positive=True), 0) * T
var_total = sp.limit((var_per / h**2), h, 0) * T
print("平均 →", sp.simplify(mean_total), "；變異數 →", sp.simplify(var_total))
assert sp.simplify(mean_total - (r - sig**2 / 2) * T) == 0
assert sp.simplify(var_total - sig**2 * T) == 0

# q' = q u e^{-r dt} 的極限也是 1/2 + (r+sigma^2/2) h/(2 sigma)
qp = q * u * sp.exp(-r * h**2)
serp = sp.series(2 * qp - 1, h, 0, 2).removeO()
assert sp.simplify(serp - (r + sig**2 / 2) * h / sig) == 0
print("q' 的展開 2q'-1 ≈", sp.simplify(serp), "（對應 d1 裡的 r + σ²/2）")

# ---- 數值收斂
def N_(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(S, K, r, s, T):
    d1 = (math.log(S / K) + (r + s * s / 2) * T) / (s * math.sqrt(T)); d2 = d1 - s * math.sqrt(T)
    return S * N_(d1) - K * math.exp(-r * T) * N_(d2)


def crr(S, K, r, s, T, n):
    dt = T / n; u = math.exp(s * math.sqrt(dt)); d = 1 / u
    qq = (math.exp(r * dt) - d) / (u - d)
    lq, l1q = math.log(qq), math.log(1 - qq)
    tot = 0.0
    for j in range(n + 1):
        pay = max(S * u**j * d ** (n - j) - K, 0)
        if pay > 0:
            lp = math.lgamma(n + 1) - math.lgamma(j + 1) - math.lgamma(n - j + 1) + j * lq + (n - j) * l1q
            tot += math.exp(lp) * pay
    return math.exp(-r * T) * tot


S, K, rr, s, TT = 100.0, 105.0, 0.04, 0.25, 1.0
target = bs(S, K, rr, s, TT)
print(f"BS = {target:.6f}")
errs = {}
for n in (10, 50, 100, 500, 1000, 5000, 20000):
    v = crr(S, K, rr, s, TT, n)
    errs[n] = abs(v - target)
    print(f"N={n:6d}  二項樹 {v:.6f}  誤差 {errs[n]:.2e}")
assert errs[50] < errs[10] and errs[20000] < errs[5000] < errs[50]
assert errs[20000] < 5e-4
# 誤差大致隨 1/N 縮小（有鋸齒，不是單調）：取平均尺度看
ratio = (errs[5000] * 5000) / (errs[500] * 500)
print("誤差×N 在 500 與 5000 的比值 =", round(ratio, 2), "（約為 1 表示收斂速度 1/N，鋸齒會讓它偏離）")
print("ch01 習題 4 驗算：通過（數值趨近 BS；收斂定理本身用 CLT，數值只是旁證）")
