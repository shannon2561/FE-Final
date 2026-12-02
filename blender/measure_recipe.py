"""Measure body ratios (shoulder width, torso, leg, arm) for MakeHuman morph target recipes. Run with shorts-editor venv."""
import sys, json
from pathlib import Path
import numpy as np
SE = Path("C:/Users/johnn/shorts-editor"); sys.path.insert(0, str(SE / "scripts"))
from human3d import load_mesh, morph, Rig, tris_of, TARGETS
mesh, groups = load_mesh()
want = {"asian-male-old": 0.8, "asian-male-young": 0.2, "universal-male-old-averagemuscle-minweight": 0.6,
        "universal-male-old-averagemuscle-averageweight": 0.3, "universal-male-young-averagemuscle-minweight": 0.2}
rig = Rig(groups)
tris = tris_of(groups["body"]); used = np.unique(tris)

def joint_of(base, n):
    info = rig.bones[n]["head"]
    return base[info["vertex_index"]] if "vertex_index" in info else rig.joint(base, n)

def measure(extra):
    base = morph(mesh, {**{k: v for k, v in want.items() if k in TARGETS}, **extra})
    V = base[used]; h = V[:, 1].max() - V[:, 1].min(); sc = 1.70 / h; foot = V[:, 1].min()
    J = lambda n: joint_of(base, n)
    sh = np.linalg.norm(J("upperarm01.L") - J("upperarm01.R")) * sc
    hipL, hipR = J("upperleg01.L"), J("upperleg01.R"); hip = np.linalg.norm(hipL - hipR) * sc
    leg = (np.linalg.norm(hipL - J("lowerleg01.L")) + np.linalg.norm(J("lowerleg01.L") - J("foot.L"))) * sc
    tor = np.linalg.norm((J("upperarm01.L") + J("upperarm01.R")) / 2 - (hipL + hipR) / 2) * sc
    arm = (np.linalg.norm(J("upperarm01.L") - J("lowerarm01.L")) + np.linalg.norm(J("lowerarm01.L") - J("wrist.L"))) * sc
    return dict(sh=sh, hip=hip, tor=tor, leg=leg, arm=arm, sh_leg=sh / leg, tor_leg=tor / leg, arm_leg=arm / leg, hip_sh=hip / sh,
                hip_h=(hipL[1] - foot) * sc, shoulder_h=((J("upperarm01.L")[1] + J("upperarm01.R")[1]) / 2 - foot) * sc)

if __name__ == "__main__":
    for label, ex in json.loads(sys.argv[1]).items():
        m = measure(ex)
        print(f"{label:28s} sh/leg {m['sh_leg']:.3f} tor/leg {m['tor_leg']:.3f} arm/leg {m['arm_leg']:.3f} hip/sh {m['hip_sh']:.2f}  hip_h {m['hip_h']:.3f} sh_h {m['shoulder_h']:.3f}")
