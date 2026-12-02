"""ch08 習題 1（p.22）：上限型買權（牛市價差）的 rho 和 theta。
C = c(K1) - c(K2)，c(K) = S N(d1) - K e^{-r tau} N(d2)。
答案：rho = tau e^{-r tau}[K1 N(d21) - K2 N(d22)]
      theta = -(sigma S /(2 sqrt tau))[n(d11) - n(d12)] - r e^{-r tau}[K1 N(d21) - K2 N(d22)]
驗算：(1) 恆等式 S n(d1) = K e^{-r tau} n(d2)；(2) sympy 直接微分 vs 答案；(3) 有限差分 vs 答案；(4) 蒙地卡羅價格。
"""
import math

import numpy as np
import sympy as sp
from ch08_lib import N, call, d1, d2, fd_r, fd_theta, mc_price, n

S0, K1, K2, r0, s0, tau0 = 100.0, 95.0, 110.0, 0.04, 0.25, 0.75

# ---- sympy ----
S, K, r, s, tau, t, T = sp.symbols("S K r sigma tau t T", positive=True)
Nf = lambda z: sp.erf(z / sp.sqrt(2)) / 2 + sp.Rational(1, 2)
nf = lambda z: sp.exp(-z**2 / 2) / sp.sqrt(2 * sp.pi)
D1 = lambda L, tt: (sp.log(S / L) + (r + s**2 / 2) * tt) / (s * sp.sqrt(tt))
D2 = lambda L, tt: D1(L, tt) - s * sp.sqrt(tt)
call_s = lambda L, tt: S * Nf(D1(L, tt)) - L * sp.exp(-r * tt) * Nf(D2(L, tt))
k1, k2 = sp.symbols("K1 K2", positive=True)
tt_ = T - t
C = call_s(k1, tt_) - call_s(k2, tt_)
pt = {S: S0, k1: K1, k2: K2, r: r0, s: s0, T: 1.0, t: 1.0 - tau0}
env = lambda e: float(e.subs(pt))

e_ = math.exp(-r0 * tau0)
rho_ans = tau0 * e_ * (K1 * N(d2(S0, K1, r0, s0, tau0)) - K2 * N(d2(S0, K2, r0, s0, tau0)))
theta_ans = (-s0 * S0 / (2 * math.sqrt(tau0)) * (n(d1(S0, K1, r0, s0, tau0)) - n(d1(S0, K2, r0, s0, tau0)))
             - r0 * e_ * (K1 * N(d2(S0, K1, r0, s0, tau0)) - K2 * N(d2(S0, K2, r0, s0, tau0))))

# (1) 恆等式
for L in (K1, K2):
    assert abs(S0 * n(d1(S0, L, r0, s0, tau0)) - L * e_ * n(d2(S0, L, r0, s0, tau0))) < 1e-12
print("(1) S n(d1) = K e^{-r tau} n(d2)：通過")

# (2) sympy 直接微分
rho_sym, theta_sym = env(sp.diff(C, r)), env(sp.diff(C, t))
print(f"(2) rho：sympy {rho_sym:.8f}，答案 {rho_ans:.8f}；theta：sympy {theta_sym:.8f}，答案 {theta_ans:.8f}")
assert abs(rho_sym - rho_ans) < 1e-9 and abs(theta_sym - theta_ans) < 1e-9

# (3) 有限差分
price = lambda rr: call(S0, K1, rr, s0, tau0) - call(S0, K2, rr, s0, tau0)
price_tau = lambda tt: call(S0, K1, r0, s0, tt) - call(S0, K2, r0, s0, tt)
print(f"(3) rho 有限差分 {fd_r(price, r0):.8f}；theta 有限差分 {fd_theta(price_tau, tau0):.8f}")
assert abs(fd_r(price, r0) - rho_ans) < 1e-6 and abs(fd_theta(price_tau, tau0) - theta_ans) < 1e-6

# (4) 蒙地卡羅價格（報酬 (S-K1)^+ - (S-K2)^+）
mc, se = mc_price(lambda x: np.maximum(x - K1, 0) - np.maximum(x - K2, 0), S0, r0, s0, tau0)
print(f"(4) 價格：MC {mc:.4f}（標準誤 {se:.4f}），公式 {price(r0):.4f}")
assert abs(mc - price(r0)) < 4 * se
# 報酬分段形式 = 兩個買權的差
xs = np.linspace(50, 200, 301)
piece = np.where(xs <= K1, 0, np.where(xs <= K2, xs - K1, K2 - K1))
assert np.allclose(piece, np.maximum(xs - K1, 0) - np.maximum(xs - K2, 0))
print("(5) 分段報酬 = 兩買權之差：通過")
print("習題 1 全部通過")
