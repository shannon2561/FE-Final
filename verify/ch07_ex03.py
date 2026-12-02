"""ch07 習題 3：beta_t = sigma，dw^Q = dw^R + sigma dt，R 下 dS/S = (r + sigma^2) dt + sigma dw^R。
sympy 檢查密度 xi_t = S_t/(S_0 e^{rt}) 與指數合併；蒙地卡羅用 xi 當權重，檢查 w^Q - sigma t 在 R 下是布朗運動。
"""
import math

import numpy as np
import sympy as sp

# ---------- sympy ----------
t, r, sg, wQ, wR, S0 = sp.symbols("t r sigma w_Q w_R S_0", real=True)
# xi_t = exp(sigma w^Q - sigma^2 t / 2)
xi = sp.exp(sg * wQ - sg**2 * t / 2)
St = S0 * sp.exp((r - sg**2 / 2) * t + sg * wQ)
assert sp.simplify(St / (S0 * sp.exp(r * t)) - xi) == 0
print("符號驗算：xi_t = S_t / (S_0 e^{rt}) 通過")

# w^Q = w^R + sigma t 代入 S_t 的指數，應得 (r + sigma^2/2) t + sigma w^R
St_R = St.subs(wQ, wR + sg * t)
assert sp.simplify(St_R - S0 * sp.exp((r + sg**2 / 2) * t + sg * wR)) == 0
print("符號驗算：R 下 S_t = S_0 exp((r + sigma^2/2) t + sigma w^R) 通過")

# 微分形式：dS/S = r dt + sigma dw^Q，代入 dw^Q = dw^R + sigma dt
dt, dwR = sp.symbols("dt dw_R")
e = sp.expand(r * dt + sg * (dwR + sg * dt))
assert sp.simplify(e.coeff(dt) - (r + sg**2)) == 0 and sp.simplify(e.coeff(dwR) - sg) == 0
print("符號驗算：dS/S 在 R 下的漂移 = r + sigma^2 通過")

# ---------- 蒙地卡羅 ----------
rng = np.random.default_rng(3)
r_, s_, T, S0_ = 0.04, 0.3, 2.0, 100.0
n = 4_000_000
wq = math.sqrt(T) * rng.standard_normal(n)   # Q 下的 w^Q_T
w = np.exp(s_ * wq - 0.5 * s_**2 * T)        # xi_T
x = wq - s_ * T                               # 應是 R 下的布朗運動 w^R_T

m0 = w.mean()
m1 = (w * x).mean()
m2 = (w * x**2).mean()
print(f"E^Q[xi] = {m0:.4f}（應為 1）")
print(f"R 下 w^R_T：平均 {m1:.4f}（應為 0），變異 {m2:.4f}（應為 T = {T}）")
assert abs(m0 - 1) < 0.02 and abs(m1) < 0.02 and abs(m2 - T) < 0.05

ST = S0_ * np.exp((r_ - 0.5 * s_**2) * T + s_ * wq)
er = (w * ST).mean()
th = S0_ * math.exp((r_ + s_**2) * T)
print(f"E^R[S_T]：模擬 {er:.2f}，理論 S_0 e^((r+sigma^2)T) = {th:.2f}")
assert abs(er / th - 1) < 0.02
chk = (w * np.exp(-r_ * T) * ST / S0_).mean()   # = E^Q[xi * S_T/(S_0 e^{rT})] = E^Q[xi^2] = e^{sigma^2 T}
print(f"E^Q[xi * S_T/(S_0 e^(rT))] = {chk:.4f}，e^(sigma^2 T) = {math.exp(s_**2 * T):.4f}")
assert abs(chk / math.exp(s_**2 * T) - 1) < 0.02
print("蒙地卡羅驗算：通過")
