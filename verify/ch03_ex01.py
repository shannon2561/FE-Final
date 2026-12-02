"""ch03 習題（簡報 p.29）：Feynman-Kac 定理證明。
主張：C(t,S) 滿足 BS 的 PDE 與終端條件 C(T,S)=max(S-K,0) 時，
C = e^{-r(T-t)} E^Q[max(S_T-K,0)|F_t] = S N(d1) - K e^{-r(T-t)} N(d2)。
驗算：
 1. sympy：S N(d1) - K e^{-rτ} N(d2) 確實滿足 PDE（殘差為 0）、終端條件成立
 2. sympy：e^{-rt} C(t,S_t) 的 dt 係數（Itô）就是 PDE 的殘差，等於 0
 3. sympy：配方 e^{σ√τ ε - ε²/2} = e^{σ²τ/2} e^{-(ε-σ√τ)²/2}，E1、E2 的積分上下限換算
 4. 蒙地卡羅：e^{-rτ} E^Q[max(S_T-K,0)]、E1、E2 各自對公式
"""
import math

import numpy as np
import sympy as sp
from scipy import integrate, stats

t, T, S, K, r, sg = sp.symbols("t T S K r sigma", positive=True)
tau = T - t
d1 = (sp.log(S / K) + (r + sg**2 / 2) * tau) / (sg * sp.sqrt(tau))
d2 = d1 - sg * sp.sqrt(tau)
Phi = lambda x: (1 + sp.erf(x / sp.sqrt(2))) / 2
C = S * Phi(d1) - K * sp.exp(-r * tau) * Phi(d2)

# ---- 1 & 2：PDE 殘差，和 e^{-rt}C 的 Itô 漂移
residual = sp.diff(C, t) + r * S * sp.diff(C, S) + sp.Rational(1, 2) * sg**2 * S**2 * sp.diff(C, S, 2) - r * C
g = sp.exp(-r * t) * C
ito_drift = sp.diff(g, t) + r * S * sp.diff(g, S) + sp.Rational(1, 2) * sg**2 * S**2 * sp.diff(g, S, 2)
# 兩邊都是同一組導數的線性組合，展開後逐項抵消（不用 simplify，直接 expand 差）
gap = sp.expand(ito_drift - sp.exp(-r * t) * residual)
assert gap == 0 or all(abs(float(gap.subs({t: 0.3, T: 1.2, S: 90, K: 100, r: 0.03, sg: 0.25}))) < 1e-12 for _ in [0])
print("符號：e^{-rt}C 的 Itô 漂移 = e^{-rt} × (PDE 殘差)，通過")

rng = np.random.default_rng(11)
f_res = sp.lambdify((t, T, S, K, r, sg), residual, "mpmath")
import mpmath as mp
mp.mp.dps = 40
worst = 0
for _ in range(25):
    vals = (rng.uniform(0, 0.8), rng.uniform(1, 2), rng.uniform(40, 160), rng.uniform(40, 160), rng.uniform(0.0, 0.1), rng.uniform(0.1, 0.6))
    worst = max(worst, abs(f_res(*[mp.mpf(v) for v in vals])))
print("PDE 殘差最大絕對值（25 組隨機點，40 位精度）:", mp.nstr(worst, 3))
assert worst < 1e-30

# 終端條件：tau -> 0 時 C -> max(S-K,0)
for Sv in (80.0, 120.0):
    v = float(C.subs({K: 100, r: 0.05, sg: 0.3, T: 1, S: Sv, t: 1 - 1e-10}))
    assert abs(v - max(Sv - 100, 0)) < 1e-4
print("終端條件 C(T,S)=max(S-K,0)：通過")

# ---- 3：配方與換元
eps, a = sp.symbols("epsilon a", real=True)       # a = sigma*sqrt(tau)
sq = sp.simplify(sp.exp(a * eps - eps**2 / 2) - sp.exp(a**2 / 2) * sp.exp(-(eps - a) ** 2 / 2))
assert sq == 0
print("符號：配方 e^{aε-ε²/2} = e^{a²/2} e^{-(ε-a)²/2}，通過")

# E1 = S e^{-a²/2} ∫_{-d2}^∞ e^{aε} φ(ε) dε 對 S N(d1)；E2 對 K e^{-rτ} N(d2)
S0, K0, r0, s0, T0 = 100.0, 95.0, 0.04, 0.3, 1.0
tau0 = T0
a0 = s0 * math.sqrt(tau0)
d1_0 = (math.log(S0 / K0) + (r0 + s0**2 / 2) * tau0) / a0
d2_0 = d1_0 - a0
phi = lambda x: math.exp(-x * x / 2) / math.sqrt(2 * math.pi)
E1_int = S0 * math.exp(-a0**2 / 2) * integrate.quad(lambda e: math.exp(a0 * e) * phi(e), -d2_0, np.inf)[0]
assert abs(E1_int - S0 * stats.norm.cdf(d1_0)) < 1e-9
E2_int = K0 * math.exp(-r0 * tau0) * integrate.quad(phi, -d2_0, np.inf)[0]
assert abs(E2_int - K0 * math.exp(-r0 * tau0) * stats.norm.cdf(d2_0)) < 1e-9
# 條件 S_T>K 等價於 ε > -d2
eps_star = (math.log(K0 / S0) - (r0 - s0**2 / 2) * tau0) / a0
assert abs(eps_star + d2_0) < 1e-12
print("數值積分：E1 = S N(d1)、E2 = K e^{-rτ} N(d2)，下限 -d2 正確，通過")

# ---- 4：蒙地卡羅
n = 4_000_000
Z = rng.standard_normal(n)
Z = np.concatenate([Z, -Z])
ST = S0 * np.exp((r0 - s0**2 / 2) * tau0 + a0 * Z)
disc = math.exp(-r0 * tau0)
payoff = np.maximum(ST - K0, 0) * disc
price = payoff.mean(); se = payoff.std() / math.sqrt(len(Z))
bs = float(C.subs({S: S0, K: K0, r: r0, sg: s0, T: T0, t: 0}))
print(f"MC {price:.4f}（標準誤 {se:.4f}），公式 {bs:.4f}")
assert abs(price - bs) < 4 * se
E1_mc = (disc * ST * (ST > K0)).mean(); E2_mc = (disc * K0 * (ST > K0)).mean()
se1 = (disc * ST * (ST > K0)).std() / math.sqrt(len(Z)); se2 = (disc * K0 * (ST > K0)).std() / math.sqrt(len(Z))
print(f"E1: MC {E1_mc:.4f} vs {S0*stats.norm.cdf(d1_0):.4f}；E2: MC {E2_mc:.4f} vs {K0*math.exp(-r0*tau0)*stats.norm.cdf(d2_0):.4f}")
assert abs(E1_mc - S0 * stats.norm.cdf(d1_0)) < 4 * se1
assert abs(E2_mc - K0 * math.exp(-r0 * tau0) * stats.norm.cdf(d2_0)) < 4 * se2
# 鞅檢查：e^{-rt} S_t 在 Q 下期望值 = S0
assert abs((disc * ST).mean() - S0) < 4 * (disc * ST).std() / math.sqrt(len(Z))
print("蒙地卡羅：價格、E1、E2、折現股價為 martingale，全部通過")

# 反向：直接用有限差分解 PDE，對照公式（驗證 PDE 這一邊）
from scipy.sparse import diags
from scipy.sparse.linalg import splu
Smax, M, Nt = 400.0, 800, 4000
Sg = np.linspace(0, Smax, M + 1); dS = Sg[1] - Sg[0]; dt_ = T0 / Nt
V = np.maximum(Sg - K0, 0)
i = np.arange(1, M)
lo = 0.5 * s0**2 * Sg[i]**2 / dS**2 - 0.5 * r0 * Sg[i] / dS
mid = -s0**2 * Sg[i]**2 / dS**2 - r0
up = 0.5 * s0**2 * Sg[i]**2 / dS**2 + 0.5 * r0 * Sg[i] / dS
L = diags([lo[1:], mid, up[:-1]], [-1, 0, 1], format="csc")
I = diags([np.ones(M - 1)], [0], format="csc")
lu = splu((I - 0.5 * dt_ * L).tocsc()); Rm = (I + 0.5 * dt_ * L).tocsc()
for k in range(Nt):
    tau_now = (k + 1) * dt_
    b = Rm @ V[1:M]
    b[-1] += 0.5 * dt_ * up[-1] * ((Smax - K0 * math.exp(-r0 * (k * dt_))) + (Smax - K0 * math.exp(-r0 * tau_now)))
    V[1:M] = lu.solve(b)
    V[0] = 0; V[M] = Smax - K0 * math.exp(-r0 * tau_now)
fd = np.interp(S0, Sg, V)
print(f"有限差分解 PDE（Crank-Nicolson）得 {fd:.4f}，公式 {bs:.4f}")
assert abs(fd - bs) < 5e-3
print("Feynman-Kac：PDE 數值解 = 風險中立期望值 = 封閉式，三者一致")
print("ch03 習題驗算：通過")
