"""ch05 課程講解驗算：期貨選擇權（Black 模型，簡報 p.3-6）。簡報沒有習題。
sympy：避險組合的漂移、PDE、Black 公式滿足 PDE 和終端條件、Merton PDE 令 q=r 的特例；
數值：折現期望值（F 在 Q 下是 martingale）、對照 Merton/BS 的期貨版本、用期貨動態避險的模擬（mu 不影響）。
"""
import math

import numpy as np
import sympy as sp
from scipy.stats import norm

# ---------- 1. 避險組合 pi = -C + C_F * (期貨部位價值 0)（p.3-5） ----------
mu, sig, r = sp.symbols("mu sigma r", positive=True)
F, t = sp.symbols("F t", positive=True)
Ct, CF, CFF, dz, dt = sp.symbols("C_t C_F C_FF dz dt")
dF = mu * F * dt + sig * F * dz
dC = (Ct + CF * mu * F + sp.Rational(1, 2) * CFF * sig**2 * F**2) * dt + CF * sig * F * dz
dpi = sp.expand(-dC + CF * dF)                       # 期貨部位的損益就是 dF，沒有 q 那一項
assert sp.simplify(dpi.coeff(dz)) == 0
drift = sp.simplify(dpi.coeff(dt))
assert sp.simplify(drift + (Ct + sp.Rational(1, 2) * CFF * sig**2 * F**2)) == 0
print("1. dpi 的 dz 消掉，漂移 = -(C_t + 1/2 sigma^2 F^2 C_FF)：通過")
C_ = sp.Symbol("C")
pde = sp.solve(sp.Eq(drift, r * (-C_)), C_)[0]       # dpi = r pi dt，pi = -C
assert sp.simplify(pde * r - (Ct + sp.Rational(1, 2) * CFF * sig**2 * F**2)) == 0
print("2. dpi = r(-C)dt 整理成 rC = C_t + 1/2 sigma^2 F^2 C_FF：通過")

# ---------- 2. Merton PDE 令 q = r、S 換成 F ----------
q, S = sp.symbols("q S")
merton = Ct + (r - q) * S * CF + sp.Rational(1, 2) * sig**2 * S**2 * CFF
assert sp.simplify(merton.subs(q, r).subs(S, F) - (Ct + sp.Rational(1, 2) * sig**2 * F**2 * CFF)) == 0
print("3. Merton PDE 令 q = r 之後，一次微分項消失，剛好是期貨 PDE：通過")

# ---------- 3. Black 公式滿足 PDE 和終端條件 ----------
Phi = lambda z: (1 + sp.erf(z / sp.sqrt(2))) / 2
K, T, s_ = sp.symbols("K T sigma_", positive=True)
tau = T - t
D1 = (sp.log(F / K) + s_**2 / 2 * tau) / (s_ * sp.sqrt(tau))
D2 = D1 - s_ * sp.sqrt(tau)
C = sp.exp(-r * tau) * (F * Phi(D1) - K * Phi(D2))
res = sp.diff(C, t) + sp.Rational(1, 2) * s_**2 * F**2 * sp.diff(C, F, 2) - r * C
rng = np.random.default_rng(5)
worst = 0.0
for _ in range(6):
    vals = {F: rng.uniform(60, 140), K: rng.uniform(70, 130), r: rng.uniform(0.01, 0.08),
            s_: rng.uniform(0.1, 0.5), T: 1.0, t: rng.uniform(0, 0.8)}
    worst = max(worst, abs(float(res.subs(vals).evalf(30))))
print(f"4. Black 公式代回 PDE 的殘差最大 {worst:.2e}")
assert worst < 1e-12
for Fv in (90.0, 110.0):
    v = float(C.subs({F: Fv, K: 100, r: 0.05, s_: 0.2, T: 1.0, t: 1 - 1e-9}).evalf(30))
    assert abs(v - max(Fv - 100, 0)) < 1e-3
print("5. 終端條件 C_T = (F_T - K)+：通過")


def black_call(F0, K0, r0, s0, tau0):
    d1 = (math.log(F0 / K0) + 0.5 * s0**2 * tau0) / (s0 * math.sqrt(tau0))
    return math.exp(-r0 * tau0) * (F0 * norm.cdf(d1) - K0 * norm.cdf(d1 - s0 * math.sqrt(tau0)))


def bs_call(S0, K0, r0, q0, s0, tau0):
    d1 = (math.log(S0 / K0) + (r0 - q0 + 0.5 * s0**2) * tau0) / (s0 * math.sqrt(tau0))
    return S0 * math.exp(-q0 * tau0) * norm.cdf(d1) - K0 * math.exp(-r0 * tau0) * norm.cdf(d1 - s0 * math.sqrt(tau0))


# ---------- 4. 蒙地卡羅：F 在 Q 下沒有漂移 ----------
F0, K0, r0, s0, tau0 = 100.0, 105.0, 0.04, 0.3, 0.5
n = 4_000_000
Z = rng.standard_normal(n)
Z = np.concatenate([Z, -Z])
FT = F0 * np.exp(-0.5 * s0**2 * tau0 + s0 * math.sqrt(tau0) * Z)
print(f"6. E^Q[F_T] = {FT.mean():.4f}（F_0 = {F0}）")
assert abs(FT.mean() - F0) < 0.1
mc = math.exp(-r0 * tau0) * np.maximum(FT - K0, 0).mean()
se = math.exp(-r0 * tau0) * np.maximum(FT - K0, 0).std() / math.sqrt(len(Z))
bl = black_call(F0, K0, r0, s0, tau0)
print(f"7. 折現期望值 {mc:.4f}（標準誤 {se:.4f}），Black 公式 {bl:.4f}")
assert abs(mc - bl) < 4 * se + 1e-3

# ---------- 5. 對照 Merton / BS 的期貨版本：F = S e^{(r-q)tau} ----------
for q0 in (0.0, 0.02, r0):
    S0 = F0 * math.exp(-(r0 - q0) * tau0)
    a, b = bs_call(S0, K0, r0, q0, s0, tau0), bl
    assert abs(a - b) < 1e-10
print("8. 標的現貨 S = F e^{-(r-q)tau}，Merton 公式和 Black 公式相同（q = 0、0.02、r 都成立）：通過")
assert abs(bs_call(F0, K0, r0, r0, s0, tau0) - bl) < 1e-10
print("9. 把期貨當成殖利率 q = r 的股票（S = F）直接套 Merton 公式：通過")

# ---------- 6. 用期貨動態避險（真實世界漂移 mu = 0.15，對 mu 不敏感） ----------
steps, paths, mu_real = 500, 20000, 0.15
dt_ = tau0 / steps
Fp = np.full(paths, F0)
price0 = bl
bank = np.full(paths, price0)                        # 賣出選擇權收到的錢存銀行
pos = np.zeros(paths)
for i in range(steps):
    tau_i = tau0 - i * dt_
    d1 = (np.log(Fp / K0) + 0.5 * s0**2 * tau_i) / (s0 * math.sqrt(tau_i))
    pos = math.exp(-r0 * tau_i) * norm.cdf(d1)       # C_F
    dFp = mu_real * Fp * dt_ + s0 * Fp * math.sqrt(dt_) * rng.standard_normal(paths)
    bank = bank * math.exp(r0 * dt_) + pos * dFp     # 期貨損益每天結算進帳戶
    Fp = Fp + dFp
pnl = bank - np.maximum(Fp - K0, 0)                  # 到期賠付選擇權
print(f"10. 動態避險的到期損益：平均 {pnl.mean():.4f}，標準差 {pnl.std():.4f}（選擇權價 {price0:.2f}）")
assert abs(pnl.mean()) < 0.1 and pnl.std() < 0.05 * price0 * 3
print("全部通過")
