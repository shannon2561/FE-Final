"""ch03 課程講解：BS 公式的 Greeks（簡報 p.20–28）與 p.19 的賣權公式，用 sympy 對導數逐一驗證。"""
import mpmath as mp
import sympy as sp

mp.mp.dps = 40
t, T, S, K, r, sg = sp.symbols("t T S K r sigma", positive=True)
tau = T - t
d1 = (sp.log(S / K) + (r + sg**2 / 2) * tau) / (sg * sp.sqrt(tau))
d2 = d1 - sg * sp.sqrt(tau)
Phi = lambda x: (1 + sp.erf(x / sp.sqrt(2))) / 2
n = lambda x: sp.exp(-x**2 / 2) / sp.sqrt(2 * sp.pi)
C = S * Phi(d1) - K * sp.exp(-r * tau) * Phi(d2)
P = K * sp.exp(-r * tau) * Phi(-d2) - S * Phi(-d1)

claims = {
    "delta = N(d1)": (sp.diff(C, S), Phi(d1)),
    "gamma = n(d1)/(S sigma sqrt(tau))": (sp.diff(C, S, 2), n(d1) / (S * sg * sp.sqrt(tau))),
    "vega = S sqrt(tau) n(d1)": (sp.diff(C, sg), S * sp.sqrt(tau) * n(d1)),
    "rho = K tau e^{-r tau} N(d2)": (sp.diff(C, r), K * tau * sp.exp(-r * tau) * Phi(d2)),
    "theta = -S sigma n(d1)/(2 sqrt(tau)) - r K e^{-r tau} N(d2)": (sp.diff(C, t), -S * sg * n(d1) / (2 * sp.sqrt(tau)) - r * K * sp.exp(-r * tau) * Phi(d2)),
    "賣權 = 買權 - S + K e^{-r tau}（買賣權平價）": (P, C - S + K * sp.exp(-r * tau)),
}
import random
random.seed(5)
for name, (lhs, rhs) in claims.items():
    f = sp.lambdify((t, T, S, K, r, sg), lhs - rhs, "mpmath")
    worst = 0
    for _ in range(20):
        v = [mp.mpf(random.uniform(a, b)) for a, b in ((0, .8), (1, 2), (40, 160), (40, 160), (0, .1), (.1, .6))]
        worst = max(worst, abs(f(*v)))
    print(f"{name}: 最大差 {mp.nstr(worst, 3)}")
    assert worst < 1e-30
# 賣權 = 把 S,K,d1,d2 換成 -S,-K,-d1,-d2 後的買權公式，簡報 p.19 的寫法
print("簡報 p.20、22、23、25、27 的結果與 p.19 賣權公式：通過")
# 簡報 p.4 的 Rho 寫成 K(T-t) e^{-r(T-t)} N(d2) 與上面同一式；p.26 證明裡的「方括號 = 0」：
# S - K e^{-r tau} e^{d1 sigma sqrt(tau) - sigma^2 tau/2} = 0
expr = S - K * sp.exp(-r * tau) * sp.exp(d1 * sg * sp.sqrt(tau) - sg**2 * tau / 2)
f = sp.lambdify((t, T, S, K, r, sg), expr, "mpmath")
assert abs(f(*[mp.mpf(x) for x in (0.2, 1.3, 88, 101, 0.03, 0.27)])) < 1e-30
print("證明 delta、rho 時出現的括號 S - K e^{-rτ} e^{d1σ√τ-σ²τ/2} = 0：通過")
print("ch03 課程講解驗算：通過")
