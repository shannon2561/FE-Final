"""ch11 後定選擇權（簡報 p.3-9，沒有習題，只驗課程講解）。
1. sympy：買賣權平價 P = C + K e^{-r(T-t)} - S_t；w(t) = C + max(0, K e^{-r(T-t)} - S_t)；
   用 K' = K e^{-r(T-t)} 的賣權公式，和簡報的 y1、y2 一致（r t 併進 ln 裡）。
2. 蒙地卡羅：在選擇時點 t 取 max(買權價值, 賣權價值)，折現回 0，對照封閉解。
3. 特例：t -> 0 是 max(買權, 賣權)；t = T 是跨式（買權 + 賣權）。
簡報公式的分母 sigma*sqrt(T) 與 sqrt(t) 混用處，用 [簡報錯誤] 標出。
"""
import math
import sys

import numpy as np
import sympy as sp
from scipy.stats import norm

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
N = norm.cdf

# ---------- 1. sympy ----------
S, K, r, sg, t, T = sp.symbols("S K r sigma t T", positive=True)
Nf = lambda x: (1 + sp.erf(x / sp.sqrt(2))) / 2
d1 = lambda tau: (sp.log(S / K) + (r + sg**2 / 2) * tau) / (sg * sp.sqrt(tau))
d2 = lambda tau: d1(tau) - sg * sp.sqrt(tau)
C = S * Nf(d1(T - t)) - K * sp.exp(-r * (T - t)) * Nf(d2(T - t))
P = K * sp.exp(-r * (T - t)) * Nf(-d2(T - t)) - S * Nf(-d1(T - t))
vals = {S: 100, K: 95, r: sp.Rational(4, 100), sg: sp.Rational(25, 100), t: sp.Rational(1, 3), T: 1}
par = (P - (C + K * sp.exp(-r * (T - t)) - S)).subs(vals)
assert abs(float(par)) < 1e-12
print("1. 平價 P = C + K e^(-r(T-t)) - S_t 通過（數值代入）")

# 以 K' = K e^{-r(T-t)}、到期 t 的賣權，price at 0
Kp = K * sp.exp(-r * (T - t))
dd1 = (sp.log(S / Kp) + (r + sg**2 / 2) * t) / (sg * sp.sqrt(t))
dd2 = dd1 - sg * sp.sqrt(t)
Pput = Kp * sp.exp(-r * t) * Nf(-dd2) - S * Nf(-dd1)
# 簡報 y1 = [ln(S/(K e^{-rT})) + sigma^2 t / 2] / (sigma sqrt t)
y1 = (sp.log(S / (K * sp.exp(-r * T))) + sg**2 * t / 2) / (sg * sp.sqrt(t))
y2 = y1 - sg * sp.sqrt(t)
Pslide = K * sp.exp(-r * T) * Nf(-y2) - S * Nf(-y1)
assert abs(float((dd1 - y1).subs(vals))) < 1e-12 and abs(float((Pput - Pslide).subs(vals))) < 1e-12
assert abs(float(sp.simplify(sp.expand_log(dd1 - y1, force=True)).subs(vals))) < 1e-12
print("   ln(S0/K') + r t = ln(S0/(K e^{-rT}))，所以 K' 的賣權價值就是簡報 p.9 的 y1、y2 寫法：通過")

# ---------- 2. 蒙地卡羅 ----------
S0, Kk, rr, sig, tt, TT = 100.0, 95.0, 0.04, 0.25, 1 / 3, 1.0


def bs(S_, K_, r_, s_, tau):
    d1_ = (np.log(S_ / K_) + (r_ + 0.5 * s_**2) * tau) / (s_ * np.sqrt(tau))
    d2_ = d1_ - s_ * np.sqrt(tau)
    c = S_ * N(d1_) - K_ * np.exp(-r_ * tau) * N(d2_)
    p = K_ * np.exp(-r_ * tau) * N(-d2_) - S_ * N(-d1_)
    return c, p


def chooser_closed(S0, K, r, s, t, T):
    y1_ = (math.log(S0 / (K * math.exp(-r * T))) + 0.5 * s**2 * t) / (s * math.sqrt(t))
    y2_ = y1_ - s * math.sqrt(t)
    d1_ = (math.log(S0 / K) + (r + 0.5 * s**2) * T) / (s * math.sqrt(T))
    d2_ = d1_ - s * math.sqrt(T)
    return S0 * (N(d1_) - N(-y1_)) - K * math.exp(-r * T) * (N(d2_) - N(-y2_))


rng = np.random.default_rng(11)
Z = rng.standard_normal(4_000_000)
Z = np.concatenate([Z, -Z])


def chooser_mc(S0, K, r, s, t, T):
    St = S0 * np.exp((r - 0.5 * s**2) * t + s * math.sqrt(t) * Z)
    c, p = bs(St, K, r, s, T - t)
    w = math.exp(-r * t) * np.maximum(c, p)
    return w.mean(), w.std() / math.sqrt(len(w))


for (t_, K_) in [(1 / 3, 95.0), (0.5, 100.0), (0.8, 110.0)]:
    cf = chooser_closed(S0, K_, rr, sig, t_, TT)
    m, se = chooser_mc(S0, K_, rr, sig, t_, TT)
    print(f"2. t={t_:.3f}, K={K_}: 封閉解 {cf:.5f}，蒙地卡羅 {m:.5f}（標準誤 {se:.5f}）")
    assert abs(cf - m) < 4 * se
# 也驗證 w(t) = C + max(0, K e^{-r(T-t)} - S_t) 逐點成立
St = S0 * np.exp(np.linspace(-0.5, 0.5, 11))
c, p = bs(St, Kk, rr, sig, TT - tt)
assert np.allclose(np.maximum(c, p), c + np.maximum(0, Kk * math.exp(-rr * (TT - tt)) - St))
print("   逐點：max(C, P) = C + max(0, K e^{-r(T-t)} - S_t) 通過")

# ---------- 3. 特例 ----------
c0, p0 = bs(S0, Kk, rr, sig, TT)
cf0 = chooser_closed(S0, Kk, rr, sig, 1e-10, TT)
print(f"3. t 趨近 0：封閉解 {cf0:.5f}，max(買權, 賣權) = {max(c0, p0):.5f}")
assert abs(cf0 - max(c0, p0)) < 1e-6
cfT = chooser_closed(S0, Kk, rr, sig, TT - 1e-10, TT)
print(f"   t 趨近 T：封閉解 {cfT:.5f}，買權 + 賣權（跨式）= {c0 + p0:.5f}")
assert abs(cfT - (c0 + p0)) < 1e-6
print("   [簡報錯誤] p.4 寫「若 t = T，後定選擇權為複合選擇權」。t = T 時到期收益是 max(S_T-K, K-S_T) 即 |S_T - K|，價值等於跨式；")
print("   後定選擇權和複合選擇權（以選擇權為標的）是不同的東西。")
print("   [簡報錯誤] p.6 d_{1,Ke^{-rT},t} 與 d_{2,Ke^{-rT},t} 的分母寫 σ√T，且 d2 = d1 - σ√T；正確應是 σ√t，d2 = d1 - σ√t（p.9 已寫成 √t）。")
print("   p.7、p.8 賣權那一項的分母也有 σ√T 與 σ√t 混用。已照正確的做。")
print("全部通過")
