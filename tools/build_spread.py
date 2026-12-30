"""Build data/spread.js: the Sylvian spread for the Edlow surfaces, transferred from the brain playground.

1. Fit an affine from Edlow to playground space on matching gyral centroids.
2. Each Edlow vertex takes the displacement of the nearest playground vertex with the same gyral label.
3. Smooth along the Edlow mesh (250 passes) with the insula held still, so gyri do not crumple.
Usage: python3 tools/build_spread.py /path/to/breensmachines/brain
"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
from common import load_surface, load_key, native_to_aligned, mesh_average, pack, DATA
from playground import load_playground

brain = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(DATA), '..', 'brain')
key = load_key(); out = {}
for s in ('lh', 'rh'):
    nat, F = load_surface(s); nv = len(nat); a = native_to_aligned(nat)
    X = np.stack([-a[:, 2], -a[:, 1], -a[:, 0]], 1)                  # Edlow in RAS mm
    L = key[s]
    P, _, gy, D = load_playground(s, brain)
    gy = np.select([gy == 31, gy == 32, gy == 33, gy == 23], [20, 22, 9, 22], gy)   # the playground's split parts -> the key's whole gyri (fusiform, cingulate, paracentral)
    labs = [g for g in range(30) if (L == g).sum() > 300 and (gy == g).sum() > 300]
    A1 = np.c_[np.array([X[L == g].mean(0) for g in labs]), np.ones(len(labs))]
    Bc = np.array([P[gy == g].mean(0) for g in labs])
    T = np.linalg.lstsq(A1, Bc, rcond=None)[0]; Lin = T[:3].T
    Xp = np.c_[X, np.ones(nv)] @ T
    print(s, 'centroid fit rms mm', np.sqrt((np.linalg.norm(A1 @ T - Bc, axis=1) ** 2).mean()).round(1))
    Dx = np.zeros((nv, 3)); tree_all = cKDTree(P)
    for g in range(31):
        m = L == g
        if not m.any(): continue
        src = gy == g
        if src.sum() > 50: _, j = cKDTree(P[src]).query(Xp[m]); Dx[m] = D[src][j]
        else: _, j = tree_all.query(Xp[m]); Dx[m] = D[j]
    m = (L < 0) | (L > 30)
    if m.any(): _, j = tree_all.query(Xp[m]); Dx[m] = D[j]
    Dx = Dx @ np.linalg.inv(Lin).T                                    # playground mm -> Edlow mm
    Avg = mesh_average(F, nv); fix = np.isin(L, [27, 28]); D0 = Dx.copy()
    for _ in range(250):
        Dx = Avg @ Dx; Dx[fix] = D0[fix]
    Dw = np.stack([-Dx[:, 0], Dx[:, 2], Dx[:, 1]], 1)                # RAS -> page world (x left, y up, z forward)
    out[s] = pack(np.clip(np.round(Dw * 100), -32767, 32767).astype(np.int16))
open(os.path.join(DATA, 'spread.js'), 'w').write('window.__SPREAD=' + json.dumps(out) + ';')
