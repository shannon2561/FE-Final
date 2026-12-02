"""ch02 習題 5：dS = mu S dt + sigma S dz，f = S - K e^{-r(T-t)}，求 df。
sympy 照 Itô 定理逐項算，再用蒙地卡羅檢查：f_T 的期望值應該等於 f_0 e^{...}，
這裡直接檢查 E[f_T] = E[S_T] - K，且 E[S_T] = S0 e^{mu T}（因為 f 的二階項為 0，漂移就是 mu S - rK e^{-r tau}）。
"""
import numpy as np
import sympy as sp

t, S, mu, sigma, r, K, T = sp.symbols("t S mu sigma r K T", positive=True)
tau = T - t
f = S - K * sp.exp(-r * tau)
ft, fS, fSS = sp.diff(f, t), sp.diff(f, S), sp.diff(f, S, 2)
assert sp.simplify(ft + r * K * sp.exp(-r * tau)) == 0
assert fS == 1 and fSS == 0
drift = sp.simplify(ft + fS * mu * S + sp.Rational(1, 2) * fSS * (sigma * S) ** 2)
assert sp.simplify(drift - (mu * S - r * K * sp.exp(-r * tau))) == 0
assert sp.simplify(fS * sigma * S - sigma * S) == 0
print("符號驗算：通過。漂移 =", drift, "，波動 =", sigma * S)

# 蒙地卡羅：模擬 S，用 Euler 把 f 的 SDE 也積分，兩種算法的 f_T 要一致
rng = np.random.default_rng(1)
S0, m, s, rr, KK, TT = 100.0, 0.08, 0.25, 0.03, 95.0, 1.0
steps, paths = 1000, 100_000
dt = TT / steps
St = np.full(paths, S0)
F = np.full(paths, S0 - KK * np.exp(-rr * TT))          # f_0
for i in range(steps):
    tau_i = TT - i * dt
    z = rng.normal(0, np.sqrt(dt), paths)
    dF = (m * St - rr * KK * np.exp(-rr * tau_i)) * dt + s * St * z      # 我們推出來的 df
    St = St + m * St * dt + s * St * z
    F = F + dF
direct = St - KK * np.exp(-rr * (TT - TT))                # f_T = S_T - K（tau = 0）
print(f"f_T：用 df 積分的平均 {F.mean():.4f}，直接 S_T - K 的平均 {direct.mean():.4f}")
# 兩邊用同一組隨機數，差距只來自時間離散化（一階誤差，約 r*K*dt/2）；公式錯的話會差好幾個數量級
gap = np.abs(F - direct)
bound = 3 * rr * KK * dt
print(f"逐條路徑最大差距 {gap.max():.5f}，離散化誤差量級 r*K*dt = {rr * KK * dt:.5f}")
assert gap.max() < bound, "兩種算法的 f_T 應該逐條路徑一致（容許離散化誤差）"
print("蒙地卡羅驗算：通過")
