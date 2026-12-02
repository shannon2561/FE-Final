"""ch01 習題 1：兩期二元樹，歐式賣權。S0=50, u=1.2, d=0.8, K=52, 每期 1 年, r=5%。
簡報答案：A=4.1923, B=1.4147, C=9.4636。
sympy 精確式 + 用「複製投資組合」獨立再算一次（不靠風險中立機率）。
"""
import sympy as sp

r, K, S0, u, d = sp.Rational(5, 100), 52, 50, sp.Rational(6, 5), sp.Rational(4, 5)
q = (sp.exp(r) - d) / (u - d)
print("q =", sp.N(q, 8))
assert 0 < q < 1 and abs(float(q) - 0.6282) < 1e-4

ST = {"D": S0 * u * u, "E": S0 * u * d, "F": S0 * d * d}
PT = {k: max(K - v, 0) for k, v in ST.items()}
assert PT == {"D": 0, "E": 4, "F": 20}


def back(fu, fd):
    return sp.exp(-r) * (q * fu + (1 - q) * fd)


B = back(PT["D"], PT["E"])
C = back(PT["E"], PT["F"])
A = back(B, C)
print("B =", sp.N(B, 8), " C =", sp.N(C, 8), " A =", sp.N(A, 8))
# 精確值：B=1.41475, C=9.46393, A=4.19265。簡報的 1.4147 / 9.4636 / 4.1923 是 q 先四捨五入成 0.6282 再算的結果
assert abs(float(B) - 1.41475) < 5e-6 and abs(float(C) - 9.46393) < 5e-6 and abs(float(A) - 4.19265) < 5e-6
qr = sp.Rational(6282, 10000)
def back_r(fu, fd): return sp.exp(-r) * (qr * fu + (1 - qr) * fd)
Br, Cr = back_r(0, 4), back_r(4, 20); Ar = back_r(Br, Cr)
print("q 四捨五入成 0.6282 時：", [round(float(x), 4) for x in (Ar, Br, Cr)])
assert [round(float(x), 4) for x in (Ar, Br, Cr)] == [4.1923, 1.4147, 9.4636]
print("簡報數字是用四捨五入的 q 算的，差在小數第 4 位，四捨五入到小數第 2 位一致")

# 一次算到底：A = e^{-2r} [q^2*0 + 2q(1-q)*4 + (1-q)^2*20]
A2 = sp.exp(-2 * r) * (q**2 * 0 + 2 * q * (1 - q) * 4 + (1 - q) ** 2 * 20)
assert sp.simplify(A - A2) == 0
print("兩期合成一個式子：通過")

# 獨立驗證：用複製投資組合（Delta 股票 + 銀行存款）從終點倒推
def replicate(Su, Sd, fu, fd):
    delta = (fu - fd) / (Su - Sd)
    bank = (fu - delta * Su) * sp.exp(-r)   # 現在要存的錢
    return delta, bank


def price_by_replication(S, fu, fd):
    delta, bank = replicate(S * u, S * d, fu, fd)
    return delta * S + bank


B_rep = price_by_replication(S0 * u, PT["D"], PT["E"])
C_rep = price_by_replication(S0 * d, PT["E"], PT["F"])
A_rep = price_by_replication(S0, B_rep, C_rep)
assert abs(float(A_rep - A)) < 1e-12 and abs(float(B_rep - B)) < 1e-12 and abs(float(C_rep - C)) < 1e-12
print("複製投資組合（不用 q）得到同樣的 A, B, C：通過")

# 賣權的 Delta 為負
dA, _ = replicate(S0 * u, S0 * d, B, C)
print("Delta(A) =", sp.N(dA, 6))
assert dA < 0

# 買賣權平價：C_call - P = S0 - K e^{-2r}
call = {k: max(v - K, 0) for k, v in ST.items()}
Bc = back(call["D"], call["E"]); Cc = back(call["E"], call["F"]); Ac = back(Bc, Cc)
assert abs(float(Ac - A - (S0 - K * sp.exp(-2 * r)))) < 1e-12
print("同一棵樹的買權 =", sp.N(Ac, 6), "；買賣權平價 C - P = S0 - K e^(-rT) 成立")
print("ch01 習題 1 驗算：通過")
