"""ch06 習題 3：特徵函數 F(lam) = exp(i mu lam + i^2 lam^2 sigma^2 / 2) 的傅立葉逆轉換。
簡報 p.6 的逆轉換（帶 1/sqrt(2 pi)）給出 f(x) = sqrt(2 pi) * p(x)，其中 p 是 N(mu, sigma^2) 的密度。
sympy 符號積分 + 數值積分 + 蒙地卡羅檢查 F = E[e^{i lam X}]。
"""
import numpy as np
import sympy as sp
from scipy.integrate import quad

x, lam, mu = sp.symbols("x lambda mu", real=True)
sig = sp.symbols("sigma", positive=True)

F = sp.exp(sp.I * mu * lam + sp.I**2 * lam**2 * sig**2 / 2)
f = sp.integrate(sp.exp(-sp.I * lam * x) * F / sp.sqrt(2 * sp.pi), (lam, -sp.oo, sp.oo))
f = sp.simplify(f)
p = sp.exp(-(x - mu) ** 2 / (2 * sig**2)) / (sig * sp.sqrt(2 * sp.pi))
print("簡報定義的逆轉換 f(x) =", f)
assert sp.simplify(f - sp.sqrt(2 * sp.pi) * p) == 0
print("符號驗算：f = sqrt(2 pi) * p(x) 通過")

# 配方這一步
step = -sig**2 * lam**2 / 2 - sp.I * lam * (x - mu)
comp = -sig**2 / 2 * (lam + sp.I * (x - mu) / sig**2) ** 2 - (x - mu) ** 2 / (2 * sig**2)
assert sp.simplify(sp.expand(step - comp)) == 0
print("配方步驟通過")

# 數值積分
m, s = 0.7, 1.3


def inv(xx):
    g = lambda l: np.exp(-1j * l * xx) * np.exp(1j * m * l - 0.5 * s**2 * l**2) / np.sqrt(2 * np.pi)
    re = quad(lambda l: g(l).real, -40, 40, limit=400)[0]
    im = quad(lambda l: g(l).imag, -40, 40, limit=400)[0]
    return re + 1j * im


for xx in [-1.0, 0.7, 2.0]:
    pnum = np.exp(-(xx - m) ** 2 / (2 * s**2)) / (s * np.sqrt(2 * np.pi))
    val = inv(xx)
    print(f"x={xx}: 逆轉換 {val.real:.6f}，sqrt(2 pi) p = {np.sqrt(2*np.pi)*pnum:.6f}，p = {pnum:.6f}")
    assert abs(val - np.sqrt(2 * np.pi) * pnum) < 1e-6

# 蒙地卡羅：F(lam) = E[exp(i lam X)]
rng = np.random.default_rng(1)
X = rng.normal(m, s, 2_000_000)
for l in [0.4, 1.0]:
    mc = np.exp(1j * l * X).mean()
    th = np.exp(1j * m * l - 0.5 * s**2 * l**2)
    print(f"lambda={l}: MC {mc:.4f}，理論 {th:.4f}")
    assert abs(mc - th) < 3e-3
print("蒙地卡羅驗算通過")
