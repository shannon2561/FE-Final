"""ch10 課程講解的驗算（簡報 p.3–p.34，無習題）。
sympy：σ² = σ1²+σ2²-2ρσ1σ2、S1/S2 的 Itô 展開、p.10–14 證明裡搬到常數的那一步、Euler 齊次。
蒙地卡羅：互換選擇權對公式（無股息、有股息、S2=K e^{-rτ} 變成 BS、S2=K P(t,T) 用 Ho-Lee 利率）、
          兩個分項 S1 N(d1)、S2 N(d2)、買賣權平價、delta。
簡報有誤的地方在檔尾列出。
"""
import math
import sys

sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import sympy as sp
from scipy.stats import norm

N = norm.cdf

# ======================= sympy =======================
s1, s2, rho, tau = sp.symbols("sigma1 sigma2 rho tau", positive=True)
L = sp.Symbol("L")  # ln(S1/S2)

# (1) σ² = Var(σ1 dW1 - σ2 dW2) / dt，W2 = ρ W1 + sqrt(1-ρ²) W⊥
sig2 = sp.expand((s1 - rho * s2) ** 2 + s2**2 * (1 - rho**2))
assert sp.simplify(sig2 - (s1**2 + s2**2 - 2 * rho * s1 * s2)) == 0
print("1. σ² = σ1²+σ2²-2ρσ1σ2 通過（p.8）")

# (2) p.10–12：條件 ln(S1/S2) - ½(σ1²-σ2²)τ + (σ1-ρσ2)(B1 + σ1 τ) - σ2√(1-ρ²) B2 > 0 的常數項
const_R1 = L - sp.Rational(1, 2) * (s1**2 - s2**2) * tau + (s1 - rho * s2) * s1 * tau
assert sp.simplify(const_R1 - (L + sp.Rational(1, 2) * (s1**2 + s2**2 - 2 * rho * s1 * s2) * tau)) == 0
# p.13–14：換成 R2，B1 位移 ρσ2 τ，B2 位移 σ2√(1-ρ²) τ
const_R2 = (L - sp.Rational(1, 2) * (s1**2 - s2**2) * tau + (s1 - rho * s2) * rho * s2 * tau
            - s2 * sp.sqrt(1 - rho**2) * s2 * sp.sqrt(1 - rho**2) * tau)
assert sp.simplify(const_R2 - (L - sp.Rational(1, 2) * (s1**2 + s2**2 - 2 * rho * s1 * s2) * tau)) == 0
print("2. p.10–14 搬到常數的結果：R1 得 ln+½σ²τ，R2 得 ln-½σ²τ 通過")

# (3) p.16：Itô，f = S1/S2，dS_i = μ_i S_i dt + σ_i S_i dW_i，dW1 dW2 = ρ dt
S1, S2, m1, m2 = sp.symbols("S1 S2 mu1 mu2", positive=True)
f = S1 / S2
drift = (sp.diff(f, S1) * m1 * S1 + sp.diff(f, S2) * m2 * S2
         + sp.Rational(1, 2) * sp.diff(f, S1, 2) * s1**2 * S1**2
         + sp.Rational(1, 2) * sp.diff(f, S2, 2) * s2**2 * S2**2
         + sp.diff(f, S1, S2) * rho * s1 * s2 * S1 * S2)
assert sp.simplify(drift - f * (m1 - m2 - rho * s1 * s2 + s2**2)) == 0
print("3. d(S1/S2) 的漂移 = (S1/S2)(μ1-μ2-ρσ1σ2+σ2²) 通過（p.16）")

# (4) Euler：w = S1 N(d1) - S2 N(d2) 一階齊次，且 ∂w/∂S1 = N(d1)，∂w/∂S2 = -N(d2)
Sa, Sb, sg, tt, lam = sp.symbols("Sa Sb sigma tau lam", positive=True)
d1s = (sp.log(Sa / Sb) + sg**2 * tt / 2) / (sg * sp.sqrt(tt))
d2s = d1s - sg * sp.sqrt(tt)
Phi = lambda x: (1 + sp.erf(x / sp.sqrt(2))) / 2
w = Sa * Phi(d1s) - Sb * Phi(d2s)
assert sp.simplify(w.subs({Sa: lam * Sa, Sb: lam * Sb}, simultaneous=True) - lam * w) == 0
dw1 = sp.diff(w, Sa)
dw2 = sp.diff(w, Sb)
vals = {Sa: 105.0, Sb: 98.0, sg: 0.3, tt: 0.8}
assert abs(float(dw1.subs(vals)) - float(Phi(d1s).subs(vals))) < 1e-12
assert abs(float(dw2.subs(vals)) + float(Phi(d2s).subs(vals))) < 1e-12
assert abs(float((Sa * dw1 + Sb * dw2 - w).subs(vals))) < 1e-12
print("4. w 一階齊次、Euler 定理、∂w/∂S1 = N(d1)、∂w/∂S2 = -N(d2) 通過（p.5–6、p.19）")

# (5) 買賣權平價：N(x)+N(-x)=1
assert sp.simplify(Phi(d1s) + Phi(-d1s) - 1) == 0
print("5. N(d)+N(-d)=1，因此 w_c - w_p = S1 - S2 通過（p.34）")

# ======================= 蒙地卡羅 =======================
rng = np.random.default_rng(10)
n = 4_000_000


def corr_normals(rho_, size, rng):
    z1 = rng.standard_normal(size)
    z2 = rho_ * z1 + math.sqrt(1 - rho_**2) * rng.standard_normal(size)
    return np.concatenate([z1, -z1]), np.concatenate([z2, -z2])  # 對偶變數


def exch(S1_, S2_, s1_, s2_, rho_, tau_, q1=0.0, q2=0.0):
    sg_ = math.sqrt(s1_**2 + s2_**2 - 2 * rho_ * s1_ * s2_)
    F1, F2 = S1_ * math.exp(-q1 * tau_), S2_ * math.exp(-q2 * tau_)
    d1_ = (math.log(F1 / F2) + 0.5 * sg_**2 * tau_) / (sg_ * math.sqrt(tau_))
    d2_ = d1_ - sg_ * math.sqrt(tau_)
    return F1 * N(d1_) - F2 * N(d2_), d1_, d2_


def check(name, mc, se, ref):
    print(f"  {name}: MC {mc:.4f}（標準誤 {se:.4f}），公式 {ref:.4f}")
    assert abs(mc - ref) < 4 * se + 1e-4, name


S10, S20, sa, sb, rh, r, T = 105.0, 98.0, 0.30, 0.20, 0.35, 0.04, 0.8
z1, z2 = corr_normals(rh, n, rng)
ST1 = S10 * np.exp((r - 0.5 * sa**2) * T + sa * math.sqrt(T) * z1)
ST2 = S20 * np.exp((r - 0.5 * sb**2) * T + sb * math.sqrt(T) * z2)
disc = math.exp(-r * T)
pay = disc * np.maximum(ST1 - ST2, 0)
w_f, d1_, d2_ = exch(S10, S20, sa, sb, rh, T)
print("6. 無股息互換選擇權（p.8）")
check("價值", pay.mean(), pay.std() / math.sqrt(len(pay)), w_f)
leg1 = disc * ST1 * (ST1 > ST2)
leg2 = disc * ST2 * (ST1 > ST2)
check("S1 N(d1) 分項（p.10–12）", leg1.mean(), leg1.std() / math.sqrt(len(leg1)), S10 * N(d1_))
check("S2 N(d2) 分項（p.13–14）", leg2.mean(), leg2.std() / math.sqrt(len(leg2)), S20 * N(d2_))
# 以 S2 計價：w/S2 = E^{Q_S}[(S1/S2 - 1)^+]，Q_S 下 S1/S2 是 martingale、波動 δ（p.15–18）
dl = math.sqrt(sa**2 + sb**2 - 2 * rh * sa * sb)
X0 = S10 / S20
zz = rng.standard_normal(n)
zz = np.concatenate([zz, -zz])
XT = X0 * np.exp(-0.5 * dl**2 * T + dl * math.sqrt(T) * zz)
pay2 = S20 * np.maximum(XT - 1, 0)
check("S2 計價 (S1/S2 martingale)", pay2.mean(), pay2.std() / math.sqrt(len(pay2)), w_f)
assert abs(XT.mean() - X0) < 0.01
# delta：有限差分
h = 1e-3
dS1 = (exch(S10 + h, S20, sa, sb, rh, T)[0] - exch(S10 - h, S20, sa, sb, rh, T)[0]) / (2 * h)
dS2 = (exch(S10, S20 + h, sa, sb, rh, T)[0] - exch(S10, S20 - h, sa, sb, rh, T)[0]) / (2 * h)
assert abs(dS1 - N(d1_)) < 1e-6 and abs(dS2 + N(d2_)) < 1e-6
print(f"  避險組合：買 N(d1)={N(d1_):.4f} 單位 S1，賣 N(d2)={N(d2_):.4f} 單位 S2（有限差分確認）")

# 有股息（p.20–22）
q1, q2 = 0.02, 0.05
ST1 = S10 * np.exp((r - q1 - 0.5 * sa**2) * T + sa * math.sqrt(T) * z1)
ST2 = S20 * np.exp((r - q2 - 0.5 * sb**2) * T + sb * math.sqrt(T) * z2)
pay = disc * np.maximum(ST1 - ST2, 0)
wc, _, _ = exch(S10, S20, sa, sb, rh, T, q1, q2)
print("7. 有股息")
check("w_c", pay.mean(), pay.std() / math.sqrt(len(pay)), wc)
wp = disc * np.maximum(ST2 - ST1, 0)
wp_f = exch(S20, S10, sb, sa, rh, T, q2, q1)[0]  # 賣權 = 以 S2 為標的、S1 為履約價的買權
check("w_p（以 S2、S1 對調的買權）", wp.mean(), wp.std() / math.sqrt(len(wp)), wp_f)
# 買賣權平價（有股息版）：w_c - w_p = S1 e^{-q1τ} - S2 e^{-q2τ}
assert abs(wc - wp_f - (S10 * math.exp(-q1 * T) - S20 * math.exp(-q2 * T))) < 1e-10
print("  平價：w_c - w_p = S1 e^{-q1 τ} - S2 e^{-q2 τ} 通過（無股息時就是 p.34）")

# p.23：S2,T = K 且 S2,t = K e^{-rτ}：S2 是一個無風險資產，σ2=0
Kk = 100.0
wf, _, _ = exch(S10, Kk * math.exp(-r * T), sa, 0.0, 0.0, T)
ST1 = S10 * np.exp((r - 0.5 * sa**2) * T + sa * math.sqrt(T) * z1)
pay = disc * np.maximum(ST1 - Kk, 0)
print("8. S2 = K e^{-rτ}（p.23）")
check("BS 買權", pay.mean(), pay.std() / math.sqrt(len(pay)), wf)
dbs = (math.log(S10 / Kk) + (r + 0.5 * sa**2) * T) / (sa * math.sqrt(T))
assert abs(wf - (S10 * N(dbs) - Kk * math.exp(-r * T) * N(dbs - sa * math.sqrt(T)))) < 1e-10

# p.24–27：S2,t = K P(t,T)，Ho-Lee 利率 dr = θ(t)dt + s dW_r，利率與股價相關 ρ
# 債券波動 σ_P(u) = s (T-u)，P(T,T)=1。ln(S1/P) 的總變異數 v² = σ1²T + s²T³/3 + ρσ1 s T²
# 簡報的 σ²(T-t) 在這裡要讀成這個總變異數（簡報把 σp 當常數，P(T,T)=1 其實不容許）
print("9. S2 = K P(t,T)，Ho-Lee 隨機利率（p.24–27）")
r0_, s_r, rho_r, sa2 = 0.04, 0.012, -0.3, 0.25
T2 = 1.0
m = 400
dt = T2 / m
n2 = 200_000
rng2 = np.random.default_rng(11)
# 用 r(u) = r0 + s W_r(u)（θ=0，此時 P(0,T) = exp(-r0 T + s²T³/6) 由模型決定）
tgrid = np.arange(m) * dt
Wr = np.zeros(n2)
W1 = np.zeros(n2)
int_r = np.zeros(n2)
for k in range(m):
    int_r += (r0_ + s_r * Wr) * dt
    dwr = rng2.standard_normal(n2) * math.sqrt(dt)
    dw1 = rho_r * dwr + math.sqrt(1 - rho_r**2) * rng2.standard_normal(n2) * math.sqrt(dt)
    Wr += dwr
    W1 += dw1
# 在 Q 下 S1 的對數：ln S1_T = ln S1_0 + ∫r du - ½σ²T + σ W1_T
S1_0, KK = 100.0, 100.0
S1T = S1_0 * np.exp(int_r - 0.5 * sa2**2 * T2 + sa2 * W1)
disc_stoch = np.exp(-int_r)
pay = disc_stoch * np.maximum(S1T - KK, 0)
P0T = disc_stoch.mean()
P_formula = math.exp(-r0_ * T2 + s_r**2 * T2**3 / 6)
assert abs(P0T - P_formula) < 4 * disc_stoch.std() / math.sqrt(n2) + 2e-4
v2 = sa2**2 * T2 + s_r**2 * T2**3 / 3 + rho_r * sa2 * s_r * T2**2
d1p = (math.log(S1_0 / (KK * P_formula)) + 0.5 * v2) / math.sqrt(v2)
wform = S1_0 * N(d1p) - KK * P_formula * N(d1p - math.sqrt(v2))
check("買權 S1 N(d1) - K P N(d2)", pay.mean(), pay.std() / math.sqrt(n2), wform)

print("\n全部通過。")
print("""
簡報有誤處：
  p.12  最後一式分母寫 σ1²-σ2²-2ρσ1σ2，應為 σ1²+σ2²-2ρσ1σ2（上一行、p.14 都是正的）。
  p.19  文字「買進 N(d2) 單位 S1、出售 N(d1) 單位 S2」對調了，應為買進 N(d1) 單位 S1、出售 N(d2) 單位 S2（上面有限差分確認）。
  p.27  第二個 N 的括號裡寫 S2,t 和 σ2，是複製貼上沒改，應為 K·P(t,T) 和 σp（與 p.26 一致）。
  p.34  最後一行 w_c - S2 = w_p - S1 符號寫反，應為 w_c + S2 = w_p + S1（即 w_c - w_p = S1 - S2，上面 5. 和有股息平價已驗算）。
  p.24  σ_p 當常數，但 P(T,T)=1，債券波動必須隨剩餘期限縮小；這裡用 Ho-Lee 模型把 σ²(T-t) 讀成總變異數來驗證。
""")
