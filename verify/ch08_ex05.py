"""ch08 習題 5（p.45）：抵付型買權的 rho 和 theta。
報酬：S_T > H 時 S_T - K，其他 0（H > K）。價值 C = S N(d1H) - K e^{-r tau} N(d2H)。
答案：rho = K tau e N(d2H) + (H - K)(sqrt(tau)/sigma) e n(d2H)
      theta = e n(d2H)[(H - K) m_H - H sigma/(2 sqrt(tau))] - r K e N(d2H)，m_H = [ln(S/H) - (r - sigma^2/2) tau]/(2 sigma tau^{3/2})
另檢查簡報 p.42 的 delta。
"""
import math

import numpy as np
import sympy as sp
from ch08_lib import N, d1, d2, deductible, fd_r, fd_theta, m_t, mc_price, n

S0, K, H, r0, s0, tau0 = 100.0, 95.0, 110.0, 0.04, 0.25, 0.75
e = math.exp(-r0 * tau0)
rt = math.sqrt(tau0)

mc, se = mc_price(lambda x: np.where(x > H, x - K, 0.0), S0, r0, s0, tau0)
f = deductible(S0, K, H, r0, s0, tau0)
print(f"價格：MC {mc:.4f}（標準誤 {se:.4f}），公式 {f:.4f}")
assert abs(mc - f) < 4 * se

d1H, d2H = d1(S0, H, r0, s0, tau0), d2(S0, H, r0, s0, tau0)
mH = m_t(S0, H, r0, s0, tau0)
rho_ans = K * tau0 * e * N(d2H) + (H - K) * rt / s0 * e * n(d2H)
theta_ans = e * n(d2H) * ((H - K) * mH - H * s0 / (2 * rt)) - r0 * K * e * N(d2H)

S, r, s, t, T = sp.symbols("S r sigma t T", positive=True)
Nf = lambda z: sp.erf(z / sp.sqrt(2)) / 2 + sp.Rational(1, 2)
tt = T - t
D1 = (sp.log(S / H) + (r + s**2 / 2) * tt) / (s * sp.sqrt(tt))
D2 = D1 - s * sp.sqrt(tt)
Cs = S * Nf(D1) - K * sp.exp(-r * tt) * Nf(D2)
pt = {S: S0, r: r0, s: s0, T: 1.0, t: 1.0 - tau0}
rho_sym, theta_sym = float(sp.diff(Cs, r).subs(pt)), float(sp.diff(Cs, t).subs(pt))
print(f"rho：sympy {rho_sym:.8f}，答案 {rho_ans:.8f}；theta：sympy {theta_sym:.8f}，答案 {theta_ans:.8f}")
assert abs(rho_sym - rho_ans) < 1e-9 and abs(theta_sym - theta_ans) < 1e-9
fr = fd_r(lambda rr: deductible(S0, K, H, rr, s0, tau0), r0)
ft = fd_theta(lambda x: deductible(S0, K, H, r0, s0, x), tau0)
print(f"有限差分：rho {fr:.8f}，theta {ft:.8f}")
assert abs(fr - rho_ans) < 1e-6 and abs(ft - theta_ans) < 1e-6

# 簡報 p.42 delta = N(d1H) + (H-K) e n(d2H)/(S sigma sqrt(tau))
delta_sl = N(d1H) + (H - K) * e * n(d2H) / (S0 * s0 * rt)
h = 1e-3
delta_fd = (deductible(S0 + h, K, H, r0, s0, tau0) - deductible(S0 - h, K, H, r0, s0, tau0)) / (2 * h)
print(f"[簡報 p.42] delta：簡報 {delta_sl:.8f}，有限差分 {delta_fd:.8f}")
assert abs(delta_sl - delta_fd) < 1e-6
# 報酬 = 買權(K) - 買權 在 H 之後才起算（H 處有跳躍）：驗證分段形式 = (S-K) 1{S>H}
xs = np.linspace(50, 200, 301)
assert np.allclose(np.where(xs > H, xs - K, 0), (xs - K) * (xs > H))
print("習題 5 全部通過")
