"""ch07 習題 4：beta = -(mu - r)/sigma，P 轉 Q：dw^P = dw^Q - (mu - r)/sigma dt。
sympy：密度配方後是平移的標準常態密度；漂移 mu 變成 r。蒙地卡羅：P 下抽樣，用 xi 加權，檢查 Q 下性質和 e^{-rT} S_T 是 martingale。
"""
import math

import numpy as np
import sympy as sp

# ---------- sympy ----------
e, t, mu, r, sg = sp.symbols("epsilon t mu r sigma", real=True, positive=True)
lam = (mu - r) / sg
beta = -lam
wP = sp.sqrt(t) * e
xi = sp.exp(beta * wP - sp.Rational(1, 2) * beta**2 * t)
phi = sp.exp(-e**2 / 2) / sp.sqrt(2 * sp.pi)
dQ = xi * phi
target = sp.exp(-(e + lam * sp.sqrt(t))**2 / 2) / sp.sqrt(2 * sp.pi)   # 平移後的標準常態密度
assert sp.simplify(sp.expand(sp.log(dQ) - sp.log(target), force=True)) == 0
print("符號驗算：xi * phi(eps) 配方後 = phi(eps + (mu-r)sqrt(t)/sigma) 通過")
assert sp.simplify(sp.integrate(sp.simplify(target), (e, -sp.oo, sp.oo)) - 1) == 0
print("符號驗算：新密度總面積為 1 通過")

# w^Q = w^P + lam t，所以 dw^P = dw^Q - lam dt；代入 dS/S = mu dt + sigma dw^P 的漂移
dt, dwQ = sp.symbols("dt dwQ")
expr = sp.expand(mu * dt + sg * (dwQ - lam * dt))
assert sp.simplify(expr.coeff(dt) - r) == 0 and sp.simplify(expr.coeff(dwQ) - sg) == 0
print("符號驗算：Q 下 dS/S = r dt + sigma dw^Q 通過")

# ---------- 蒙地卡羅 ----------
rng = np.random.default_rng(5)
m_, r_, s_, T, S0 = 0.12, 0.03, 0.25, 1.5, 100.0
lam_ = (m_ - r_) / s_
n = 4_000_000
eps = rng.standard_normal(n)                 # P 下
w = np.exp(-lam_ * math.sqrt(T) * eps - 0.5 * lam_**2 * T)   # xi_T = dQ/dP
eps_t = eps + lam_ * math.sqrt(T)            # 應是 Q 下的標準常態
m0, m1, m2 = w.mean(), (w * eps_t).mean(), (w * eps_t**2).mean()
print(f"E^P[xi] = {m0:.4f}（1）；Q 下 eps~ 平均 {m1:.4f}（0），變異 {m2:.4f}（1）")
assert abs(m0 - 1) < 0.01 and abs(m1) < 0.01 and abs(m2 - 1) < 0.02

ST = S0 * np.exp((m_ - 0.5 * s_**2) * T + s_ * math.sqrt(T) * eps)   # P 下的股價
eq = (w * np.exp(-r_ * T) * ST).mean()
print(f"E^Q[e^(-rT) S_T] = E^P[xi e^(-rT) S_T] = {eq:.3f}，S_0 = {S0}")
assert abs(eq - S0) < 0.5
ep = ST.mean()
print(f"對照：P 下 E^P[S_T] = {ep:.2f}，理論 S_0 e^(mu T) = {S0 * math.exp(m_ * T):.2f}（沒折現、沒換測度，不等於 S_0）")
assert abs(ep / (S0 * math.exp(m_ * T)) - 1) < 0.01
print("蒙地卡羅驗算：通過")
