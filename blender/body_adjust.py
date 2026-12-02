"""Body proportions and suit fit for the teacher, measured from his photos (授課照.jpg and 儀態影片.mp4, MediaPipe Pose).

What the photos say, compared with the MakeHuman body we started from (all ratios of the same person in one frame, so they do not depend on the camera distance):
  shoulder width / leg length   0.40-0.44 in the front-facing frames  (body: 0.435; with the legs below, 0.457)  -> shoulders and hips about 6 % narrower
  torso length / leg length     0.65-0.73                              (body: 0.564)                           -> torso about 8 % longer, legs about 4.6 % shorter, total height unchanged
Everything is one smooth warp applied to the body, the suit, the shoes and the bone heads, so the skinning stays consistent.
The suit is then tailored: the ease between the cloth and the body is reduced (waist, hem, sleeves, trousers) so it hugs a slim man instead of hanging like a sack.
"""
import numpy as np

LEG_K = 0.954          # hip-to-floor scale
HIP_H = 0.884          # m, hip joint height of the original body
SH_H = 1.347           # m, shoulder height of the original body
WIDTH_K = 0.94         # shoulders / hips
ARM_FREE = (0.17, 0.26)  # |x| range over which the vertical stretch of the torso fades out, so the arms keep their length


def _sstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Warp:
    def __init__(self, V):
        self.SCALE = 1.70 / (V[:, 1].max() - V[:, 1].min())
        self.FOOT = V[:, 1].min()
        torso_k = 1.0 + (HIP_H * (1 - LEG_K)) / (SH_H - HIP_H) * 1.0     # what the torso gains so that hip-to-shoulder + hip-to-floor stays the same
        self.torso_k = torso_k
        self.hip_new = HIP_H * LEG_K
        self.sh_new = self.hip_new + (SH_H - HIP_H) * torso_k
        self.up_shift = self.sh_new - SH_H

    def height(self, h, ax):
        """new height for old height h (m, feet = 0) at lateral distance ax (m); the torso stretch fades out over the arms"""
        legs = h * LEG_K
        torso = self.hip_new + (h - HIP_H) * self.torso_k
        above = h + self.up_shift
        stretched = np.where(h < HIP_H, legs, np.where(h < SH_H, torso, above))
        w = 1 - _sstep((ax - ARM_FREE[0]) / (ARM_FREE[1] - ARM_FREE[0]))       # 1 near the spine, 0 out on the arms
        # the arms hang in the torso height range: let them keep their own height (identity) outside the spine zone
        return w * stretched + (1 - w) * np.where(h < HIP_H, legs, h + self.up_shift * 0.0)

    def width(self, h):
        return 1 - (1 - WIDTH_K) * _sstep((h - 0.70) / 0.20)

    def __call__(self, P):
        """P: (N,3) in MakeHuman units (x right, y up, z forward) -> same, warped"""
        P = np.asarray(P, float)
        h = (P[:, 1] - self.FOOT) * self.SCALE
        ax = np.abs(P[:, 0]) * self.SCALE
        out = P.copy()
        out[:, 1] = self.FOOT + self.height(h, ax) / self.SCALE
        # the head and neck keep their width
        out[:, 0] = P[:, 0] * np.where(h > 1.42, 1.0, self.width(h))
        return out


TAILOR_K = {"spine05": 0.55, "spine04": 0.6, "spine03": 0.66, "spine02": 0.74, "spine01": 0.82, "clavicle": 0.9, "shoulder": 0.9,
            "upperarm": 0.82, "lowerarm": 0.86, "pelvis": 0.7, "upperleg": 0.8, "lowerleg": 0.74, "foot": 0.8, "root": 0.6}


def tailor(suit_v, suit_top, names, body_v, body_scale, k, tris=None):
    """pull the cloth toward the body. suit_v, body_v in MakeHuman units. returns (new suit vertices, per-vertex factor)"""
    from scipy.spatial import cKDTree      # only needed when tailoring (prep_body.py, not inside Blender)
    tree = cKDTree(body_v)
    d, i = tree.query(suit_v)
    off = suit_v - body_v[i]
    dist = np.linalg.norm(off, axis=1) * body_scale            # metres
    reg = np.array([names[int(t)] for t in suit_top[:, 0]])
    f = np.ones(len(suit_v))
    for key, kk in k.items():
        m = np.array([r.startswith(key) for r in reg])
        f[m] = kk
    if tris is not None:                                       # smooth the factor over the cloth so regions blend without ridges
        n = len(suit_v)
        e = np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
        import scipy.sparse as sp
        A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)); A = ((A + A.T) > 0).astype(float).tocsr()
        deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
        for _ in range(30):
            f = 0.5 * f + 0.5 * (A @ f) / deg
    target = np.maximum(dist * f, np.minimum(dist, 0.004))     # keep at least 4 mm of ease so the cloth never sinks into the skin
    scale = np.where(dist > 1e-6, target / np.maximum(dist, 1e-6), 1.0)
    return body_v[i] + off * scale[:, None], f
