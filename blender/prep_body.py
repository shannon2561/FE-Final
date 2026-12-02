"""Find the two jacket buttons (small separate islands of the original suit mesh) so they can get a dark material. Face venv (scipy).
   C:/Users/johnn/tools/face_venv/Scripts/python.exe prep_body.py  ->  teacher_buttons.npz"""
import os
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
HERE = os.path.dirname(os.path.abspath(__file__))
C = np.load(os.path.join(HERE, "teacher_clothes.npz"))
tr = C["suit_tris"]; n = len(C["suit_verts"])
e = np.vstack([tr[:, [0, 1]], tr[:, [1, 2]], tr[:, [2, 0]]])
nc, lab = connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
cnt = np.bincount(lab[tr[:, 0]], minlength=nc)
button_tri = (cnt[lab[tr[:, 0]]] < 600) & (C["suit_tri_uv"][:, 0] > 0.74)
print("button triangles:", int(button_tri.sum()))
np.savez(os.path.join(HERE, "teacher_buttons.npz"), button_tri=button_tri)
