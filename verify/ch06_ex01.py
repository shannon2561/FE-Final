"""ch06 習題 1：f'(x) 的傅立葉轉換是 -i lambda F(lambda)。
定義（簡報 p.6）：F(lam) = int 1/sqrt(2 pi) e^{i lam x} f(x) dx。
sympy：對 f = (1+x) e^{-x^2} 做符號積分，比較左右兩邊；
數值積分：對 f = 1/(1+x^2)（不是高斯）比較。
"""
import numpy as np
import sympy as sp

x, lam = sp.symbols("x lambda", real=True)


def FT(f):
    return sp.simplify(sp.integrate(sp.exp(sp.I * lam * x) * f / sp.sqrt(2 * sp.pi), (x, -sp.oo, sp.oo)))


# 符號驗算（兩個不同的 f）
for f in [(1 + x) * sp.exp(-x**2), x**2 * sp.exp(-x**2 / 2)]:
    lhs = FT(sp.diff(f, x))
    rhs = -sp.I * lam * FT(f)
    assert sp.simplify(lhs - rhs) == 0, (f, lhs, rhs)
    print("符號驗算通過：f =", f)

# 邊界項：e^{i lam x} f(x) 在 ±大數 趨近 0
f = (1 + x) * sp.exp(-x**2)
assert sp.limit(f, x, sp.oo) == 0 and sp.limit(f, x, -sp.oo) == 0
print("邊界項 f(±∞) = 0 通過")


# 數值積分：f = 1/(1+x^2)，f' = -2x/(1+x^2)^2
_grid = np.linspace(-3000, 3000, 6_000_001)


def ft_num(g, l):
    y = np.exp(1j * l * _grid) * g(_grid)
    return np.trapezoid(y, _grid) / np.sqrt(2 * np.pi)


for l in [0.3, 1.0, 2.5]:
    left = ft_num(lambda t: -2 * t / (1 + t**2) ** 2, l)
    right = -1j * l * ft_num(lambda t: 1 / (1 + t**2), l)
    print(f"lambda={l}: 左 {left:.6f}，右 {right:.6f}")
    assert abs(left - right) < 1e-5
print("數值積分驗算通過")
