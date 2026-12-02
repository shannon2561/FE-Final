"""ch06 習題 2：f^(n)(x) 的傅立葉轉換是 (-i lambda)^n F(lambda)；以及 n=2 時 (-i lambda)^2 = -lambda^2。
sympy：對 f = e^{-x^2/2}（轉換後仍是高斯）檢查 n = 1..5。
"""
import sympy as sp

x, lam = sp.symbols("x lambda", real=True)
f = sp.exp(-x**2 / 2) * (1 + x)


def FT(g):
    return sp.simplify(sp.integrate(sp.exp(sp.I * lam * x) * g / sp.sqrt(2 * sp.pi), (x, -sp.oo, sp.oo)))


F = FT(f)
for n in range(1, 6):
    lhs = FT(sp.diff(f, x, n))
    rhs = (-sp.I * lam) ** n * F
    assert sp.simplify(lhs - rhs) == 0, n
    print(f"n={n} 通過")
assert sp.expand((-sp.I * lam) ** 2) == -lam**2
print("(-i lambda)^2 = -lambda^2 通過")

# 歸納步驟：F[f^(k+1)] = -i lam F[f^(k)]
for k in range(1, 5):
    assert sp.simplify(FT(sp.diff(f, x, k + 1)) - (-sp.I * lam) * FT(sp.diff(f, x, k))) == 0
print("歸納步驟通過")
