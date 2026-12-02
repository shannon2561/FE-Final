"""ch02 習題 6：f = S X，dS = mu_S S dt + sigma_S S dz_S，dX = mu_X X dt + sigma_X X dz_X，dz_S dz_X = rho dt。
sympy 用二維 Itô 定理算，蒙地卡羅檢查 ln(S_T X_T) 的平均和變異。
"""
import numpy as np
import sympy as sp

t, S, X, muS, muX, sS, sX, rho = sp.symbols("t S X mu_S mu_X sigma_S sigma_X rho", real=True)
f = S * X
a1, a2, b1, b2 = muS * S, muX * X, sS * S, sX * X
ft, fS, fX = sp.diff(f, t), sp.diff(f, S), sp.diff(f, X)
fSS, fXX, fSX = sp.diff(f, S, 2), sp.diff(f, X, 2), sp.diff(f, S, X)
assert (ft, fS, fX, fSS, fXX, fSX) == (0, X, S, 0, 0, 1)
drift = ft + fS * a1 + fX * a2 + sp.Rational(1, 2) * fSS * b1**2 + sp.Rational(1, 2) * fXX * b2**2 + fSX * b1 * b2 * rho
assert sp.simplify(drift - (muS + muX + rho * sS * sX) * S * X) == 0
assert sp.simplify(fS * b1 - sS * S * X) == 0 and sp.simplify(fX * b2 - sX * S * X) == 0
print("符號驗算：通過。df/f 的漂移 =", sp.simplify(drift / f), "，波動 = sigma_S dz_S + sigma_X dz_X")

rng = np.random.default_rng(2)
S0, X0, mS, mX, sg_S, sg_X, rh, T = 100.0, 30.0, 0.07, 0.01, 0.28, 0.10, -0.3, 1.0
steps, paths = 1000, 100_000
dt = T / steps
S_, X_ = np.full(paths, S0), np.full(paths, X0)
for _ in range(steps):
    e1 = rng.normal(0, 1, paths)
    e2 = rh * e1 + np.sqrt(1 - rh**2) * rng.normal(0, 1, paths)
    dzS, dzX = e1 * np.sqrt(dt), e2 * np.sqrt(dt)
    S_, X_ = S_ + mS * S_ * dt + sg_S * S_ * dzS, X_ + mX * X_ * dt + sg_X * X_ * dzX
lf = np.log(S_ * X_)
mean_th = np.log(S0 * X0) + (mS + mX + rh * sg_S * sg_X - 0.5 * (sg_S**2 + sg_X**2 + 2 * rh * sg_S * sg_X)) * T
var_th = (sg_S**2 + sg_X**2 + 2 * rh * sg_S * sg_X) * T
print(f"ln f_T 平均：模擬 {lf.mean():.4f}，理論 {mean_th:.4f}")
print(f"ln f_T 變異：模擬 {lf.var():.4f}，理論 {var_th:.4f}")
assert abs(lf.mean() - mean_th) < 0.01 and abs(lf.var() - var_th) < 0.005
print("蒙地卡羅驗算：通過")
