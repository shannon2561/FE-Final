"""ch09 課程講解的驗算（簡報沒有習題，只驗講解裡的公式）。
1. 單一標的：資產或無償、現金或無償的買權與賣權價值（蒙地卡羅）、平價關係、delta / Gamma / vega（sympy 微分）
2. 二元素現金或無償（BCNC、BCNP、BCN(I)、BCN(II)）：價值（蒙地卡羅）、delta、漸近性、摘要表
3. C-Brick：四項 N2 的組合（蒙地卡羅）、delta
4. 二元素資產或無償（BANC、BANP、BAN(I)、BAN(II)）：測度轉換後的漂移、價值、delta、漸近性
5. A-Brick：價值、delta
簡報公式與正確結果不符的地方，用 [簡報錯誤] 標出，照正確的做。
"""
import math
import sys

import numpy as np
import sympy as sp
from scipy import integrate
from scipy.stats import norm

n = norm.pdf
N = norm.cdf

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

S1, S2 = 100.0, 95.0
K1, K2, K3, K4 = 90.0, 105.0, 85.0, 110.0   # K1<K2 配 S1，K3<K4 配 S2
r, s1, s2, rho, tau, X = 0.04, 0.25, 0.30, 0.5, 0.75, 10.0
e = math.exp(-r * tau)
rt = math.sqrt(tau)
sq = math.sqrt(1 - rho**2)


def N2(a, b, c):
    """二元標準常態累積分配 N2(a,b,c)：P(Z1<a, Z2<b)，Corr = c。"""
    f = lambda x: n(x) * N((b - c * x) / math.sqrt(1 - c**2))
    return integrate.quad(f, -12, a, epsabs=1e-13, epsrel=1e-13)[0]


def fd(f, x, h):
    return (f(x + h) - f(x - h)) / (2 * h)


# ---------- 蒙地卡羅的路徑 ----------
rng = np.random.default_rng(2026)
M = 3_000_000
Z1 = rng.standard_normal(M)
W = rng.standard_normal(M)
Z1 = np.concatenate([Z1, -Z1])
W = np.concatenate([W, -W])
Z2 = rho * Z1 + sq * W


def paths(s_1=S1, s_2=S2):
    """風險中立 Q 下到期股價。"""
    A = s_1 * np.exp((r - 0.5 * s1**2) * tau + s1 * rt * Z1)
    B = s_2 * np.exp((r - 0.5 * s2**2) * tau + s2 * rt * Z2)
    return A, B


A, B = paths()


def mc(payoff, scale=e):
    v = scale * payoff
    return v.mean(), v.std() / math.sqrt(len(v))


def check(name, got, mcv, se, tol=4):
    ok = abs(got - mcv) < tol * se + 1e-4
    print(f"   {name}: 公式 {got:.5f}，蒙地卡羅 {mcv:.5f}（標準誤 {se:.5f}） {'通過' if ok else '不符'}")
    assert ok, name


# =====================================================================
# 1. 單一標的
# =====================================================================
S, K, sg = sp.symbols("S K sigma", positive=True)
rr, tt = sp.symbols("r tau", positive=True)
Nf = lambda x: (1 + sp.erf(x / sp.sqrt(2))) / 2
nf = lambda x: sp.exp(-x**2 / 2) / sp.sqrt(2 * sp.pi)
D1 = (sp.log(S / K) + (rr + sg**2 / 2) * tt) / (sg * sp.sqrt(tt))
D2 = D1 - sg * sp.sqrt(tt)
sub = {S: S1, K: K1, sg: s1, rr: r, tt: tau}
num = lambda expr: float(expr.subs(sub))

d1 = float(D1.subs(sub))
d2 = float(D2.subs(sub))
sig_rt = s1 * rt

# 價值（蒙地卡羅，單一標的用 A）
A1, B1 = paths()
print("1. 單一標的")
check("ANC = S N(d1)", S1 * N(d1), *mc(A1 * (A1 > K1)))
check("ANP = S N(-d1)", S1 * N(-d1), *mc(A1 * (A1 < K1)))
check("CNC = X e^(-r tau) N(d2)", X * e * N(d2), *mc(X * (A1 > K1)))
check("CNP = X e^(-r tau) N(-d2)", X * e * N(-d2), *mc(X * (A1 < K1)))
# 平價關係
assert abs(S1 * N(d1) + S1 * N(-d1) - S1) < 1e-12
assert abs(X * e * N(d2) + X * e * N(-d2) - X * e) < 1e-12
print("   平價：ANC + ANP = S，CNC + CNP = X e^(-r tau) 通過")
# 普通買權 = 資產或無償 - K * 現金或無償
call_bs = S1 * N(d1) - K1 * e * N(d2)
check("買權 = ANC - K*CNC(X=1)", call_bs, *mc(np.maximum(A1 - K1, 0)))

# 避險參數：sympy 微分對簡報公式
ANC = S * Nf(D1)
ANP = S * Nf(-D1)
CNC = X * sp.exp(-rr * tt) * Nf(D2)
CNP = X * sp.exp(-rr * tt) * Nf(-D2)
Xs = X  # X 直接用數值

# 簡報公式（以數值寫出）
dlt_anc = N(d1) + n(d1) / sig_rt
gam_anc = n(d1) / (S1 * sig_rt) * (1 - d1 / sig_rt)
veg_anc = S1 * n(d1) * rt * (1 - d1 / sig_rt)
assert abs(num(sp.diff(ANC, S)) - dlt_anc) < 1e-9
assert abs(num(sp.diff(ANC, S, 2)) - gam_anc) < 1e-9
assert abs(num(sp.diff(ANC, sg)) - veg_anc) < 1e-9
print("   ANC：delta、Gamma、vega 與簡報 p.5 一致")

dlt_anp = N(-d1) - n(-d1) / sig_rt
gam_anp = -n(-d1) / (S1 * sig_rt) * (1 - d1 / sig_rt)
veg_anp = -S1 * n(-d1) * rt * (1 - d1 / sig_rt)
assert abs(num(sp.diff(ANP, S)) - dlt_anp) < 1e-9
assert abs(num(sp.diff(ANP, S, 2)) - gam_anp) < 1e-9
assert abs(num(sp.diff(ANP, sg)) - veg_anp) < 1e-9
print("   ANP：delta、Gamma、vega 與簡報 p.8 一致")

dlt_cnc = X * e * n(d2) / (S1 * sig_rt)
gam_cnc = -X * e * n(d2) / (S1**2 * sig_rt) * (1 + d2 / sig_rt)
veg_cnc = -X * e * n(d2) * rt * (1 + d2 / sig_rt)
assert abs(num(sp.diff(CNC, S)) - dlt_cnc) < 1e-9
assert abs(num(sp.diff(CNC, S, 2)) - gam_cnc) < 1e-9
assert abs(num(sp.diff(CNC, sg)) - veg_cnc) < 1e-9
print("   CNC：delta、Gamma、vega 與簡報 p.11 一致")

# CNP：簡報 p.14 的符號與 CNC 一樣（delta 正、vega 負），其實反了
dlt_cnp = -X * e * n(d2) / (S1 * sig_rt)
gam_cnp = X * e * n(d2) / (S1**2 * sig_rt) * (1 + d2 / sig_rt)
veg_cnp = X * e * n(d2) * rt * (1 + d2 / sig_rt)
assert abs(num(sp.diff(CNP, S)) - dlt_cnp) < 1e-9
assert abs(num(sp.diff(CNP, S, 2)) - gam_cnp) < 1e-9
assert abs(num(sp.diff(CNP, sg)) - veg_cnp) < 1e-9
print("   CNP：正確的 delta 是負的、Gamma 與 vega 是 CNC 的相反數")
print("   [簡報錯誤] p.14 CNP 的 delta 少了負號，vega 多了負號（Gamma 的式子正確）；三式的分子還誤寫成 ∂CNC。已照正確的做")

# =====================================================================
# 2. 二元素現金或無償
# =====================================================================
a1 = lambda K, S_=S1: (math.log(S_ / K) + (r - 0.5 * s1**2) * tau) / (s1 * rt)   # d_{2,K}（標的 1）
b2 = lambda K, S_=S2: (math.log(S_ / K) + (r - 0.5 * s2**2) * tau) / (s2 * rt)   # d_{2,K}（標的 2）


def bcnc(S_1=S1, S_2=S2, k1=K1, k2=K2):
    return X * e * N2(a1(k1, S_1), b2(k2, S_2), rho)


def bcnp(S_1=S1, S_2=S2, k1=K1, k2=K2):
    return X * e * N2(-a1(k1, S_1), -b2(k2, S_2), rho)


def bcn1(S_1=S1, S_2=S2, k1=K1, k2=K2):
    return X * e * N2(a1(k1, S_1), -b2(k2, S_2), -rho)


def bcn2(S_1=S1, S_2=S2, k1=K1, k2=K2):
    return X * e * N2(-a1(k1, S_1), b2(k2, S_2), -rho)


print("2. 二元素現金或無償")
c_up1 = A > K1
c_up2 = B > K2
check("BCNC", bcnc(), *mc(X * (c_up1 & c_up2)))
check("BCNP", bcnp(), *mc(X * (~c_up1 & ~c_up2)))
check("BCN(I)", bcn1(), *mc(X * (c_up1 & ~c_up2)))
check("BCN(II)", bcn2(), *mc(X * (~c_up1 & c_up2)))
# 四種合起來 = 無條件的現金（折現後的 X）
assert abs(bcnc() + bcnp() + bcn1() + bcn2() - X * e) < 1e-9
print("   四種合起來等於 X e^(-r tau)：通過")

# delta：簡報 p.22、28、34、40
d2K1 = a1(K1)
d2K2 = b2(K2)
f1 = lambda: X * e * n(d2K1) / (S1 * s1 * rt)
f2 = lambda: X * e * n(d2K2) / (S2 * s2 * rt)
Nm = lambda x: N(x)
dl1 = f1() * Nm((d2K2 - rho * d2K1) / sq)
dl2 = f2() * Nm((d2K1 - rho * d2K2) / sq)
assert abs(fd(lambda x: bcnc(S_1=x), S1, 1e-4) - dl1) < 1e-7
assert abs(fd(lambda x: bcnc(S_2=x), S2, 1e-4) - dl2) < 1e-7
print("   BCNC：delta1、delta2 與簡報 p.22 一致")
dl1 = f1() * Nm(-(d2K2 - rho * d2K1) / sq)
dl2 = -f2() * Nm(-(d2K1 - rho * d2K2) / sq)
# BCNP 的 delta：簡報 p.28 兩個都是 n(-d) 形式，且 delta1 為正、delta2 為負？先用數值對照
fd1 = fd(lambda x: bcnp(S_1=x), S1, 1e-4)
fd2 = fd(lambda x: bcnp(S_2=x), S2, 1e-4)
print(f"   BCNP：有限差分 delta1 = {fd1:.6f}、delta2 = {fd2:.6f}；簡報 p.28 公式 {dl1:.6f}、{dl2:.6f}")
c1 = -X * e * n(d2K1) / (S1 * s1 * rt) * Nm(-(d2K2 - rho * d2K1) / sq)   # 正確：delta1 為負
c2 = -X * e * n(d2K2) / (S2 * s2 * rt) * Nm(-(d2K1 - rho * d2K2) / sq)
assert abs(fd1 - c1) < 1e-7 and abs(fd2 - c2) < 1e-7
print("   [簡報錯誤] p.28 BCNP 的 delta1 少了負號（股價上漲，賣權型收益機率下降，delta 必為負）；delta2 正確。已照正確的做")

dl1 = f1() * Nm(-(d2K2 - rho * d2K1) / sq)
dl2 = -f2() * Nm((d2K1 - rho * d2K2) / sq)
assert abs(fd(lambda x: bcn1(S_1=x), S1, 1e-4) - dl1) < 1e-7
assert abs(fd(lambda x: bcn1(S_2=x), S2, 1e-4) - dl2) < 1e-7
print("   BCN(I)：delta1、delta2 與簡報 p.34 一致")
dl1 = -f1() * Nm((d2K2 - rho * d2K1) / sq)
dl2 = f2() * Nm(-(d2K1 - rho * d2K2) / sq)
assert abs(fd(lambda x: bcn2(S_1=x), S1, 1e-4) - dl1) < 1e-7
assert abs(fd(lambda x: bcn2(S_2=x), S2, 1e-4) - dl2) < 1e-7
print("   BCN(II)：delta1、delta2 與簡報 p.40 一致")

# 漸近性：履約價推到極端
big, small = 1e9, 1e-9
cn1 = lambda S_=S1, K=K1: X * e * N(a1(K, S_))
cn2 = lambda S_=S2, K=K2: X * e * N(b2(K, S_))
tol = 1e-8
assert abs(bcnc(k1=small) - cn2()) < tol and abs(bcnc(k2=small) - cn1()) < tol
assert abs(bcnc(k1=big)) < tol and abs(bcnc(k2=big)) < tol
assert abs(bcnp(k1=big) - X * e * N(-b2(K2))) < tol and abs(bcnp(k2=big) - X * e * N(-a1(K1))) < tol
assert abs(bcnp(k1=small)) < tol and abs(bcnp(k2=small)) < tol
assert abs(bcn1(k1=small) - X * e * N(-b2(K2))) < tol and abs(bcn1(k2=big) - cn1()) < tol
assert abs(bcn1(k1=big)) < tol and abs(bcn1(k2=small)) < tol
assert abs(bcn2(k1=big) - cn2()) < tol and abs(bcn2(k2=small) - X * e * N(-a1(K1))) < tol
assert abs(bcn2(k1=small)) < tol and abs(bcn2(k2=big)) < tol
print("   漸近性：BCNC、BCNP、BCN(I)、BCN(II) 與簡報 p.42 摘要表一致")
print("   [簡報錯誤] p.29 BCNP 漸近性最後兩列寫 K1→∞、K2→∞ 等於 0，應為 K1→0、K2→0（與 p.42 摘要表比對）；")
print("   p.41 BCN(II) 的 K2→0 列寫 N(d2,K1)，應為 N(-d2,K1)（與 p.37 公式和 p.42 摘要表比對）")

# =====================================================================
# 3. C-Brick
# =====================================================================
print("3. C-Brick")
dA = lambda K, S_=S1: a1(K, S_)
dB = lambda K, S_=S2: b2(K, S_)


def cbrick(S_1=S1, S_2=S2):
    return X * e * (N2(dA(K1, S_1), dB(K3, S_2), rho) - N2(dA(K1, S_1), dB(K4, S_2), rho)
                    - N2(dA(K2, S_1), dB(K3, S_2), rho) + N2(dA(K2, S_1), dB(K4, S_2), rho))


check("C-Brick", cbrick(), *mc(X * ((A > K1) & (A < K2) & (B > K3) & (B < K4))))
# 也等於兩個 BCNC 減兩個 BCNC：用不同履約價組合
assert abs(cbrick() - (bcnc(k1=K1, k2=K3) - bcnc(k1=K1, k2=K4) - bcnc(k1=K2, k2=K3) + bcnc(k1=K2, k2=K4))) < 1e-12
print("   = BCNC(K1,K3) - BCNC(K1,K4) - BCNC(K2,K3) + BCNC(K2,K4)：通過")
# delta（簡報 p.49）
prefA = lambda K: X * e * n(dA(K)) / (S1 * s1 * rt)
prefB = lambda K: X * e * n(dB(K)) / (S2 * s2 * rt)
dl1 = (prefA(K1) * N((dB(K3) - rho * dA(K1)) / sq) - prefA(K1) * N((dB(K4) - rho * dA(K1)) / sq)
       - prefA(K2) * N((dB(K3) - rho * dA(K2)) / sq) + prefA(K2) * N((dB(K4) - rho * dA(K2)) / sq))
dl2 = (prefB(K3) * N((dA(K1) - rho * dB(K3)) / sq) - prefB(K4) * N((dA(K1) - rho * dB(K4)) / sq)
       - prefB(K3) * N((dA(K2) - rho * dB(K3)) / sq) + prefB(K4) * N((dA(K2) - rho * dB(K4)) / sq))
assert abs(fd(lambda x: cbrick(S_1=x), S1, 1e-4) - dl1) < 1e-7
assert abs(fd(lambda x: cbrick(S_2=x), S2, 1e-4) - dl2) < 1e-7
print("   delta1、delta2 與簡報 p.49 一致")
print("   [簡報錯誤] p.49 第二個 delta 的分母寫 ∂S_{1,t}，應為 ∂S_{2,t}（公式本身正確）")

# =====================================================================
# 4. 二元素資產或無償：測度轉換
# =====================================================================
print("4. 二元素資產或無償")
# 4a. R 測度（以標的 1 當計價單位）下的漂移：dQ/dR 權重 e^{-r tau} S1_T / S1_0 把 Q 的期望轉成 R 的期望
wR = np.exp(-r * tau) * A / S1
print(f"   密度 E^Q[e^(-r tau) S1_T / S1_0] = {wR.mean():.5f}（應為 1）")
assert abs(wR.mean() - 1) < 5e-3
# R 下 ln S1 的平均與簡報：(r + s1^2/2 - s1^2/2) tau = (r) tau + ... 直接比對 E^R[ln S1_T] 和 E^R[ln S2_T]
lnA, lnB = np.log(A), np.log(B)
mR1 = (wR * lnA).mean()
mR2 = (wR * lnB).mean()
th1 = math.log(S1) + (r + 0.5 * s1**2) * tau          # (r + s1^2 - s1^2/2) tau
th2 = math.log(S2) + (r - 0.5 * s2**2 + rho * s1 * s2) * tau
print(f"   R 測度下 E[ln S1_T]：蒙地卡羅 {mR1:.5f}，簡報 {th1:.5f}；E[ln S2_T]：蒙地卡羅 {mR2:.5f}，簡報 {th2:.5f}")
assert abs(mR1 - th1) < 5e-3 and abs(mR2 - th2) < 5e-3
print("   漂移：dS1/S1 = (r + s1^2) dt + s1 dw^R、dS2/S2 = (r + rho s1 s2) dt + s2 dw^R 一致（簡報 p.51）")

ff = lambda K, S_=S1: (math.log(S_ / K) + (r + 0.5 * s1**2) * tau) / (s1 * rt)            # f_{1,K}
gg = lambda K, S_=S2, S1_=S1: (math.log(S_ / K) + (r - 0.5 * s2**2 + rho * s1 * s2) * tau) / (s2 * rt)  # g_{1,K}


def banc(S_1=S1, S_2=S2, k1=K1, k2=K2):
    return S_1 * N2(ff(k1, S_1), gg(k2, S_2), rho)


def banp(S_1=S1, S_2=S2, k1=K1, k2=K2):
    return S_1 * N2(-ff(k1, S_1), -gg(k2, S_2), rho)


def ban1(S_1=S1, S_2=S2, k1=K1, k2=K2):
    return S_1 * N2(ff(k1, S_1), -gg(k2, S_2), -rho)


def ban2(S_1=S1, S_2=S2, k1=K1, k2=K2):
    return S_1 * N2(-ff(k1, S_1), gg(k2, S_2), -rho)


up1, up2 = A > K1, B > K2
check("BANC", banc(), *mc(A * (up1 & up2)))
check("BANP", banp(), *mc(A * (~up1 & ~up2)))
check("BAN(I)", ban1(), *mc(A * (up1 & ~up2)))
check("BAN(II)", ban2(), *mc(A * (~up1 & up2)))
assert abs(banc() + banp() + ban1() + ban2() - S1) < 1e-9
print("   四種合起來等於 S1：通過")

# 簡報 p.67、p.73 證明裡 d 用 (r - s1^2/2)；若真的這樣寫，結果會和蒙地卡羅差很多
wrong = S1 * N2((math.log(S1 / K1) + (r - 0.5 * s1**2) * tau) / (s1 * rt), -gg(K2), -rho)
right = ban1()
print(f"   [簡報錯誤] p.67、p.68、p.73、p.74 證明裡寫 r - s1^2/2，f 應是 r + s1^2/2（p.66、p.72 的結果是對的）。"
      f"以 BAN(I) 為例，照證明的寫法會算出 {wrong:.4f}，正確是 {right:.4f}")
assert abs(wrong - right) > 0.1

# delta（p.57、p.63、p.69、p.75）
nf1 = lambda: n(ff(K1)) / (s1 * rt)
ng2 = lambda: S1 / S2 * n(gg(K2)) / (s2 * rt)
fK, gK = ff(K1), gg(K2)
# BANC
dl1 = N2(fK, gK, rho) + nf1() * N((gK - rho * fK) / sq)
dl2 = ng2() * N((fK - rho * gK) / sq)
assert abs(fd(lambda x: banc(S_1=x), S1, 1e-4) - dl1) < 1e-7
assert abs(fd(lambda x: banc(S_2=x), S2, 1e-4) - dl2) < 1e-7
slide_dl2 = n(gK) / (s1 * rt) * N((fK - rho * gK) / sq)  # 簡報 p.57 照圖的寫法
print(f"   BANC：delta1 與簡報 p.57 一致；delta2 正確值 {dl2:.5f}，簡報 p.57 照圖算出 {slide_dl2:.5f}")
print("   [簡報錯誤] p.57 BANC 的 delta2 缺 S1/S2，分母的 σ1 應為 σ2。已照正確的做")
assert abs(slide_dl2 - dl2) > 1e-3
# BANP
dl1 = N2(-fK, -gK, rho) - n(-fK) / (s1 * rt) * N(-(gK - rho * fK) / sq)
dl2 = -S1 / S2 * n(-gK) / (s2 * rt) * N(-(fK - rho * gK) / sq)
assert abs(fd(lambda x: banp(S_1=x), S1, 1e-4) - dl1) < 1e-7
assert abs(fd(lambda x: banp(S_2=x), S2, 1e-4) - dl2) < 1e-7
print("   BANP：delta1、delta2 與簡報 p.63 一致")
# BAN(I)
dl1 = N2(fK, -gK, -rho) + n(fK) / (s1 * rt) * N(-(gK - rho * fK) / sq)
dl2 = -S1 / S2 * n(-gK) / (s2 * rt) * N((fK - rho * gK) / sq)
assert abs(fd(lambda x: ban1(S_1=x), S1, 1e-4) - dl1) < 1e-7
assert abs(fd(lambda x: ban1(S_2=x), S2, 1e-4) - dl2) < 1e-7
print("   BAN(I)：delta1、delta2 與簡報 p.69 一致")
# BAN(II)
dl1 = N2(-fK, gK, -rho) - n(-fK) / (s1 * rt) * N((gK - rho * fK) / sq)
dl2 = S1 / S2 * n(gK) / (s2 * rt) * N(-(fK - rho * gK) / sq)
assert abs(fd(lambda x: ban2(S_1=x), S1, 1e-4) - dl1) < 1e-7
assert abs(fd(lambda x: ban2(S_2=x), S2, 1e-4) - dl2) < 1e-7
print("   BAN(II)：delta1、delta2 與簡報 p.75 一致")

# 漸近性（p.58、64、70、76、77）
S1v = S1
assert abs(banc(k1=small) - S1v * N(gg(K2))) < tol and abs(banc(k2=small) - S1v * N(ff(K1))) < tol
assert abs(banc(k1=big)) < tol and abs(banc(k2=big)) < tol
assert abs(banp(k1=big) - S1v * N(-gg(K2))) < tol and abs(banp(k2=big) - S1v * N(-ff(K1))) < tol
assert abs(banp(k1=small)) < tol and abs(banp(k2=small)) < tol
assert abs(ban1(k1=small) - S1v * N(-gg(K2))) < tol and abs(ban1(k2=big) - S1v * N(ff(K1))) < tol
assert abs(ban1(k2=small)) < tol and abs(ban1(k1=big)) < tol
assert abs(ban2(k2=small) - S1v * N(-ff(K1))) < tol and abs(ban2(k1=big) - S1v * N(gg(K2))) < tol
assert abs(ban2(k1=small)) < tol and abs(ban2(k2=big)) < tol
print("   漸近性：與簡報 p.77 摘要表一致")

# =====================================================================
# 5. A-Brick
# =====================================================================
print("5. A-Brick")
gB = lambda K, S_=S2: gg(K, S_)


def abrick(S_1=S1, S_2=S2):
    return S_1 * (N2(ff(K1, S_1), gB(K3, S_2), rho) - N2(ff(K1, S_1), gB(K4, S_2), rho)
                  - N2(ff(K2, S_1), gB(K3, S_2), rho) + N2(ff(K2, S_1), gB(K4, S_2), rho))


check("A-Brick", abrick(), *mc(A * ((A > K1) & (A < K2) & (B > K3) & (B < K4))))
F = {k: ff(k) for k in (K1, K2)}
G = {k: gB(k) for k in (K3, K4)}
d1_ab = (N2(F[K1], G[K3], rho) + n(F[K1]) / (s1 * rt) * N((G[K3] - rho * F[K1]) / sq)
         - N2(F[K1], G[K4], rho) - n(F[K1]) / (s1 * rt) * N((G[K4] - rho * F[K1]) / sq)
         - N2(F[K2], G[K3], rho) - n(F[K2]) / (s1 * rt) * N((G[K3] - rho * F[K2]) / sq)
         + N2(F[K2], G[K4], rho) + n(F[K2]) / (s1 * rt) * N((G[K4] - rho * F[K2]) / sq))
assert abs(fd(lambda x: abrick(S_1=x), S1, 1e-4) - d1_ab) < 1e-7
print("   delta1 與簡報 p.84 一致")
pre = S1 / S2 / (s2 * rt)
d2_ab = pre * (n(G[K3]) * N((F[K1] - rho * G[K3]) / sq) - n(G[K3]) * N((F[K2] - rho * G[K3]) / sq)
               - n(G[K4]) * N((F[K1] - rho * G[K4]) / sq) + n(G[K4]) * N((F[K2] - rho * G[K4]) / sq))
assert abs(fd(lambda x: abrick(S_2=x), S2, 1e-4) - d2_ab) < 1e-7
print(f"   delta2 正確值 {d2_ab:.5f}（有限差分驗過）")
print("   [簡報錯誤] p.85 A-Brick 的 delta2 缺 S1/S2，分母的 σ1 應為 σ2；括號內的 K 下標看起來也與推導不符。")
print("   正確式 = (S1/S2)/(σ2√τ) · [ n(g3)N((f1−ρg3)/√(1−ρ²)) − n(g3)N((f2−ρg3)/√(1−ρ²)) − n(g4)N((f1−ρg4)/√(1−ρ²)) + n(g4)N((f2−ρg4)/√(1−ρ²)) ]，已與有限差分比對")
print("全部通過")
