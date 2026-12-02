"""第 8 章驗算共用的函數：到期時間 tau = T - t，d1(L)、d2(L)，以及各合約的價值。
所有價值公式都是簡報的公式（或習題 2 更正後的公式）；用蒙地卡羅和有限差分檢查。
"""
import math

import numpy as np
from scipy.stats import norm

n = norm.pdf
N = norm.cdf


def d1(S, L, r, s, tau):
    return (math.log(S / L) + (r + 0.5 * s**2) * tau) / (s * math.sqrt(tau))


def d2(S, L, r, s, tau):
    return d1(S, L, r, s, tau) - s * math.sqrt(tau)


def call(S, K, r, s, tau):
    return S * N(d1(S, K, r, s, tau)) - K * math.exp(-r * tau) * N(d2(S, K, r, s, tau))


def put(S, K, r, s, tau):
    return K * math.exp(-r * tau) * N(-d2(S, K, r, s, tau)) - S * N(-d1(S, K, r, s, tau))


def digital(S, K, r, s, tau, X=1.0):
    return X * math.exp(-r * tau) * N(d2(S, K, r, s, tau))


def deductible(S, K, H, r, s, tau):
    return S * N(d1(S, H, r, s, tau)) - K * math.exp(-r * tau) * N(d2(S, H, r, s, tau))


def mc_price(payoff, S, r, s, tau, nsim=4_000_000, seed=11):
    """風險中立蒙地卡羅，對偶變數。回傳 (價格, 標準誤)。"""
    rng = np.random.default_rng(seed)
    Z = rng.standard_normal(nsim)
    Z = np.concatenate([Z, -Z])
    ST = S * np.exp((r - 0.5 * s**2) * tau + s * math.sqrt(tau) * Z)
    v = math.exp(-r * tau) * payoff(ST)
    return v.mean(), v.std() / math.sqrt(len(v))


def fd_r(price, r, h=1e-5):
    return (price(r + h) - price(r - h)) / (2 * h)


def fd_theta(price_of_tau, tau, h=1e-5):
    """theta = dC/dt = -dC/dtau（到期日 T 固定，t 往前走）。"""
    return -(price_of_tau(tau + h) - price_of_tau(tau - h)) / (2 * h)


def m_t(S, L, r, s, tau):
    """d2(L) 對 t 的偏微分：[ln(S/L) - (r - s^2/2) tau] / (2 s tau^{3/2})。"""
    return (math.log(S / L) - (r - 0.5 * s**2) * tau) / (2 * s * tau**1.5)
