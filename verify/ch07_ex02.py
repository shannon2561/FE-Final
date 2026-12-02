"""ch07 習題 2：測度由 Q 轉成 R 的用意。
E_1 = e^{-r tau} E^Q[S_T 1{S_T>K}] = S_t Pr^R(S_T>K) = S_t N(d1)；E_2 = K e^{-r tau} Pr^Q(S_T>K) = K e^{-r tau} N(d2)。
sympy 檢查 S_T = S_t e^{r tau} xi，以及漂移 r + sigma*beta；蒙地卡羅比較三種算法。
"""
import math

import numpy as np
import sympy as sp

# ---------- sympy ----------
St, r, sg, tau, dw, beta = sp.symbols("S_t r sigma tau dw beta", real=True)
ST = St * sp.exp((r - sg**2 / 2) * tau + sg * dw)
xi = sp.exp(-sg**2 * tau / 2 + sg * dw)
assert sp.simplify(ST - St * sp.exp(r * tau) * xi) == 0
print("符號驗算：S_T = S_t e^{r tau} xi（xi = exp(-sigma^2 tau/2 + sigma dw)）通過")

# Q 下 dw^Q = dw^Qtilde + beta dt 代入 dS/S = r dt + sigma dw^Q，漂移 = r + sigma*beta
dt, dwt = sp.symbols("dt dw_tilde")
expr = sp.expand(r * dt + sg * (dwt + beta * dt))
assert sp.simplify(expr.coeff(dt) - (r + sg * beta)) == 0 and sp.simplify(expr.coeff(dwt) - sg) == 0
print("符號驗算：漂移 = r + sigma*beta，波動不變 通過")

# ---------- 蒙地卡羅 ----------
def N(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


S0, K, rr, sig, T = 100.0, 105.0, 0.04, 0.25, 1.0
sq = math.sqrt(T)
d1 = (math.log(S0 / K) + (rr + 0.5 * sig**2) * T) / (sig * sq)
d2 = d1 - sig * sq
E1_th = S0 * N(d1)
E2_th = K * math.exp(-rr * T) * N(d2)

rng = np.random.default_rng(11)
n = 4_000_000
Z = rng.standard_normal(n)
Z = np.concatenate([Z, -Z])

# 方法 1：留在 Q 下，直接算 e^{-rT} E^Q[S_T 1{S_T>K}]
ST_Q = S0 * np.exp((rr - 0.5 * sig**2) * T + sig * sq * Z)
ind = ST_Q > K
x1 = math.exp(-rr * T) * (ST_Q * ind)
E1_Q = x1.mean()
# 方法 2：Q 下抽樣，乘上 Radon-Nikodym 導數 xi，再當機率算（E^Q[xi 1] = Pr^R）
xi_s = np.exp(-0.5 * sig**2 * T + sig * sq * Z)
pr_R = (xi_s * ind).mean()
E1_R = S0 * pr_R
# 方法 3：直接在 R 下抽樣：S_T = S_0 exp((r + sigma^2/2) T + sigma dw^R)，算 Pr^R
ST_R = S0 * np.exp((rr + 0.5 * sig**2) * T + sig * sq * Z)
E1_R2 = S0 * (ST_R > K).mean()
print(f"E1：直接 Q {E1_Q:.4f}，xi 加權 {E1_R:.4f}，R 下機率 {E1_R2:.4f}，理論 S N(d1) = {E1_th:.4f}")
se1 = x1.std() / math.sqrt(len(Z))
assert abs(E1_Q - E1_th) < 4 * se1 + 1e-3
assert abs(E1_R - E1_th) < 0.1 and abs(E1_R2 - E1_th) < 0.1
assert abs(xi_s.mean() - 1) < 0.005
print(f"E^Q[xi] = {xi_s.mean():.4f}（密度平均應為 1）")

E2_MC = K * math.exp(-rr * T) * ind.mean()
print(f"E2：MC {E2_MC:.4f}，理論 K e^(-rT) N(d2) = {E2_th:.4f}")
assert abs(E2_MC - E2_th) < 0.05

call = E1_th - E2_th
call_mc = math.exp(-rr * T) * np.maximum(ST_Q - K, 0).mean()
print(f"買權：E1 - E2 = {call:.4f}，直接折現期望 {call_mc:.4f}")
assert abs(call - call_mc) < 0.05
print("蒙地卡羅驗算：通過")
