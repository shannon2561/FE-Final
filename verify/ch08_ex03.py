"""ch08 習題 3（p.35）：局部支付型買權的 rho 和 theta。
報酬：S_T 在 (K1, K2) 之間時 y + alpha (S_T - K1)，否則 0（y > 0）。
價值：C = alpha S [N(d11) - N(d12)] + (y - alpha K1) e^{-r tau} [N(d21) - N(d22)]。
答案：beta = y - alpha K1，y1 = y，y2 = y + alpha (K2 - K1)
  rho = -tau beta e [N(d21) - N(d22)] + (e sqrt(tau)/sigma) [y1 n(d21) - y2 n(d22)]
  theta = r beta e [N(d21) - N(d22)] + e [y1 n(d21) m1 - y2 n(d22) m2] - (alpha sigma/(2 sqrt(tau))) e [K1 n(d21) - K2 n(d22)]
  m_i = dd_{2,i}/dt = [ln(S/K_i) - (r - sigma^2/2) tau]/(2 sigma tau^{3/2})
同時檢查簡報 p.33、p.34 的 delta、Gamma、vega。
"""
import math

import numpy as np
import sympy as sp
from ch08_lib import N, d1, d2, fd_r, fd_theta, m_t, mc_price, n

S0, K1, K2, r0, s0, tau0 = 100.0, 95.0, 110.0, 0.04, 0.25, 0.75
al, y = 0.6, 8.0


def price(S=S0, r=r0, s=s0, tau=tau0, al=al):
    e = math.exp(-r * tau)
    return (al * S * (N(d1(S, K1, r, s, tau)) - N(d1(S, K2, r, s, tau)))
            + (y - al * K1) * e * (N(d2(S, K1, r, s, tau)) - N(d2(S, K2, r, s, tau))))


# 價格：蒙地卡羅
payoff = lambda x: np.where((x > K1) & (x < K2), y + al * (x - K1), 0.0)
mc, se = mc_price(payoff, S0, r0, s0, tau0)
print(f"價格：MC {mc:.4f}（標準誤 {se:.4f}），公式 {price():.4f}")
assert abs(mc - price()) < 4 * se

# 答案
e = math.exp(-r0 * tau0)
rt = math.sqrt(tau0)
D2 = [d2(S0, K, r0, s0, tau0) for K in (K1, K2)]
D1 = [d1(S0, K, r0, s0, tau0) for K in (K1, K2)]
beta = y - al * K1
y1, y2 = y, y + al * (K2 - K1)
m = [m_t(S0, K, r0, s0, tau0) for K in (K1, K2)]
rho_ans = (-tau0 * beta * e * (N(D2[0]) - N(D2[1]))
           + e * rt / s0 * (y1 * n(D2[0]) - y2 * n(D2[1])))
theta_ans = (r0 * beta * e * (N(D2[0]) - N(D2[1]))
             + e * (y1 * n(D2[0]) * m[0] - y2 * n(D2[1]) * m[1])
             - al * s0 / (2 * rt) * e * (K1 * n(D2[0]) - K2 * n(D2[1])))

# sympy 直接微分
S, r, s, t, T = sp.symbols("S r sigma t T", positive=True)
k1, k2, a, yy = K1, K2, al, y
Nf = lambda z: sp.erf(z / sp.sqrt(2)) / 2 + sp.Rational(1, 2)
tt = T - t
D1s = lambda L: (sp.log(S / L) + (r + s**2 / 2) * tt) / (s * sp.sqrt(tt))
D2s = lambda L: D1s(L) - s * sp.sqrt(tt)
Cs = a * S * (Nf(D1s(k1)) - Nf(D1s(k2))) + (yy - a * k1) * sp.exp(-r * tt) * (Nf(D2s(k1)) - Nf(D2s(k2)))
pt = {S: S0, r: r0, s: s0, T: 1.0, t: 1.0 - tau0}
rho_sym, theta_sym = float(sp.diff(Cs, r).subs(pt)), float(sp.diff(Cs, t).subs(pt))
print(f"rho：sympy {rho_sym:.8f}，答案 {rho_ans:.8f}；theta：sympy {theta_sym:.8f}，答案 {theta_ans:.8f}")
assert abs(rho_sym - rho_ans) < 1e-8 and abs(theta_sym - theta_ans) < 1e-8
fr = fd_r(lambda rr: price(r=rr), r0)
ft = fd_theta(lambda tt_: price(tau=tt_), tau0)
print(f"有限差分：rho {fr:.8f}，theta {ft:.8f}")
assert abs(fr - rho_ans) < 1e-6 and abs(ft - theta_ans) < 1e-6
# alpha = 0：複合數據買權
assert abs(price(al=0.0) - y * e * (N(D2[0]) - N(D2[1]))) < 1e-12
print("習題 3 全部通過（alpha = 0 時退化成複合數據買權：通過）")

# ---- 簡報 p.33、p.34 的 delta、Gamma、vega ----
h = 1e-3
delta_fd = (price(S=S0 + h) - price(S=S0 - h)) / (2 * h)
gam_fd = (price(S=S0 + 0.05) - 2 * price() + price(S=S0 - 0.05)) / 0.05**2
vega_fd = (price(s=s0 + 1e-5) - price(s=s0 - 1e-5)) / 2e-5
d11, d12 = D1
d21, d22 = D2
sq = s0 * rt
delta_sl = (e * beta * (n(d21) - n(d22)) / (S0 * sq) + al * (n(d11) - n(d12)) / sq + al * (N(d11) - N(d12)))
gamma_sl = (e * beta * (n(d22) * (d22 + sq) - n(d21) * (d21 + sq)) / (s0**2 * S0**2 * tau0)
            + al * (-n(d11) * d11 + n(d12) * d12) / (s0**2 * S0 * tau0)
            + al * (n(d11) - n(d12)) / (s0 * S0 * rt))
vega_sl = (e * beta * (n(d21) * (1 - d21 / sq) - n(d22) * (1 - d22 / sq)) * tau0
           + al * S0 * (n(d11) * (1 - d11 / sq) - n(d12) * (1 - d12 / sq)) * tau0)
print(f"[簡報 p.33–34] delta：簡報 {delta_sl:.6f}，有限差分 {delta_fd:.6f}")
print(f"[簡報 p.33]   Gamma：簡報 {gamma_sl:.6f}，有限差分 {gam_fd:.6f}")
print(f"[簡報 p.34]   vega ：簡報 {vega_sl:.6f}，有限差分 {vega_fd:.6f}")
# 我自己推的 vega：d(d1)/d(sigma) = -d2/sigma，d(d2)/d(sigma) = -d1/sigma
vega_mine = (e * beta * (n(d21) * (-d11 / s0) - n(d22) * (-d12 / s0))
             + al * S0 * (n(d11) * (-d21 / s0) - n(d12) * (-d22 / s0)))
print(f"[本課] vega：{vega_mine:.6f}，有限差分 {vega_fd:.6f}")
assert abs(vega_mine - vega_fd) < 1e-4
print("簡報 p.34 的 vega 與有限差分不符（delta、Gamma 相符）")
