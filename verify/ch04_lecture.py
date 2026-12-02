"""ch04 課程講解驗算：Merton 連續股息模型（簡報 p.3-19）。
sympy：避險組合的漂移、PDE 整理、配方、d1 邊界、公式滿足 PDE 和邊界條件；
數值：E1、E2 的積分；蒙地卡羅：折現期望值對公式；外匯（q=r_f）和遠期外匯（用 F）兩個特例。
"""
import math

import numpy as np
import sympy as sp
from scipy import integrate
from scipy.stats import norm

# ---------- 1. 避險組合 pi = -f + f_S S（簡報 p.5-7） ----------
t, S = sp.symbols("t S", positive=True)
mu, sig, q, r = sp.symbols("mu sigma q r", positive=True)
ft, fS, fSS, dz, dt = sp.symbols("f_t f_S f_SS dz dt")
f = sp.Function("f")(t, S)
f_ = sp.Symbol("f")
dS = mu * S * dt + sig * S * dz
df = (ft + fS * mu * S + sp.Rational(1, 2) * fSS * sig**2 * S**2) * dt + fS * sig * S * dz
dpi = -df + fS * (dS + q * S * dt)                       # 簡報 p.6 第一行
dpi_exp = sp.expand(dpi)
assert sp.simplify(dpi_exp.coeff(dz)) == 0               # dz 消掉
drift = sp.simplify(dpi_exp.coeff(dt))
target = -(ft + sp.Rational(1, 2) * fSS * sig**2 * S**2 - fS * q * S)
assert sp.simplify(drift - target) == 0                  # 簡報 p.6 最後一行（mu 消失）
print("1. dpi 的隨機項消掉，漂移 = -(f_t + 1/2 f_SS sigma^2 S^2 - f_S q S)：通過")

# dpi = r pi dt，pi = -f + f_S S  =>  PDE（p.7）
pde_lhs = target
pde_rhs = r * (-f_ + fS * S)
rf = sp.solve(sp.Eq(pde_lhs, pde_rhs), f_)[0]
assert sp.simplify(rf * r - (ft + fS * (r - q) * S + sp.Rational(1, 2) * fSS * sig**2 * S**2)) == 0
print("2. dpi = r pi dt 整理成 rf = f_t + (r-q) S f_S + 1/2 sigma^2 S^2 f_SS：通過")

# ---------- 2. 配方與 d1 邊界（p.11-14） ----------
a, eps = sp.symbols("a epsilon", real=True)
assert sp.simplify((a * eps - eps**2 / 2) - (-(eps - a) ** 2 / 2 + a**2 / 2)) == 0
print("3. sigma sqrt(tau) e - e^2/2 = -(e - sigma sqrt(tau))^2/2 + sigma^2 tau/2：通過")

tau, s_, K = sp.symbols("tau sigma_ K", positive=True)
x = sp.Symbol("x", real=True)
bound = (sp.log(K / S) - (r - q - s_**2 / 2) * tau) / (s_ * sp.sqrt(tau))   # eps > bound
d1 = (sp.log(S / K) + (r - q + s_**2 / 2) * tau) / (s_ * sp.sqrt(tau))
d2 = d1 - s_ * sp.sqrt(tau)
assert sp.simplify(-bound - d2) == 0            # E2：eps' = -eps < -bound = d2
assert sp.simplify(-bound + s_ * sp.sqrt(tau) - d1) == 0   # E1：eps' = -eps + sigma sqrt(tau) < d1
print("4. E2 的上界是 d2，E1 換變數後的上界是 d1：通過")

# ---------- 3. 公式滿足 PDE 和邊界條件 ----------
Phi = lambda z: (1 + sp.erf(z / sp.sqrt(2))) / 2
tt, T = sp.symbols("tt T", positive=True)
tau_e = T - tt
D1 = (sp.log(S / K) + (r - q + s_**2 / 2) * tau_e) / (s_ * sp.sqrt(tau_e))
D2 = D1 - s_ * sp.sqrt(tau_e)
C = S * sp.exp(-q * tau_e) * Phi(D1) - K * sp.exp(-r * tau_e) * Phi(D2)
res = sp.diff(C, tt) + (r - q) * S * sp.diff(C, S) + sp.Rational(1, 2) * s_**2 * S**2 * sp.diff(C, S, 2) - r * C
rng = np.random.default_rng(1)
worst = 0.0
for _ in range(6):
    vals = {S: rng.uniform(60, 140), K: rng.uniform(70, 130), r: rng.uniform(0.01, 0.08),
            q: rng.uniform(0.0, 0.06), s_: rng.uniform(0.1, 0.5), T: 1.0, tt: rng.uniform(0, 0.8)}
    worst = max(worst, abs(float(res.subs(vals).evalf(30))))
print(f"5. 公式代回 PDE 的殘差最大 {worst:.2e}")
assert worst < 1e-12
# 終端條件：tau -> 0 時 C -> max(S-K, 0)
for Sv in (90.0, 110.0):
    v = float(C.subs({S: Sv, K: 100, r: 0.05, q: 0.03, s_: 0.2, T: 1.0, tt: 1 - 1e-9}).evalf(30))
    assert abs(v - max(Sv - 100, 0)) < 1e-3
print("6. 終端條件 C(S_T, T) = (S_T - K)+：通過")

# ---------- 4. E1、E2 數值積分和蒙地卡羅 ----------
S0, K0, r0, q0, s0, tau0 = 100.0, 95.0, 0.04, 0.03, 0.25, 0.75
d1n = (math.log(S0 / K0) + (r0 - q0 + 0.5 * s0**2) * tau0) / (s0 * math.sqrt(tau0))
d2n = d1n - s0 * math.sqrt(tau0)
lo = (math.log(K0 / S0) - (r0 - q0 - 0.5 * s0**2) * tau0) / (s0 * math.sqrt(tau0))
E1_int = math.exp(-r0 * tau0) * S0 * math.exp((r0 - q0 - 0.5 * s0**2) * tau0) * integrate.quad(
    lambda e: math.exp(s0 * math.sqrt(tau0) * e) * norm.pdf(e), lo, np.inf)[0]
E2_int = K0 * math.exp(-r0 * tau0) * integrate.quad(norm.pdf, lo, np.inf)[0]
E1_form = S0 * math.exp(-q0 * tau0) * norm.cdf(d1n)
E2_form = K0 * math.exp(-r0 * tau0) * norm.cdf(d2n)
print(f"7. E1 積分 {E1_int:.6f} 公式 {E1_form:.6f}；E2 積分 {E2_int:.6f} 公式 {E2_form:.6f}")
assert abs(E1_int - E1_form) < 1e-8 and abs(E2_int - E2_form) < 1e-8

n = 4_000_000
Z = rng.standard_normal(n)
Z = np.concatenate([Z, -Z])
ST = S0 * np.exp((r0 - q0 - 0.5 * s0**2) * tau0 + s0 * math.sqrt(tau0) * Z)
disc = math.exp(-r0 * tau0)
mc1 = disc * (ST * (ST > K0)).mean()
mc2 = disc * K0 * (ST > K0).mean()
mc = disc * np.maximum(ST - K0, 0).mean()
se = disc * np.maximum(ST - K0, 0).std() / math.sqrt(len(Z))
print(f"8. 蒙地卡羅：E1 {mc1:.4f}（公式 {E1_form:.4f}），E2 {mc2:.4f}（{E2_form:.4f}），C {mc:.4f}（{E1_form-E2_form:.4f}，標準誤 {se:.4f}）")
assert abs(mc1 - E1_form) < 0.05 and abs(mc2 - E2_form) < 0.05 and abs(mc - (E1_form - E2_form)) < 4 * se + 1e-3

# 漂移是 r-q（股息拿走一部分報酬）：E^Q[S_T] = S0 e^{(r-q)tau}
assert abs(ST.mean() - S0 * math.exp((r0 - q0) * tau0)) < 0.1
print("9. E^Q[S_T] = S e^{(r-q)tau}：通過")

# ---------- 5. 特例：外匯（q = r_f）與遠期外匯（用 F） ----------
rf0 = 0.02
d1fx = (math.log(S0 / K0) + (r0 - rf0 + 0.5 * s0**2) * tau0) / (s0 * math.sqrt(tau0))
C_fx = S0 * math.exp(-rf0 * tau0) * norm.cdf(d1fx) - K0 * math.exp(-r0 * tau0) * norm.cdf(d1fx - s0 * math.sqrt(tau0))
# 另一個角度：外幣存外國銀行，到期 e^{rf tau} 單位外幣；本國 Q 下匯率漂移 r - r_f
ST_fx = S0 * np.exp((r0 - rf0 - 0.5 * s0**2) * tau0 + s0 * math.sqrt(tau0) * Z)
mc_fx = math.exp(-r0 * tau0) * np.maximum(ST_fx - K0, 0).mean()
print(f"10. 外匯選擇權：公式 {C_fx:.4f}，蒙地卡羅 {mc_fx:.4f}")
assert abs(C_fx - mc_fx) < 0.05

F0 = S0 * math.exp((r0 - rf0) * tau0)                    # 利率平價
d1F = (math.log(F0 / K0) + 0.5 * s0**2 * tau0) / (s0 * math.sqrt(tau0))
assert abs(d1F - d1fx) < 1e-12
C_F = math.exp(-r0 * tau0) * (F0 * norm.cdf(d1F) - K0 * norm.cdf(d1F - s0 * math.sqrt(tau0)))
print(f"11. 利率平價 F = S e^((r-r_f)tau) 代入：d1 相同，遠期外匯公式 {C_F:.6f}，外匯公式 {C_fx:.6f}")
assert abs(C_F - C_fx) < 1e-10
print("全部通過")
