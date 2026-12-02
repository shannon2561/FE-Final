"""ch02 習題 1–3 的蒙地卡羅驗算。"""
import numpy as np
import sympy as sp

rng = np.random.default_rng(3)

# ---- 習題 1：z_T - z_0 = sum eps_i sqrt(dt)，期望 0，變異 T ----
T, n, paths = 2.0, 400, 200_000
dt = T / n
dz = rng.normal(0, 1, (paths, n)) * np.sqrt(dt)
zT = dz.sum(axis=1)
print(f"習題1  E(dz_T)={zT.mean():+.4f}（理論 0）  Var(dz_T)={zT.var():.4f}（理論 {T}）")
assert abs(zT.mean()) < 0.01 and abs(zT.var() - T) < 0.02

# ---- 習題 2：B 的條件期望與變異數，t<s ----
t_, s_, B = 1.0, 3.0, 1.2
Xt = np.sqrt(t_) * rng.normal(0, 1, 2_000_000)
Xs = Xt + np.sqrt(s_ - t_) * rng.normal(0, 1, 2_000_000)
sel = np.abs(Xs - B) < 0.02                          # 條件在 X_s ≈ B
print(f"習題2  E(X_t|X_s=B)={Xt[sel].mean():.4f}（理論 {t_/s_*B:.4f}）  Var={Xt[sel].var():.4f}（理論 {t_*(s_-t_)/s_:.4f}）".replace("s_:", "s_:"))
assert abs(Xt[sel].mean() - t_ / s_ * B) < 0.02 and abs(Xt[sel].var() - t_ * (s_ - t_) / s_) < 0.03
# 符號：通分
t, s = sp.symbols("t s", positive=True)
assert sp.simplify(t - t**2 / s - t * (s - t) / s) == 0
print("       符號：t - t^2/s = t(s-t)/s 通過")

# ---- 習題 3：二次變異 ----
t_end = 1.5
for n in (10, 100, 1000):
    dB = rng.normal(0, 1, (50_000, n)) * np.sqrt(t_end / n)
    Q = (dB**2).sum(axis=1)
    print(f"習題3  n={n:5d}  E(Q_n)={Q.mean():.4f}（理論 {t_end}）  Var(Q_n)={Q.var():.5f}（理論 2*dt*t={2*(t_end/n)*t_end:.5f}）")
    assert abs(Q.mean() - t_end) < 0.01 and abs(Q.var() - 2 * (t_end / n) * t_end) < 0.2 * 2 * (t_end / n) * t_end + 1e-4
print("全部通過")
