"""ch06 課程講解各步驟的驗算（簡報 p.9–p.22）。
1. 熱傳導核滿足 U_t = c^2 U_xx
2. 配方、高斯積分的係數（l3-f、l3-g）
3. 變數變換 C = e^{-r tau} V(x, tau)：BS PDE 化成 V_tau = (sigma^2/2) V_xx（l4）
4. 邊界條件、V 的積分算出 S e^{r tau} N(d1) - K N(d2)（l5），BS 公式滿足 PDE
"""
import numpy as np
import sympy as sp
from scipy.integrate import quad
from scipy.stats import norm

# ---- 1. 熱傳導核 ----
x, y, t, c = sp.symbols("x y t c", positive=True)
ker = sp.exp(-(x - y) ** 2 / (4 * c**2 * t)) / sp.sqrt(4 * sp.pi * c**2 * t)
assert sp.simplify(sp.diff(ker, t) - c**2 * sp.diff(ker, x, 2)) == 0
print("1. 熱傳導核滿足 U_t = c^2 U_xx：通過")

# ---- 2. 配方與高斯積分係數 ----
lam = sp.symbols("lambda", real=True)
xy = sp.symbols("d", real=True)  # d = x - y
expo = -c**2 * t * lam**2 - sp.I * lam * xy
comp = -c**2 * t * (lam + sp.I * xy / (2 * c**2 * t)) ** 2 - xy**2 / (4 * c**2 * t)
assert sp.simplify(sp.expand(expo - comp)) == 0
print("2a. 配方（l3-f）：通過")
# int (1/2pi) exp(-c^2 t lam^2 - i lam d) dlam，直接做符號積分
val = sp.integrate(sp.exp(expo) / (2 * sp.pi), (lam, -sp.oo, sp.oo))
assert sp.simplify(val - sp.exp(-xy**2 / (4 * c**2 * t)) / sp.sqrt(4 * sp.pi * c**2 * t)) == 0
print("2b. 係數 1/sqrt(4 pi c^2 t)（l3-g）：通過")

# ---- 3. 變數變換 ----
S, K, r, sg, T, tt = sp.symbols("S K r sigma T t", positive=True)
tau = T - tt
xx = sp.log(S / K) + (r - sg**2 / 2) * tau
# 數值確認：取一個具體的光滑 V(x,tau)，比較 BS-PDE 運算子與 e^{-r tau}(sigma^2/2 V_xx - V_tau)
Vtest = lambda X, TAU: sp.exp(X) * sp.sin(X + 2 * TAU) + X**2 * TAU
Ctest = sp.exp(-r * tau) * Vtest(xx, tau)
lhs = sg**2 * S**2 / 2 * sp.diff(Ctest, S, 2) + r * S * sp.diff(Ctest, S) + sp.diff(Ctest, tt) - r * Ctest
Xs, TAUs = sp.symbols("Xs TAUs", real=True)
Vt = Vtest(Xs, TAUs)
rhs = sp.exp(-r * TAUs) * (sg**2 / 2 * sp.diff(Vt, Xs, 2) - sp.diff(Vt, TAUs))
rhs = rhs.subs({Xs: xx, TAUs: tau})
pt = {S: 95.0, K: 100.0, r: 0.03, sg: 0.25, T: 1.0, tt: 0.3}
a, b = float(lhs.subs(pt)), float(rhs.subs(pt))
print(f"3. BS 算子 {a:.10f}，e^(-r tau)(σ²/2 V_xx - V_tau) = {b:.10f}")
assert abs(a - b) < 1e-9
for pt in [{S: 80.0, K: 100.0, r: 0.05, sg: 0.4, T: 2.0, tt: 0.5}, {S: 130.0, K: 90.0, r: 0.01, sg: 0.15, T: 0.5, tt: 0.1}]:
    assert abs(float(lhs.subs(pt)) - float(rhs.subs(pt))) < 1e-9
print("3. 變數變換化成熱傳導方程：通過（三組參數）")

# 偏微分三個基本量
assert sp.simplify(sp.diff(xx, S) - 1 / S) == 0
assert sp.simplify(sp.diff(tau, tt) + 1) == 0
assert sp.simplify(sp.diff(xx, tt) + (r - sg**2 / 2)) == 0
print("3. ∂x/∂S、∂τ/∂t、∂x/∂t：通過")

# ---- 4. 解 ----
n = lambda z: sp.exp(-z**2 / 2) / sp.sqrt(2 * sp.pi)
N = lambda z: sp.erf(z / sp.sqrt(2)) / 2 + sp.Rational(1, 2)
d1 = (sp.log(S / K) + (r + sg**2 / 2) * tau) / (sg * sp.sqrt(tau))
d2 = d1 - sg * sp.sqrt(tau)
CBS = S * N(d1) - K * sp.exp(-r * tau) * N(d2)
res = sg**2 * S**2 / 2 * sp.diff(CBS, S, 2) + r * S * sp.diff(CBS, S) + sp.diff(CBS, tt) - r * CBS
for pt in [{S: 95.0, K: 100.0, r: 0.03, sg: 0.25, T: 1.0, tt: 0.3}, {S: 120.0, K: 100.0, r: 0.06, sg: 0.3, T: 2.0, tt: 0.0}]:
    assert abs(float(res.subs(pt))) < 1e-9
print("4a. BS 公式滿足 PDE：通過")
for tt_ in [0.9999, 0.999999]:
    s = 120.0
    num = float(CBS.subs({S: s, K: 100.0, r: 0.03, sg: 0.25, T: 1.0, tt: tt_}))
    assert abs(num - 20.0) < 1e-2
print("4b. 到期時趨近 (S-K)^+：通過")

# 數值積分：V(x,tau) = K * int (1/sqrt(2 pi sigma^2 tau)) e^{-(y-x)^2/(2 sigma^2 tau)} (e^y - 1)^+ dy
Sv, Kv, rv, sv, Tau = 105.0, 100.0, 0.04, 0.3, 0.8
xv = np.log(Sv / Kv) + (rv - sv**2 / 2) * Tau
dens = lambda yy: np.exp(-(yy - xv) ** 2 / (2 * sv**2 * Tau)) / np.sqrt(2 * np.pi * sv**2 * Tau)
Vint = Kv * quad(lambda yy: dens(yy) * (np.exp(yy) - 1), 0, 12, limit=200)[0]
d1v = (np.log(Sv / Kv) + (rv + sv**2 / 2) * Tau) / (sv * np.sqrt(Tau))
d2v = d1v - sv * np.sqrt(Tau)
Vclosed = Sv * np.exp(rv * Tau) * norm.cdf(d1v) - Kv * norm.cdf(d2v)
print(f"4c. V 數值積分 {Vint:.6f}，封閉解 {Vclosed:.6f}；x/(σ√τ)={xv/(sv*np.sqrt(Tau)):.6f}, d2={d2v:.6f}")
assert abs(Vint - Vclosed) < 1e-5 and abs(xv / (sv * np.sqrt(Tau)) - d2v) < 1e-12
# 第二個積分就是 N(d2)
sec = quad(lambda yy: dens(yy), 0, 12)[0]
assert abs(sec - norm.cdf(d2v)) < 1e-8
# 第一個積分 e^{sigma^2 tau/2 + x} N(d1)
fir = quad(lambda yy: dens(yy) * np.exp(yy), 0, 12)[0]
assert abs(fir - np.exp(sv**2 * Tau / 2 + xv) * norm.cdf(d1v)) < 1e-8
assert abs(np.exp(sv**2 * Tau / 2 + xv) - Sv / Kv * np.exp(rv * Tau)) < 1e-12
C = np.exp(-rv * Tau) * Vclosed
assert abs(C - (Sv * norm.cdf(d1v) - Kv * np.exp(-rv * Tau) * norm.cdf(d2v))) < 1e-10
print("4c. 兩個積分、指數化簡、C = e^{-rτ}V：通過")

# 蒙地卡羅對 BS 公式
rng = np.random.default_rng(3)
Z = rng.standard_normal(2_000_000)
ST = Sv * np.exp((rv - sv**2 / 2) * Tau + sv * np.sqrt(Tau) * Z)
mc = np.exp(-rv * Tau) * np.maximum(ST - Kv, 0).mean()
se = np.exp(-rv * Tau) * np.maximum(ST - Kv, 0).std() / np.sqrt(len(Z))
print(f"蒙地卡羅 {mc:.4f}（標準誤 {se:.4f}），公式 {C:.4f}")
assert abs(mc - C) < 4 * se
print("全部通過")
