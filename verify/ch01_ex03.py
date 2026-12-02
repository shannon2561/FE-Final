"""ch01 習題 3：N 期歐式買權封閉式
C = e^{-rT} * sum_j C(N,j) q^j (1-q)^(N-j) max(S0 u^j d^(N-j) - K, 0)
與逐步倒推比對；並檢查簡報 2.5 的數字、換成股票測度 q' = q u e^{-r dt} 的等價寫法。
"""
import math
import random

import sympy as sp

# ---- 符號：從 N=2 展開，確認和簡報 p.40 的 f = e^{-2r dt}[p^2 f_uu + 2q(1-q) f_ud + (1-q)^2 f_dd] 一致
q, r, dt, fuu, fud, fdd, fu, fd = sp.symbols("q r dt f_uu f_ud f_dd f_u f_d")
f_u = sp.exp(-r * dt) * (q * fuu + (1 - q) * fud)
f_d = sp.exp(-r * dt) * (q * fud + (1 - q) * fdd)
f = sp.exp(-r * dt) * (q * f_u + (1 - q) * f_d)
target = sp.exp(-2 * r * dt) * (q**2 * fuu + 2 * q * (1 - q) * fud + (1 - q) ** 2 * fdd)
assert sp.simplify(f - target) == 0
print("符號：兩期倒推 = e^{-2r dt}[q²f_uu + 2q(1-q)f_ud + (1-q)²f_dd] 通過")

# 一般 N：用 sympy 對 N=1..6 驗證二項係數權重（以符號 payoff 表示）
for N in range(1, 7):
    pay = sp.symbols(f"g0:{N+1}")      # g_j = 到期上漲 j 次的報酬
    vals = list(pay)
    for step in range(N, 0, -1):
        vals = [sp.exp(-r * dt) * (q * vals[j + 1] + (1 - q) * vals[j]) for j in range(step)]
    closed = sp.exp(-N * r * dt) * sum(sp.binomial(N, j) * q**j * (1 - q) ** (N - j) * pay[j] for j in range(N + 1))
    assert sp.expand(vals[0] - closed) == 0
print("符號：N = 1..6 倒推結果 = 二項分配加權平均再折現，通過")

# ---- 數值：隨機參數
def backward(S0, K, r, sigma, T, N, call=True):
    dt = T / N
    u = math.exp(sigma * math.sqrt(dt)); d = 1 / u
    qq = (math.exp(r * dt) - d) / (u - d)
    vals = [max((S0 * u**j * d ** (N - j) - K) * (1 if call else -1), 0) for j in range(N + 1)]
    for step in range(N, 0, -1):
        vals = [math.exp(-r * dt) * (qq * vals[j + 1] + (1 - qq) * vals[j]) for j in range(step)]
    return vals[0]


def closed(S0, K, r, sigma, T, N):
    dt = T / N
    u = math.exp(sigma * math.sqrt(dt)); d = 1 / u
    qq = (math.exp(r * dt) - d) / (u - d)
    tot = sum(math.comb(N, j) * qq**j * (1 - qq) ** (N - j) * max(S0 * u**j * d ** (N - j) - K, 0) for j in range(N + 1))
    return math.exp(-r * T) * tot


def closed_stock_measure(S0, K, r, sigma, T, N):
    # C = S0 * P(J>=a; q') - K e^{-rT} * P(J>=a; q)，q' = q u e^{-r dt}
    dt = T / N
    u = math.exp(sigma * math.sqrt(dt)); d = 1 / u
    qq = (math.exp(r * dt) - d) / (u - d)
    qp = qq * u * math.exp(-r * dt)
    a = next((j for j in range(N + 1) if S0 * u**j * d ** (N - j) > K), N + 1)
    tail = lambda p: sum(math.comb(N, j) * p**j * (1 - p) ** (N - j) for j in range(a, N + 1))
    return S0 * tail(qp) - K * math.exp(-r * T) * tail(qq)


random.seed(3)
for _ in range(30):
    S0 = random.uniform(30, 120); K = random.uniform(30, 120)
    r = random.uniform(0.0, 0.08); sig = random.uniform(0.1, 0.5); T = random.uniform(0.2, 2); N = random.randint(1, 60)
    a, b, c = backward(S0, K, r, sig, T, N), closed(S0, K, r, sig, T, N), closed_stock_measure(S0, K, r, sig, T, N)
    assert abs(a - b) < 1e-9 and abs(a - c) < 1e-9, (a, b, c)
print("隨機 30 組參數：逐步倒推 = 封閉式 = 股票測度寫法，通過")

# 簡報 2.5 的例子（S0=20，u=1.1，d=0.9，r=12%，每期 0.25 年，K=21，兩期）
S0, K, r, u, d, dt = 20, 21, 0.12, 1.1, 0.9, 0.25
qq = (math.exp(r * dt) - d) / (u - d)
fD, fE, fF = max(S0*u*u-K, 0), max(S0*u*d-K, 0), max(S0*d*d-K, 0)
fB = math.exp(-r*dt)*(qq*fD+(1-qq)*fE); fC = math.exp(-r*dt)*(qq*fE+(1-qq)*fF); fA = math.exp(-r*dt)*(qq*fB+(1-qq)*fC)
print(f"q={qq:.4f}, fB={fB:.4f}, fA={fA:.4f}")
# 精確 fB=2.0256, fA=1.2822；簡報 2.0257 / 1.2823 用的是四捨五入的 q=0.6523
assert abs(qq - 0.6523) < 5e-5 and abs(fB - 2.0257) < 1.5e-4 and abs(fA - 1.2823) < 1.5e-4
qr = 0.6523
fBr = math.exp(-r*dt)*(qr*fD+(1-qr)*fE); fAr = math.exp(-r*dt)*(qr*fBr+(1-qr)*0)
assert round(fBr, 4) == 2.0257 and round(fAr, 4) == 1.2823
fA_closed = math.exp(-2*r*dt)*(qq**2*fD + 2*qq*(1-qq)*fE + (1-qq)**2*fF)
assert abs(fA_closed - fA) < 1e-12
print("簡報 2.5 兩期例子 1.2823 與封閉式相同，通過")
print("ch01 習題 3 驗算：通過")
