"""產生 ch02 習題 1–3 和它們用到的新概念頁（用 yaml.safe_dump，避免手寫反斜線出錯）。
這是一次性的產生腳本；產生之後 YAML 就是正本，以後直接改 YAML。"""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
C = ROOT / "content"


class Lit(str):
    pass


yaml.SafeDumper.add_representer(Lit, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", str(s), style="|"))


def dump(path, obj):
    path.write_text(yaml.safe_dump(obj, allow_unicode=True, sort_keys=False, width=10000, default_flow_style=False), encoding="utf-8")


def T(frm, to, why):
    return {"from": frm, "to": to, "why": why}


def concept(id, title, level, summary, keywords, body, links):
    dump(C / "concepts" / f"{id}.yaml", {"id": id, "title": title, "level": level, "summary": summary, "keywords": keywords, "body": Lit(body.strip() + "\n"), "links": links})


# ---------------- concepts ----------------
concept("wiener-process", "Wiener 過程（Brownian 運動）", "研究所", "股價隨機部分的基本積木：每一小段的增量是平均 0、變異數等於時間長度的常態分配，不同時段互相獨立。",
        ["Wiener process", "Brownian motion", "布朗運動", "independent increments"],
        r"""
        在長度 $\Delta t$ 的一小段時間內，

        $$\Delta z = \varepsilon\sqrt{\Delta t}, \qquad \varepsilon \sim N(0,1)$$

        所以 $\Delta z \sim N(0, \Delta t)$：平均 0，變異數 $\Delta t$。

        兩個不重疊的時段，增量互相獨立（相關為 0）。把 $[0,T]$ 切成很多小段，總增量 $z_T - z_0$ 就是各小段增量相加。
        """, ["standard-normal", "variance", "sum-of-pieces"])
concept("standard-normal", "標準常態分配", "高中", "平均 0、變異數 1 的鐘形分配，記作 N(0,1)。",
        ["標準常態分配", "standard normal distribution", "N(0,1)", "z-score"],
        r"""
        $\varepsilon \sim N(0,1)$ 表示：

        - 平均數 $E(\varepsilon) = 0$
        - 變異數 $\mathrm{Var}(\varepsilon) = 1$

        一般常態分配 $N(\mu, \sigma^2)$ 的平均是 $\mu$、變異數是 $\sigma^2$。標準常態是 $\mu = 0$、$\sigma = 1$ 的特例。
        """, ["arithmetic-mean", "variance"])
concept("expectation-linearity", "期望值的線性性質", "大學", "和的期望值等於期望值的和；常數可以提到期望值外面。",
        ["linearity of expectation", "期望值線性", "expected value properties"],
        r"""
        $$E(X + Y) = E(X) + E(Y), \qquad E(cX) = c\,E(X)$$

        不需要 $X$、$Y$ 獨立。所以

        $$E\Big(\sum_{i=1}^{n} c\,X_i\Big) = c\sum_{i=1}^{n} E(X_i)$$

        期望值就是「平均數」的推廣，這兩條跟 $\frac{x_1 + x_2}{2}$ 的算法一致。
        """, ["arithmetic-mean"])
concept("variance-properties", "變異數的性質", "大學", "常數乘進去要平方；互相獨立的變數，變異數可以直接相加。",
        ["properties of variance", "variance of a sum", "變異數可加性", "independent random variables"],
        r"""
        $$\mathrm{Var}(cX) = c^2\,\mathrm{Var}(X)$$

        若 $X_1, \dots, X_n$ 互相獨立：

        $$\mathrm{Var}\Big(\sum_{i=1}^{n} X_i\Big) = \sum_{i=1}^{n}\mathrm{Var}(X_i)$$

        不獨立時要多加共變異數的項。例：$\mathrm{Var}(\sqrt{\Delta t}\,\varepsilon) = \Delta t\,\mathrm{Var}(\varepsilon)$。
        """, ["variance", "covariance-correlation"])
concept("sum-of-pieces", "分段加總", "國中", "一段總變化，等於切成很多小段後每段變化相加。",
        ["分段加總", "summation notation", "sigma notation", "telescoping sum"],
        r"""
        從 $0$ 走到 $T$，可以先走到 $t_1$，再走到 $t_2$，一直走到 $t_n = T$。總共走的距離是每一小段相加：

        $$(t_n - t_0) = \sum_{i=1}^{n}(t_i - t_{i-1})$$

        $\sum$ 是「加起來」的符號。若每段一樣長 $\Delta t$，共 $n$ 段，總長 $n\Delta t = T$。
        """, [])
concept("conditional-normal", "聯合常態的條件期望與變異數", "研究所", "兩個一起服從常態的變數，知道其中一個的值，另一個的平均和變異數有固定公式。",
        ["conditional distribution of multivariate normal", "conditional expectation", "條件期望值", "Brownian bridge"],
        r"""
        若 $(X, Y)$ 聯合常態，則在 $Y = y$ 的條件下，

        $$E(X \mid Y = y) = E(X) + \frac{\mathrm{Cov}(X,Y)}{\mathrm{Var}(Y)}\big(y - E(Y)\big)$$

        $$\mathrm{Var}(X \mid Y = y) = \mathrm{Var}(X) - \frac{\mathrm{Cov}(X,Y)^2}{\mathrm{Var}(Y)}$$

        直觀：相關越高，知道 $Y$ 就能多猜準 $X$，剩下的不確定（變異數）就越小。
        """, ["covariance-correlation", "variance", "arithmetic-mean"])
concept("fraction-common-denominator", "分數通分", "國中", "分母不同的分數要先通分再加減。",
        ["通分", "common denominator", "adding fractions"],
        r"""
        $$t - \frac{t^2}{s} = \frac{ts}{s} - \frac{t^2}{s} = \frac{ts - t^2}{s} = \frac{t(s-t)}{s}$$

        把整數 $t$ 寫成 $\frac{ts}{s}$，分母就跟 $\frac{t^2}{s}$ 一樣，分子再相減。最後把分子的公因數 $t$ 提出來。
        """, ["combine-terms"])
concept("normal-fourth-moment", "常態分配的四次動差", "大學", "N(0, σ²) 的四次方期望值是 3σ⁴，所以平方的變異數是 2σ⁴。",
        ["fourth moment of normal distribution", "Isserlis theorem", "kurtosis", "常態分配四次動差"],
        r"""
        若 $Z \sim N(0, \sigma^2)$：

        $$E(Z^2) = \sigma^2, \qquad E(Z^4) = 3\sigma^4$$

        所以

        $$\mathrm{Var}(Z^2) = E(Z^4) - \big(E(Z^2)\big)^2 = 3\sigma^4 - \sigma^4 = 2\sigma^4$$

        對 Wiener 增量 $\Delta B \sim N(0,\Delta t)$：$\mathrm{Var}\big((\Delta B)^2\big) = 2(\Delta t)^2$。
        """, ["variance", "standard-normal"])
concept("inequality-bounding", "放大成最大值", "國中", "每一項都不超過最大值，加起來就不超過「最大值乘項數」。",
        ["bounding a sum", "不等式放大", "upper bound"],
        r"""
        若每個 $a_i \le M$，則 $\sum a_i \le M \cdot n$。

        本題：每一小段長度 $\Delta t_i \le \delta_n$（最長的那一段），所以

        $$\sum_i (\Delta t_i)^2 = \sum_i \Delta t_i \cdot \Delta t_i \le \delta_n \sum_i \Delta t_i$$

        例：$1^2 + 2^2 + 3^2 = 14 \le 3\times(1+2+3) = 18$。
        """, ["sum-of-pieces"])
concept("variance-zero-converges", "變異數趨近 0 就趨近平均數", "大學", "平均數固定為 m、變異數趨近 0 的隨機變數，會趨近常數 m。",
        ["convergence in mean square", "Chebyshev inequality", "切比雪夫不等式", "均方收斂", "L2 convergence"],
        r"""
        若 $E(Q_n) = m$，且 $\mathrm{Var}(Q_n) \to 0$，則 $Q_n$ 以均方收斂到常數 $m$：

        $$E\big[(Q_n - m)^2\big] = \mathrm{Var}(Q_n) \to 0$$

        切比雪夫不等式：$P(|Q_n - m| > \epsilon) \le \dfrac{\mathrm{Var}(Q_n)}{\epsilon^2} \to 0$。
        也就是說，$Q_n$ 離 $m$ 很遠的機率會變得任意小。
        """, ["variance"])

# ---------------- exercises ----------------
dump(C / "ch02" / "ex01.yaml", {
    "id": "ch02-ex01", "chapter": "ch02", "source": "2 股價動態過程及Ito定理.pdf p.15 習題1", "title": "Wiener 過程在 [0,T] 的期望值與變異數",
    "problem": Lit("在 $[0,T]$ 時間下，令 $\\Delta z_T = z_T - z_0$，證明\n\n- $E(\\Delta z_T) = 0$\n- $\\mathrm{Var}(\\Delta z_T) = T$\n"),
    "answer": "E(\\Delta z_T)=0,\\quad \\mathrm{Var}(\\Delta z_T)=T",
    "steps": [
        {"id": "s1", "title": "把 [0,T] 切成 n 小段", "from": r"\fa{1}{\Delta z_T = z_T - z_0}",
         "to": r"\fb{1}{\sum_{i=1}^{n}\Delta z_i},\quad \fb{2}{\Delta z_i=\varepsilon_i\sqrt{\Delta t}},\quad n\Delta t = T",
         "terms": [T([1], [1], "sum-of-pieces"), T([1], [2], "wiener-process")],
         "narration": "把 0 到 T 切成 n 段，每段長 Δt。總增量就是每一段的增量相加，每一段的增量是 ε 乘根號 Δt。", "added": True},
        {"id": "s2", "title": "期望值", "from": r"\fa{1}{E(\Delta z_T)} = \fa{2}{E\Big(\sum_{i=1}^{n}\varepsilon_i\sqrt{\Delta t}\Big)}",
         "to": r"\fb{1}{\sqrt{\Delta t}\sum_{i=1}^{n}E(\varepsilon_i)} = \fb{2}{0}",
         "terms": [T([2], [1], "expectation-linearity"), T([2], [2], "standard-normal")],
         "narration": "期望值可以把根號 Δt 提出來，再逐項取期望值。每個 ε 的平均是 0，所以全部加起來也是 0。"},
        {"id": "s3", "title": "變異數", "from": r"\fa{1}{\mathrm{Var}(\Delta z_T)} = \fa{2}{\mathrm{Var}\Big(\sum_{i=1}^{n}\varepsilon_i\sqrt{\Delta t}\Big)}",
         "to": r"\fb{1}{\sum_{i=1}^{n}\Delta t\,\mathrm{Var}(\varepsilon_i)} = \fb{2}{n\,\Delta t} = \fb{3}{T}",
         "terms": [T([2], [1], "variance-properties"), T([2], [2], "standard-normal"), T([2], [3], "combine-terms")],
         "narration": "每一段互相獨立，所以變異數可以直接相加；根號 Δt 提出來要平方，變成 Δt。每個 ε 的變異數是 1，n 乘 Δt 就是 T。"},
    ]})

dump(C / "ch02" / "ex02.yaml", {
    "id": "ch02-ex02", "chapter": "ch02", "source": "2 股價動態過程及Ito定理.pdf p.16 習題2", "title": "Wiener 過程的性質與條件分配",
    "problem": Lit("證明 Wiener 過程在隨機漫步下的性質：\n\n- $E(\\Delta z_t) = 0$，$\\mathrm{Var}(\\Delta z_t) = \\Delta t$\n- 設 $X$ 為標準 Brownian 運動，$t < s$，求 $E(X_t \\mid X_s = B)$ 和 $\\mathrm{Var}(X_t \\mid X_s = B)$\n"),
    "answer": "E(X_t\\mid X_s=B)=\\frac{t}{s}B,\\quad \\mathrm{Var}(X_t\\mid X_s=B)=\\frac{t(s-t)}{s}",
    "steps": [
        {"id": "s1", "title": "增量的期望值和變異數", "from": r"\fa{1}{\Delta z_t=\varepsilon_t\sqrt{\Delta t}}",
         "to": r"\fb{1}{E(\Delta z_t)=\sqrt{\Delta t}\,E(\varepsilon_t)=0},\quad \fb{2}{\mathrm{Var}(\Delta z_t)=\Delta t\,\mathrm{Var}(\varepsilon_t)=\Delta t}",
         "terms": [T([1], [1], "expectation-linearity"), T([1], [2], "variance-properties")],
         "narration": "ε 的平均是 0，變異數是 1。常數乘進去，平均還是 0，變異數多乘一個 Δt。"},
        {"id": "s2", "title": "X_t 和 X_s 的共變異數", "from": r"\fa{1}{X_s = X_t + (X_s - X_t)}",
         "to": r"\fb{1}{\mathrm{Cov}(X_t, X_s) = \mathrm{Var}(X_t) = t}",
         "terms": [T([1], [1], "covariance-correlation")],
         "narration": "X_s 等於 X_t 加上後面那一段增量。後面那段跟 X_t 獨立，共變異數是零，所以 X_t 和 X_s 的共變異數就是 X_t 自己的變異數，等於 t。", "added": True},
        {"id": "s3", "title": "條件期望值", "from": r"\fa{1}{E(X_t\mid X_s=B)} = \fa{2}{E(X_t)+\frac{\mathrm{Cov}(X_t,X_s)}{\mathrm{Var}(X_s)}\big(B-E(X_s)\big)}",
         "to": r"\fb{1}{0 + \frac{t}{s}(B - 0)} = \fb{2}{\frac{t}{s}B}",
         "terms": [T([2], [1], "conditional-normal"), T([2], [2], "combine-terms")],
         "narration": "兩個都是平均 0 的常態，共變異數 t，X_s 的變異數是 s。代進公式，條件期望值是 t 除以 s 乘 B。"},
        {"id": "s4", "title": "條件變異數", "from": r"\fa{1}{\mathrm{Var}(X_t\mid X_s=B)} = \fa{2}{\mathrm{Var}(X_t) - \frac{\mathrm{Cov}(X_t,X_s)^2}{\mathrm{Var}(X_s)}}",
         "to": r"\fb{1}{t - \frac{t^2}{s}} = \fb{2}{\frac{t(s-t)}{s}}",
         "terms": [T([2], [1], "conditional-normal"), T([2], [2], "fraction-common-denominator")],
         "narration": "條件變異數是 t 減掉 t 平方除以 s。通分以後是 t 乘 s 減 t，再除以 s。知道 s 時刻的值，t 時刻的不確定性就縮小了。"},
    ]})

dump(C / "ch02" / "ex03.yaml", {
    "id": "ch02-ex03", "chapter": "ch02", "source": "2 股價動態過程及Ito定理.pdf p.17 習題3", "title": "Brownian 運動的二次變異等於 t",
    "problem": Lit("請證明 Brownian 運動在 $[0,t]$ 的二次變異為 $t$：\n\n$$[B,B](t) = \\lim \\sum_{i=1}^{n}\\big|B(t_i^n) - B(t_{i-1}^n)\\big|^2 = t$$\n\n其中 $\\{t_i^n\\}$ 是 $[0,t]$ 的切割，最長的一段 $\\delta_n \\to 0$。\n"),
    "answer": "[B,B](t) = t",
    "steps": [
        {"id": "s1", "title": "二次變異的期望值", "from": r"\fa{1}{Q_n=\sum_{i=1}^{n}\big(B(t_i)-B(t_{i-1})\big)^2}",
         "to": r"E(Q_n) = \fb{1}{\sum_{i=1}^{n}E\big[(\Delta B_i)^2\big]} = \fb{2}{\sum_{i=1}^{n}\Delta t_i} = \fb{3}{t}",
         "terms": [T([1], [1], "expectation-linearity"), T([1], [2], "variance"), T([1], [3], "sum-of-pieces")],
         "narration": "每一段增量的平均是 0，所以增量平方的期望值就是變異數，等於這一段的長度。所有小段長度加起來是 t。"},
        {"id": "s2", "title": "二次變異的變異數", "from": r"\fa{1}{\mathrm{Var}(Q_n)} = \fa{2}{\sum_{i=1}^{n}\mathrm{Var}\big((\Delta B_i)^2\big)}",
         "to": r"\fb{1}{\sum_{i=1}^{n}2(\Delta t_i)^2} \le \fb{2}{2\delta_n\sum_{i=1}^{n}\Delta t_i} = \fb{3}{2\delta_n t}",
         "terms": [T([2], [1], "normal-fourth-moment"), T([2], [2], "inequality-bounding"), T([2], [3], "sum-of-pieces")],
         "narration": "不同時段獨立，變異數相加。每一項是增量平方的變異數，等於 2 乘 Δt 平方。再把其中一個 Δt 換成最長的那一段 δ，就能提出來，剩下的 Δt 加起來是 t。", "added": True},
        {"id": "s3", "title": "趨近到 t", "from": r"\fa{1}{\mathrm{Var}(Q_n)\le 2\delta_n t \to 0}",
         "to": r"\fb{1}{Q_n \to t}",
         "terms": [T([1], [1], "variance-zero-converges")],
         "narration": "切得越細，δ 趨近 0，二次變異的變異數就趨近 0。平均數固定是 t，所以二次變異就趨近 t。這就是 dz 的平方等於 dt 的來源。"},
    ]})
print("generated")
