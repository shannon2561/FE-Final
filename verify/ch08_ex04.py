"""ch08 習題 4（p.36–37）：數據買權與複合數據買權的價值。
DC = X e^{-r tau} N(d2)；CDO = X e^{-r tau}[N(d21) - N(d22)]。
蒙地卡羅對公式，並用 sympy 驗算「Pr^Q(S_T > K) = N(d2)」的不等式整理。
"""
import math

import numpy as np
import sympy as sp
from ch08_lib import N, d2, digital, mc_price

S0, K1, K2, r0, s0, tau0, X = 100.0, 95.0, 110.0, 0.04, 0.25, 0.75, 10.0
e = math.exp(-r0 * tau0)

# 不等式整理：S e^{(r - s^2/2)tau + s sqrt(tau) Z} > K  <=>  Z > -d2
S, K, r, s, tau, Z = sp.symbols("S K r sigma tau Z", positive=True)
Zr = sp.symbols("Zr", real=True)
d2s = (sp.log(S / K) + (r - s**2 / 2) * tau) / (s * sp.sqrt(tau))
# 在邊界 Z = -d2，股價剛好等於 K
boundary = S * sp.exp((r - s**2 / 2) * tau + s * sp.sqrt(tau) * (-d2s))
assert sp.simplify(boundary - K) == 0
print("邊界：Z = -d2 時 S_T = K：通過")

# 數據買權
mc, se = mc_price(lambda x: X * (x > K1), S0, r0, s0, tau0)
f = X * e * N(d2(S0, K1, r0, s0, tau0))
print(f"數據買權：MC {mc:.4f}（標準誤 {se:.4f}），公式 {f:.4f}")
assert abs(mc - f) < 4 * se and abs(f - digital(S0, K1, r0, s0, tau0, X)) < 1e-12

# 複合數據買權
mc, se = mc_price(lambda x: X * ((x > K1) & (x < K2)), S0, r0, s0, tau0)
f2 = X * e * (N(d2(S0, K1, r0, s0, tau0)) - N(d2(S0, K2, r0, s0, tau0)))
print(f"複合數據買權：MC {mc:.4f}（標準誤 {se:.4f}），公式 {f2:.4f}")
assert abs(mc - f2) < 4 * se

# 複合 = DC(K1) - DC(K2)（K1 < S_T < K2 與 S_T <= K2 差一個機率為 0 的點）
assert abs(f2 - (digital(S0, K1, r0, s0, tau0, X) - digital(S0, K2, r0, s0, tau0, X))) < 1e-12
# 普通買權 = 股票或無 - K 單位現金或無：用蒙地卡羅確認 N(d1) 那一半
from ch08_lib import d1, call
mc, se = mc_price(lambda x: x * (x > K1), S0, r0, s0, tau0)
assert abs(mc - S0 * N(d1(S0, K1, r0, s0, tau0))) < 4 * se
print("股票或無 = S N(d1)：通過")
print("習題 4 全部通過")
