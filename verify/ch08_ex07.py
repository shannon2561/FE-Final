"""ch08 習題 6（第二題，p.59，簡報編號重複標成習題 6，本專案編為 ex07）：變化類型權證之二的 rho 和 theta。
報酬：S_T <= K1：0；K1 < S_T <= K2：y；S_T > K2：alpha (S_T - K2)。
價值 C = y e^{-r tau}[N(d2K1) - N(d2K2)] + alpha [S N(d1K2) - K2 e^{-r tau} N(d2K2)]。
答案：rho = y e{ -tau[N(d2K1) - N(d2K2)] + (sqrt(tau)/sigma)[n(d2K1) - n(d2K2)] } + alpha K2 tau e N(d2K2)
      theta = y e{ r[N(d2K1) - N(d2K2)] + n(d2K1) m1 - n(d2K2) m2 } + alpha{ -S sigma n(d1K2)/(2 sqrt(tau)) - r K2 e N(d2K2) }
另檢查簡報 p.57 的 delta、Gamma。
"""
import math

import numpy as np
import sympy as sp
from ch08_lib import N, call, d1, d2, fd_r, fd_theta, m_t, mc_price, n

S0, K1, K2, r0, s0, tau0, al, y = 100.0, 95.0, 110.0, 0.04, 0.25, 0.75, 0.5, 6.0
e = math.exp(-r0 * tau0)
rt = math.sqrt(tau0)


def price(S=S0, r=r0, s=s0, tau=tau0):
    ee = math.exp(-r * tau)
    return (y * ee * (N(d2(S, K1, r, s, tau)) - N(d2(S, K2, r, s, tau)))
            + al * call(S, K2, r, s, tau))


payoff = lambda x: np.where(x <= K1, 0.0, np.where(x <= K2, y, al * (x - K2)))
mc, se = mc_price(payoff, S0, r0, s0, tau0)
print(f"價格：MC {mc:.4f}（標準誤 {se:.4f}），公式 {price():.4f}")
assert abs(mc - price()) < 4 * se
xs = np.linspace(50, 200, 301)
assert np.allclose(payoff(xs), y * ((xs > K1) & (xs <= K2)) + al * np.maximum(xs - K2, 0))
print("報酬拆解（數據選擇權 + alpha 個買權）：通過")

D2 = [d2(S0, K, r0, s0, tau0) for K in (K1, K2)]
D1 = [d1(S0, K, r0, s0, tau0) for K in (K1, K2)]
m = [m_t(S0, K, r0, s0, tau0) for K in (K1, K2)]
rho_ans = (y * e * (-tau0 * (N(D2[0]) - N(D2[1])) + rt / s0 * (n(D2[0]) - n(D2[1])))
           + al * K2 * tau0 * e * N(D2[1]))
theta_ans = (y * e * (r0 * (N(D2[0]) - N(D2[1])) + n(D2[0]) * m[0] - n(D2[1]) * m[1])
             + al * (-S0 * s0 * n(D1[1]) / (2 * rt) - r0 * K2 * e * N(D2[1])))

S, r, s, t, T = sp.symbols("S r sigma t T", positive=True)
Nf = lambda z: sp.erf(z / sp.sqrt(2)) / 2 + sp.Rational(1, 2)
tt = T - t
D1s = lambda L: (sp.log(S / L) + (r + s**2 / 2) * tt) / (s * sp.sqrt(tt))
D2s = lambda L: D1s(L) - s * sp.sqrt(tt)
Cs = (y * sp.exp(-r * tt) * (Nf(D2s(K1)) - Nf(D2s(K2)))
      + al * (S * Nf(D1s(K2)) - K2 * sp.exp(-r * tt) * Nf(D2s(K2))))
pt = {S: S0, r: r0, s: s0, T: 1.0, t: 1.0 - tau0}
rho_sym, theta_sym = float(sp.diff(Cs, r).subs(pt)), float(sp.diff(Cs, t).subs(pt))
print(f"rho：sympy {rho_sym:.8f}，答案 {rho_ans:.8f}；theta：sympy {theta_sym:.8f}，答案 {theta_ans:.8f}")
assert abs(rho_sym - rho_ans) < 1e-9 and abs(theta_sym - theta_ans) < 1e-9
fr = fd_r(lambda rr: price(r=rr), r0)
ft = fd_theta(lambda x: price(tau=x), tau0)
print(f"有限差分：rho {fr:.8f}，theta {ft:.8f}")
assert abs(fr - rho_ans) < 1e-6 and abs(ft - theta_ans) < 1e-6
print("習題 6（第二題）全部通過")

# 簡報 p.57
sq = s0 * rt
d2K1, d2K2 = D2
delta_sl = y * e * (n(d2K1) - n(d2K2)) / (S0 * sq) + al * N(D1[1])
h = 1e-3
delta_fd = (price(S=S0 + h) - price(S=S0 - h)) / (2 * h)
gam_fd = (price(S=S0 + 0.05) - 2 * price() + price(S=S0 - 0.05)) / 0.05**2
# 簡報 p.57 Gamma（照圖上寫法，逐項讀）：1/(S s sqrt(tau)) * ( alpha n(d1K2) - y e [ (n(d2K2) d2K2 - n(d2K1) d2K1) - (n(d2K1) - n(d2K2)) s sqrt(tau) ] / (S s sqrt(tau)) )
gamma_sl = (al * n(D1[1]) - y * e * ((n(d2K2) * d2K2 - n(d2K1) * d2K1) - (n(d2K1) - n(d2K2)) * sq) / (S0 * sq)) / (S0 * sq)
print(f"[簡報 p.57] delta：簡報 {delta_sl:.8f}，有限差分 {delta_fd:.8f}")
print(f"[簡報 p.57] Gamma：簡報 {gamma_sl:.8f}，有限差分 {gam_fd:.8f}")
assert abs(delta_sl - delta_fd) < 1e-6
print('簡報 p.57 的 Gamma 照我讀到的式子與有限差分不符（delta 相符），可能是我讀錯式子結構，本課沒有用它')
