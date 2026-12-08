"""Build data/ao.js: baked ambient occlusion for the Edlow surfaces (Monte Carlo over 160 directions).
For each direction, splat the surface into a depth map; a vertex counts as lit if, nudged 1.2 mm along its normal,
it is not behind the depth map. Cosine-weighted, then smoothed a little along the mesh. Uses the unspread surface.
Usage: python3 tools/build_ao.py
"""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import load_surface, mesh_average, pack, DATA

rng = np.random.default_rng(1)
dirs = rng.normal(size=(160, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
out = {}; res = 0.45
for s in ('lh', 'rh'):
    P, F = load_surface(s); P = P * 0.2; nv = len(P)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, F[:, k], fn)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    if ((P - P.mean(0)) * N).sum() < 0: N = -N
    S = np.concatenate([P, P[F].mean(1)])
    vis = np.zeros(nv); wsum = np.zeros(nv)
    for d in dirs:
        a = np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [1.0, 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a)
        u = np.floor(S @ a / res).astype(np.int64); v = np.floor(S @ b / res).astype(np.int64); z = S @ d
        u0, v0 = u.min(), v.min(); u -= u0; v -= v0; H, W = u.max() + 1, v.max() + 1
        zb = np.full(H * W, -np.inf); np.maximum.at(zb, u * W + v, z); img = np.where(np.isfinite(zb), zb, -1e9).reshape(H, W)
        Q = P + N * 1.2
        uq = np.clip(np.floor(Q @ a / res).astype(np.int64) - u0, 0, H - 1); vq = np.clip(np.floor(Q @ b / res).astype(np.int64) - v0, 0, W - 1)
        c = N @ d; m = c > 0; seen = Q @ d >= img[uq, vq] - 0.3
        vis += np.where(m, seen * c, 0); wsum += np.where(m, c, 0)
    ao = vis / np.maximum(wsum, 1e-6); Avg = mesh_average(F, nv)
    for _ in range(4): ao = Avg @ ao
    out[s] = pack(np.clip(np.round(ao * 255), 0, 255).astype(np.uint8))
    print(s, 'ao median', np.median(ao).round(2))
open(os.path.join(DATA, 'ao.js'), 'w').write('window.__AO=' + json.dumps(out) + ';')
