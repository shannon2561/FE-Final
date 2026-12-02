"""ch12 課程講解的驗算（簡報 p.3–p.28，無習題）。
sympy：σ_ji² 的展開、R_i 測度下各隨機變數的相關係數（Σ_i）、K 項的 Σ。
數值：報酬拆解恆等式、封閉解（scipy 多元常態累積分配）對蒙地卡羅（n=2、n=3）、
      Stulz 恆等式 C_max + C_min = C(S1) + C(S2)（n=2）、一階齊次與 Euler。
簡報有誤處在檔尾列出，並用數值證明哪個版本對。
"""
import itertools
import math
import sys

import numpy as np
import sympy as sp
from scipy.stats import multivariate_normal, norm

sys.stdout.reconfigure(encoding="utf-8")
N = norm.cdf

# ======================= sympy =======================
si, sj, sk, rij, rik, rjk = sp.symbols("sigma_i sigma_j sigma_k rho_ij rho_ik rho_jk", positive=True)
sji2 = si**2 + sj**2 - 2 * rij * si * sj
# (1) σ_ji² = Var(σ_j W_j - σ_i W_i)/t
Wi, Wj = sp.symbols("Wi Wj")
cov = {(Wi, Wi): 1, (Wj, Wj): 1, (Wi, Wj): rij, (Wj, Wi): rij}
expr = sj * Wj - si * Wi
var = sum(c1 * c2 * cov[(a, b)] for (a, c1) in [(Wj, sj), (Wi, -si)] for (b, c2) in [(Wj, sj), (Wi, -si)])
assert sp.simplify(var - sji2) == 0
print("1. σ_ji² = σ_j²+σ_i²-2ρ_ji σ_j σ_i 通過（p.6）")

# (2) 兩個 U_j、U_k 的共變異數（Σ_i 內的 (j,k) 項）
sij = sp.sqrt(si**2 + sj**2 - 2 * rij * si * sj)
sik = sp.sqrt(si**2 + sk**2 - 2 * rik * si * sk)
cov_jk = (sj * sk * rjk - si * sj * rij - si * sk * rik + si**2) / (sij * sik)
# 直接用係數向量算：U_j = (σ_j e_j - σ_i e_i)，Σ 是 W 的相關矩陣
C = sp.Matrix([[1, rij, rik], [rij, 1, rjk], [rik, rjk, 1]])  # 順序 i, j, k
vj = sp.Matrix([-si, sj, 0])
vk = sp.Matrix([-si, 0, sk])
vi = sp.Matrix([1, 0, 0])
assert sp.simplify((vj.T * C * vk)[0] / (sij * sik) - cov_jk) == 0
cov_ij = sp.simplify((-vi.T * C * vj)[0] / sij)  # Cov(-W_i, U_j)，max 用
assert sp.simplify(cov_ij - (si - sj * rij) / sij) == 0  # min 用 X_j=-U_j，符號相反
print("2. Σ_i 的元素推導通過")
print("   max：ρ(X_i,U_j)=(σ_i-σ_jρ_ij)/σ_ji；min 符號相反；ρ(U_j,U_k)=(σ_jσ_kρ_jk-σ_iσ_jρ_ij-σ_iσ_kρ_ik+σ_i²)/(σ_jiσ_ki)")

# (3) 恆等式：max(max S - K,0) = Σ (S_i-K)1_{A_i}；min 同理（隨機數值檢查）
rng = np.random.default_rng(12)
for n_ in (2, 3, 5):
    S = rng.uniform(50, 150, size=(200_000, n_))
    K = 100.0
    mn = np.maximum(S.min(axis=1) - K, 0)
    mx = np.maximum(S.max(axis=1) - K, 0)
    am = S.argmin(axis=1)
    aM = S.argmax(axis=1)
    Si_min = S[np.arange(len(S)), am]
    Si_max = S[np.arange(len(S)), aM]
    sum_min = (Si_min - K) * (Si_min > K)    # B_i：S_i 是最小且 > K，各樣本只有一個 i
    sum_max = (Si_max - K) * (Si_max > K)
    assert np.allclose(mn, sum_min) and np.allclose(mx, sum_max)
print("3. 報酬拆解 Σ(S_i-K)1_{B_i}、Σ(S_i-K)1_{A_i}（p.5、p.15）通過，n=2,3,5")
# 機率拆解：Σ 1_{B_i} = 1{全部 > K}；Σ 1_{A_i} = 1{至少一個 > K}（p.12、p.22）
S = rng.uniform(50, 150, size=(200_000, 4))
assert np.all((S.min(axis=1) > 100) == ((S.argmin(axis=1) >= 0) & (S.min(axis=1) > 100)))
assert np.array_equal(S.min(axis=1) > 100, np.all(S > 100, axis=1))
assert np.array_equal(S.max(axis=1) > 100, np.any(S > 100, axis=1))
print("   事件拆解：∪B_i = {全部 > K}，∪A_i = {至少一個 > K} 通過")


# ======================= 封閉解 vs 蒙地卡羅 =======================
def make_cov(sig, rho):
    n_ = len(sig)
    return rho * np.outer(sig, sig) * (1 - np.eye(n_)) + np.diag(np.array(sig) ** 2)


def sigma_ji(sig, rho, j, i):
    return math.sqrt(sig[j] ** 2 + sig[i] ** 2 - 2 * rho[j, i] * sig[j] * sig[i])


def mvn_cdf(upper, corr):
    n_ = len(upper)
    if n_ == 1:
        return N(upper[0])
    return multivariate_normal(mean=np.zeros(n_), cov=corr, seed=0, maxpts=2_000_000, abseps=1e-10, releps=1e-10).cdf(np.array(upper))


def corr_Si(sig, rho, i, kind):
    """R_i 測度下，變數順序 (X_i, X_j for j≠i)。
    min：X_i=-W_i/√T，X_j=-U_j；max：X_i=-W_i/√T，X_j=+U_j。U_j=(σ_jW_j-σ_iW_i)/(σ_ji √T)。"""
    n_ = len(sig)
    others = [j for j in range(n_) if j != i]
    # 係數向量（對 W 的相關矩陣）
    C = rho.copy()
    vecs = []
    v = np.zeros(n_)
    v[i] = -1.0
    vecs.append(v)  # X_i = -W_i
    for j in others:
        v = np.zeros(n_)
        v[j] = sig[j] / sigma_ji(sig, rho, j, i)
        v[i] = -sig[i] / sigma_ji(sig, rho, j, i)
        vecs.append(-v if kind == "min" else v)
    V = np.array(vecs)
    cov_ = V @ C @ V.T
    d = np.sqrt(np.diag(cov_))
    return cov_ / np.outer(d, d), others


def closed_form(S0, K, r, sig, rho, T, kind, half_sign=-1):
    """half_sign=-1：本檔推導的版本（d*_{1,ji} = [ln(S_j/S_i) - ½σ_ji²T]/(σ_ji√T)）；
    half_sign=+1：簡報 p.6、p.16 照字面的版本（+½）。"""
    n_ = len(S0)
    total = 0.0
    for i in range(n_):
        Ci, others = corr_Si(sig, rho, i, kind)
        di = (math.log(S0[i] / K) + (r + 0.5 * sig[i] ** 2) * T) / (sig[i] * math.sqrt(T))
        up = [di]
        for j in others:
            sj_ = sigma_ji(sig, rho, j, i)
            dstar = (math.log(S0[j] / S0[i]) + half_sign * 0.5 * sj_**2 * T) / (sj_ * math.sqrt(T))
            up.append(dstar if kind == "min" else -dstar)
        total += S0[i] * mvn_cdf(up, Ci)
    d2 = [(math.log(S0[j] / K) + (r - 0.5 * sig[j] ** 2) * T) / (sig[j] * math.sqrt(T)) for j in range(n_)]
    if kind == "min":
        strike = mvn_cdf(d2, rho)                         # Q(全部 > K)
        return total - K * math.exp(-r * T) * strike
    strike = 1 - mvn_cdf([-x for x in d2], rho)            # Q(至少一個 > K)
    return total - K * math.exp(-r * T) * strike


def mc_price(S0, K, r, sig, rho, T, kind, n=2_000_000, seed=1):
    rng_ = np.random.default_rng(seed)
    n_ = len(S0)
    Lc = np.linalg.cholesky(rho)
    Z = rng_.standard_normal((n, n_)) @ Lc.T
    Z = np.concatenate([Z, -Z])
    ST = np.array(S0) * np.exp((r - 0.5 * np.array(sig) ** 2) * T + np.array(sig) * math.sqrt(T) * Z)
    m = ST.min(axis=1) if kind == "min" else ST.max(axis=1)
    pay = math.exp(-r * T) * np.maximum(m - K, 0)
    return pay.mean(), pay.std() / math.sqrt(len(pay))


def bs_call(S, K, r, s, T):
    d1 = (math.log(S / K) + (r + 0.5 * s**2) * T) / (s * math.sqrt(T))
    return S * N(d1) - K * math.exp(-r * T) * N(d1 - s * math.sqrt(T))


cases = {
    2: dict(S0=[100.0, 95.0], sig=[0.30, 0.20], rho=np.array([[1, 0.4], [0.4, 1]]), K=98.0),
    3: dict(S0=[100.0, 95.0, 105.0], sig=[0.30, 0.20, 0.25],
            rho=np.array([[1, 0.4, 0.2], [0.4, 1, -0.3], [0.2, -0.3, 1]]), K=100.0),
}
r, T = 0.04, 1.0
res = {}
for n_, c in cases.items():
    for kind in ("min", "max"):
        cf = closed_form(c["S0"], c["K"], r, c["sig"], c["rho"], T, kind)
        mc, se = mc_price(c["S0"], c["K"], r, c["sig"], c["rho"], T, kind)
        bad = closed_form(c["S0"], c["K"], r, c["sig"], c["rho"], T, kind, half_sign=+1)
        res[(n_, kind)] = (cf, mc, se, bad)
        print(f"n={n_} {kind}: 封閉解 {cf:.4f}，MC {mc:.4f}（標準誤 {se:.4f}），簡報 +½ 版 {bad:.4f}")
        assert abs(cf - mc) < 4 * se + 2e-3, (n_, kind)
print("4. 極小、極大值買權的封閉解（p.6、p.14、p.16、p.24，修正 ½ 的符號後）對蒙地卡羅通過")
for k, (cf, mc, se, bad) in res.items():
    if abs(bad - cf) > 4 * se + 2e-3:
        print(f"   簡報 +½ 的寫法在 n={k[0]} {k[1]} 與蒙地卡羅差 {bad-mc:+.4f}（遠大於標準誤），確定是簡報符號錯")

# Stulz：n=2 時 C_max + C_min = C(S1) + C(S2)（p.27–28）
c = cases[2]
cmx = closed_form(c["S0"], c["K"], r, c["sig"], c["rho"], T, "max")
cmn = closed_form(c["S0"], c["K"], r, c["sig"], c["rho"], T, "min")
ref = bs_call(c["S0"][0], c["K"], r, c["sig"][0], T) + bs_call(c["S0"][1], c["K"], r, c["sig"][1], T)
print(f"5. Stulz：C_max + C_min = {cmx + cmn:.6f}，C(S1)+C(S2) = {ref:.6f}")
assert abs(cmx + cmn - ref) < 1e-4
# 逐點：max(max-K,0)+max(min-K,0) = max(S1-K,0)+max(S2-K,0)
S = rng.uniform(50, 150, size=(500_000, 2))
lhs = np.maximum(S.max(axis=1) - 100, 0) + np.maximum(S.min(axis=1) - 100, 0)
rhs = np.maximum(S[:, 0] - 100, 0) + np.maximum(S[:, 1] - 100, 0)
assert np.allclose(lhs, rhs)
print("   到期日逐點恆等式（p.28）通過")

# 一階齊次與 Euler（p.26–27）
c = cases[2]
for kind in ("min", "max"):
    f = lambda S0, K: closed_form(list(S0), K, r, c["sig"], c["rho"], T, kind)
    S0 = np.array(c["S0"])
    K = c["K"]
    base = f(S0, K)
    assert abs(f(2.5 * S0, 2.5 * K) - 2.5 * base) < 1e-4 * base, "齊次"
    h = 1e-2
    deltas = []
    for i in range(2):
        up, dn = S0.copy(), S0.copy()
        up[i] += h
        dn[i] -= h
        deltas.append((f(up, K) - f(dn, K)) / (2 * h))
    dK = (f(S0, K + h) - f(S0, K - h)) / (2 * h)
    euler = sum(d * s for d, s in zip(deltas, S0)) + dK * K
    print(f"6. {kind}：Σ Δ_i S_i + Δ_K K = {euler:.5f}，C = {base:.5f}；Δ_i = {np.round(deltas, 4)}，Δ_K = {dK:.4f}")
    assert abs(euler - base) < 2e-3 * base
    assert all(d > 0 for d in deltas) and dK < 0
print("   一階齊次、Euler 定理、Δ_i > 0、Δ_K < 0（p.26–27）通過")

print("""
全部通過。簡報有誤處：
  p.6、p.14、p.16、p.24  i≠j 時的 d*_{1,ji} 寫 ln(S_j/S_i)+½σ_ji²T，應為 ln(S_j/S_i)-½σ_ji²T
                         （R_i 測度下 S_j/S_i 是 martingale，對數的漂移是 -½σ_ji²）。上面用蒙地卡羅證明 +½ 版會算錯。
  p.6                    i=j 那一行分母寫 σ_1，應為 σ_i（d_{2,j} 寫 σ_j 是對的）；前面的 S_i(T) 應為 S_i(0)。
  p.12、p.21、p.23       ln 裡的 S_i(T) 是 S_i(0)；p.21 第二個機率不等號方向寫反（> 應為 <）。
  p.11、p.17、p.20、p.25 的 Σ_1、Σ_2、Σ_n 矩陣符號：元素 ρ(X_i,X_j) 的正負和「min 與 max 相反」見上面 sympy 推出的公式，
                         簡報 min 與 max 用同一組矩陣，與推導不符。
""")
