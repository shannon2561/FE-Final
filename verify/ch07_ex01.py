"""ch07 習題 1：H(t) = E^Q[ e^{-int_t^T r du} max(S_T - K, 0) | F_t ]。
sympy：beta(t)/beta(T) = e^{-int_t^T r du}（r 隨時間變也成立）；
蒙地卡羅：用折現期望值算買權價格，對照 Black-Scholes 封閉解（利率固定與利率是時間函數兩種）。
"""
import math

import numpy as np
import sympy as sp

# ---------- sympy ----------
t, T, u, r0, r1 = sp.symbols("t T u r0 r1", positive=True)
r_u = r0 + r1 * u
B = lambda x: sp.integrate(r_u.subs(u, sp.Symbol("v")), (sp.Symbol("v"), 0, x))  # int_0^x r
ratio = sp.exp(B(t)) / sp.exp(B(T))                  # beta(t)/beta(T)
disc = sp.exp(-sp.integrate(r_u.subs(u, sp.Symbol("v")), (sp.Symbol("v"), t, T)))
assert sp.simplify(ratio - disc) == 0
print("符號驗算：beta(t)/beta(T) = exp(-int_t^T r du) 通過")

rc, tau = sp.symbols("r tau", positive=True)
assert sp.simplify(sp.integrate(rc, (u, t, T)) - rc * (T - t)) == 0
print("符號驗算：利率固定時 int_t^T r du = r(T-t) 通過")


# ---------- 蒙地卡羅 ----------
def N(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs_call(S, K, r, sigma, tau):
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * tau) / (sigma * math.sqrt(tau))
    d2 = d1 - sigma * math.sqrt(tau)
    return S * N(d1) - K * math.exp(-r * tau) * N(d2)


rng = np.random.default_rng(7)
S0, K, sig, tt, TT = 100.0, 105.0, 0.25, 0.0, 1.0
tau_ = TT - tt
n = 4_000_000
Z = rng.standard_normal(n)
Z = np.concatenate([Z, -Z])  # 對偶變數，降低雜訊

# (a) 利率固定
r = 0.04
ST = S0 * np.exp((r - 0.5 * sig**2) * tau_ + sig * math.sqrt(tau_) * Z)
price = math.exp(-r * tau_) * np.maximum(ST - K, 0).mean()
bs = bs_call(S0, K, r, sig, tau_)
se = math.exp(-r * tau_) * np.maximum(ST - K, 0).std() / math.sqrt(len(Z))
print(f"[固定利率] MC {price:.4f}（標準誤 {se:.4f}），BS 封閉解 {bs:.4f}")
assert abs(price - bs) < 4 * se + 1e-3
mart = (np.exp(-r * tau_) * ST).mean()
print(f"相對價格 martingale 檢查：E^Q[e^(-rT) S_T] = {mart:.4f}，S_0 = {S0}")
assert abs(mart - S0) < 0.1

# (b) 利率是時間的函數 r(u) = a + b u
a, b = 0.03, 0.06
int_r = a * tau_ + 0.5 * b * (TT**2 - tt**2)
ST = S0 * np.exp(int_r - 0.5 * sig**2 * tau_ + sig * math.sqrt(tau_) * Z)
price = math.exp(-int_r) * np.maximum(ST - K, 0).mean()
r_eff = int_r / tau_  # 等效固定利率，BS 公式只依賴 int r du
bs = bs_call(S0, K, r_eff, sig, tau_)
se = math.exp(-int_r) * np.maximum(ST - K, 0).std() / math.sqrt(len(Z))
print(f"[利率隨時間變] MC {price:.4f}（標準誤 {se:.4f}），BS（等效利率）{bs:.4f}")
assert abs(price - bs) < 4 * se + 1e-3
print("蒙地卡羅驗算：通過")
