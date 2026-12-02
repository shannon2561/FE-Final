"""ch02 習題 4：dS = mu S dt + sigma S dz，求 ln S 的變動過程。

用 sympy 照 Itô 定理的公式逐步驗算 content/ch02/ex04.yaml 的每一步，
再用蒙地卡羅檢查答案：ln S_T 應該服從 N(ln S0 + (mu - sigma^2/2)T, sigma^2 T)。
"""
import numpy as np
import sympy as sp

t, S, mu, sigma = sp.symbols("t S mu sigma", positive=True)

# s1：Itô 定理的各項
a = mu * S
b = sigma * S
f = sp.log(S)

# s2：三個偏微分
ft = sp.diff(f, t)
fS = sp.diff(f, S)
fSS = sp.diff(f, S, 2)
assert ft == 0
assert sp.simplify(fS - 1 / S) == 0
assert sp.simplify(fSS + 1 / S**2) == 0

# s3：代入
drift = ft + fS * a + sp.Rational(1, 2) * fSS * b**2
diffusion = fS * b
assert sp.simplify(drift - (mu - sigma**2 / 2)) == 0
assert sp.simplify(diffusion - sigma) == 0

print("符號驗算：通過。漂移 =", sp.simplify(drift), "，波動 =", sp.simplify(diffusion))

# 蒙地卡羅：直接模擬 dS，看 ln S_T 的平均和變異
rng = np.random.default_rng(0)
S0, m, s, T = 100.0, 0.08, 0.3, 1.0
steps, paths = 2000, 100_000
dt = T / steps
ST = np.full(paths, S0)
for _ in range(steps):
    ST = ST + m * ST * dt + s * ST * rng.normal(0.0, np.sqrt(dt), paths)

mean_sim, var_sim = np.log(ST).mean(), np.log(ST).var()
mean_th = np.log(S0) + (m - s**2 / 2) * T
var_th = s**2 * T
print(f"ln S_T 平均：模擬 {mean_sim:.4f}，理論 {mean_th:.4f}")
print(f"ln S_T 變異：模擬 {var_sim:.4f}，理論 {var_th:.4f}")
assert abs(mean_sim - mean_th) < 0.01, "平均差太多"
assert abs(var_sim - var_th) < 0.005, "變異差太多"
print("蒙地卡羅驗算：通過")
