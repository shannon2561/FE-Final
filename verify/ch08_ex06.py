"""ch08 習題 6（p.52）：變化類型權證之一的 rho 和 theta。
報酬：S_T <= K：0；K < S_T <= H：S_T - K；S_T > H：alpha (S_T - K)。
價值 C = c(K) - (1 - alpha) * deductible(K, H)，c 是一般買權。
答案：rho = K tau e N(d2K) - (1-alpha)[K tau e N(d2H) + (H-K)(sqrt(tau)/sigma) e n(d2H)]
      theta = [-S sigma n(d1K)/(2 sqrt(tau)) - r K e N(d2K)] - (1-alpha){ e n(d2H)[(H-K) m_H - H sigma/(2 sqrt(tau))] - r K e N(d2H) }
"""
import math

import numpy as np
import sympy as sp
from ch08_lib import N, call, d1, d2, deductible, fd_r, fd_theta, m_t, mc_price, n

S0, K, H, r0, s0, tau0, al = 100.0, 95.0, 110.0, 0.04, 0.25, 0.75, 0.4
e = math.exp(-r0 * tau0)
rt = math.sqrt(tau0)


def price(S=S0, r=r0, s=s0, tau=tau0):
    return call(S, K, r, s, tau) - (1 - al) * deductible(S, K, H, r, s, tau)


payoff = lambda x: np.where(x <= K, 0.0, np.where(x <= H, x - K, al * (x - K)))
mc, se = mc_price(payoff, S0, r0, s0, tau0)
print(f"價格：MC {mc:.4f}（標準誤 {se:.4f}），公式 {price():.4f}")
assert abs(mc - price()) < 4 * se
# 報酬拆解：call(K) - (1-alpha)(S-K)1{S>H}
xs = np.linspace(50, 200, 301)
assert np.allclose(payoff(xs), np.maximum(xs - K, 0) - (1 - al) * (xs - K) * (xs > H))
print("報酬拆解：通過")

d1K, d2K = d1(S0, K, r0, s0, tau0), d2(S0, K, r0, s0, tau0)
d1H, d2H = d1(S0, H, r0, s0, tau0), d2(S0, H, r0, s0, tau0)
mH = m_t(S0, H, r0, s0, tau0)
rho_ans = (K * tau0 * e * N(d2K)
           - (1 - al) * (K * tau0 * e * N(d2H) + (H - K) * rt / s0 * e * n(d2H)))
theta_ans = ((-S0 * s0 * n(d1K) / (2 * rt) - r0 * K * e * N(d2K))
             - (1 - al) * (e * n(d2H) * ((H - K) * mH - H * s0 / (2 * rt)) - r0 * K * e * N(d2H)))

S, r, s, t, T = sp.symbols("S r sigma t T", positive=True)
Nf = lambda z: sp.erf(z / sp.sqrt(2)) / 2 + sp.Rational(1, 2)
tt = T - t
D1 = lambda L: (sp.log(S / L) + (r + s**2 / 2) * tt) / (s * sp.sqrt(tt))
D2 = lambda L: D1(L) - s * sp.sqrt(tt)
cs = lambda L: S * Nf(D1(L)) - L * sp.exp(-r * tt) * Nf(D2(L))
dcs = S * Nf(D1(H)) - K * sp.exp(-r * tt) * Nf(D2(H))
Cs = cs(K) - (1 - al) * dcs
pt = {S: S0, r: r0, s: s0, T: 1.0, t: 1.0 - tau0}
rho_sym, theta_sym = float(sp.diff(Cs, r).subs(pt)), float(sp.diff(Cs, t).subs(pt))
print(f"rho：sympy {rho_sym:.8f}，答案 {rho_ans:.8f}；theta：sympy {theta_sym:.8f}，答案 {theta_ans:.8f}")
assert abs(rho_sym - rho_ans) < 1e-9 and abs(theta_sym - theta_ans) < 1e-9
fr = fd_r(lambda rr: price(r=rr), r0)
ft = fd_theta(lambda x: price(tau=x), tau0)
print(f"有限差分：rho {fr:.8f}，theta {ft:.8f}")
assert abs(fr - rho_ans) < 1e-6 and abs(ft - theta_ans) < 1e-6
print("習題 6 全部通過")
