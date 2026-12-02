"""ch01 課程講解裡的數字：一期例子 0.633、Delta=0.25、複製、動態 Delta 避險表（簡報 p.20–52）。"""
import math

import sympy as sp

# 一期：S0=20, 上22 下18, K=21, r=12%, T=0.25
r, T = 0.12, 0.25
fu, fd = 1, 0
Delta = sp.Rational(fu - fd) / (22 - 18)
assert Delta == sp.Rational(1, 4)
pv = 4.5 * math.exp(-r * T)
print("投資組合現值", round(pv, 4))
assert abs(pv - 4.3670) < 5e-5
f = 20 * 0.25 - pv
assert abs(f - 0.633) < 5e-4
q = (math.exp(r * T) - 0.9) / (1.1 - 0.9)           # 簡報 u=1.1,d=0.9 同比例
assert abs(math.exp(-r * T) * q - f) < 1e-12 and abs(q - 0.6523) < 5e-5
print("一期：Delta=0.25，f=0.633，q=0.6523，兩種算法一致")

# 複製：Δ=0.25, B=-4.367
Dl, B = sp.symbols("D B")
sol = sp.solve([22 * Dl - B * sp.exp(r * T) - 1, 18 * Dl - B * sp.exp(r * T)], [Dl, B])
assert abs(float(sol[Dl]) - 0.25) < 1e-12 and abs(float(sol[B]) - 4.367) < 5e-4
# 注意：簡報 p.34 寫 B=-4.367，但照它的式子 22Δ - B e^{rT} = 1，B 應為 +4.367（B 是借款額）
print("複製投資組合 Δ=", sol[Dl], " B=", round(float(sol[B]), 4))

# 動態 Delta 避險（簡報 p.47–52）
qq = q
rdt = math.exp(r * 0.25)
fD, fE, fF = 3.2, 0, 0
fB = math.exp(-r*0.25) * (qq*fD + (1-qq)*fE); fC = 0.0
fA = math.exp(-r*0.25) * (qq*fB + (1-qq)*fC)
dA = (fB - fC) / (22 - 18); dB = (fD - fE) / (24.2 - 19.8)
print(f"fA={fA:.4f} fB={fB:.4f} Delta(A)={dA:.4f} Delta(B)={dB:.4f}")
assert abs(dA - 0.5064) < 5e-5 and abs(dB - 0.7273) < 5e-5
BA = fA - dA * 20
assert abs(BA + 8.8457) < 6e-4
# 到 B：買進 (dB-dA) 股，用借款付
B_B = BA * rdt - (dB - dA) * 22
assert abs(B_B + 13.9749) < 6e-4
assert abs(dB * 22 + B_B - fB) < 6e-4          # 自我融資：組合價值 = 2.0257
# 到 D：價值應該 = 3.2；到 E：應該 = 0
assert abs(dB * 24.2 + B_B * rdt - 3.2) < 6e-4
assert abs(dB * 19.8 + B_B * rdt - 0) < 6e-4
print("動態 Delta 避險：B 節點借款 -13.9749，到期 D=3.2、E=0，自我融資成立")
print("ch01 課程講解數字驗算：通過")
