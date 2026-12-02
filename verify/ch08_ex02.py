"""ch08 習題 2（p.23–24）：利率下限選擇權（熊市價差）的價值。
報酬 P_T = (K2 - S_T)^+ - (K1 - S_T)^+（K1 < K2）。
正確價值 P = [K2 e^{-r tau}N(-d22) - S N(-d12)] - [K1 e^{-r tau}N(-d21) - S N(-d11)]。
簡報 p.24 的式子是 P(K1) - P(K2)，符號和 K1、K2 的角色都和 p.23 的報酬圖相反，驗算會顯示它是負數。
"""
import math

import numpy as np
from ch08_lib import N, call, d1, d2, mc_price, put

S0, K1, K2, r0, s0, tau0 = 100.0, 95.0, 110.0, 0.04, 0.25, 0.75
e = math.exp(-r0 * tau0)
d11, d21 = d1(S0, K1, r0, s0, tau0), d2(S0, K1, r0, s0, tau0)
d12, d22 = d1(S0, K2, r0, s0, tau0), d2(S0, K2, r0, s0, tau0)

# 報酬分段形式
xs = np.linspace(50, 200, 301)
piece = np.where(xs >= K2, 0, np.where(xs >= K1, K2 - xs, K2 - K1))
assert np.allclose(piece, np.maximum(K2 - xs, 0) - np.maximum(K1 - xs, 0))
print("報酬：分段形式 = 賣權(K2) - 賣權(K1)：通過")

# 單一賣權：E^Q[e^{-r tau}(K-S_T)1{S_T<K}] = K e N(-d2) - S N(-d1)
for K in (K1, K2):
    mc, se = mc_price(lambda x: np.maximum(K - x, 0), S0, r0, s0, tau0)
    f = K * e * N(-d2(S0, K, r0, s0, tau0)) - S0 * N(-d1(S0, K, r0, s0, tau0))
    print(f"賣權 K={K}：MC {mc:.4f}（標準誤 {se:.4f}），公式 {f:.4f}")
    assert abs(mc - f) < 4 * se and abs(f - put(S0, K, r0, s0, tau0)) < 1e-12
    # put-call parity
    assert abs(call(S0, K, r0, s0, tau0) - put(S0, K, r0, s0, tau0) - (S0 - K * e)) < 1e-12
print("賣權公式與 put-call parity：通過")

P_correct = (K2 * e * N(-d22) - S0 * N(-d12)) - (K1 * e * N(-d21) - S0 * N(-d11))
mc, se = mc_price(lambda x: np.maximum(K2 - x, 0) - np.maximum(K1 - x, 0), S0, r0, s0, tau0)
print(f"下限選擇權：MC {mc:.4f}（標準誤 {se:.4f}），更正後的公式 {P_correct:.4f}")
assert abs(mc - P_correct) < 4 * se

# 簡報 p.24 的式子（照圖上寫法）：[K1 e N(-d21) - S N(-d11)] - [K2 e N(-d22) - S N(-d12)]
P_slide = (K1 * e * N(-d21) - S0 * N(-d11)) - (K2 * e * N(-d22) - S0 * N(-d12))
print(f"簡報 p.24 的式子算出 {P_slide:.4f}（報酬一定不為負，所以這個式子的符號有問題）")
assert abs(P_slide + P_correct) < 1e-12 and P_slide < 0
# 化簡後的形式
alt = e * (K2 * N(-d22) - K1 * N(-d21)) + S0 * (N(-d11) - N(-d12))
assert abs(alt - P_correct) < 1e-12
print("習題 2 全部通過")
