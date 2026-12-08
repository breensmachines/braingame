"""Shared loaders for the braingame build scripts (run from anywhere; paths are relative to the repo)."""
import base64, json, re, zlib, os
import numpy as np
from scipy import sparse

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(REPO, 'data')


def load_surface(side):
    """Edlow white surface as shipped in data/surf/{side}.js.
    Returns P (vertex index coords of the 0.2 mm native volume, float), F (faces, uint32)."""
    t = open(os.path.join(DATA, 'surf', f'{side}.js')).read()
    fld = lambda k: base64.b64decode(re.search(k + r':"([^"]*)"', t).group(1))
    P = np.frombuffer(fld('v'), np.float32).reshape(-1, 3).astype(float)
    F = np.frombuffer(fld(',f'), np.uint32).reshape(-1, 3)
    return P, F


def load_key():
    """Answer key from data/key.js: dict with gyri, lobes, merge, and per-vertex labels lh/rh (int, -1 = unlabelled)."""
    k = json.loads(open(os.path.join(DATA, 'key.js')).read().split('=', 1)[1].rstrip(';\n'))
    for s in ('lh', 'rh'):
        k[s] = np.frombuffer(zlib.decompress(base64.b64decode(k[s])), np.int8).astype(int)
    return k


def native_to_aligned(P):
    """Native 0.2 mm index coords -> AC-PC aligned mm (columns: z inferior+, y posterior+, x left+)."""
    o = json.load(open(os.path.join(REPO, 'tools', 'edlow_acpc.json')))
    M = np.array(o['M']['acpc']).reshape(3, 3)
    return (P - np.array(o['AC'])) @ M * 0.2


def mesh_average(F, nv):
    """Row-normalised vertex adjacency: x <- A @ x averages each vertex's neighbours."""
    I = np.concatenate([F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]])
    J = np.concatenate([F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]])
    A = sparse.coo_matrix((np.ones(len(I)), (I, J)), shape=(nv, nv)).tocsr()
    A.data[:] = 1
    return sparse.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def pack(arr):
    """zlib + base64, the format the page inflates."""
    return base64.b64encode(zlib.compress(arr.tobytes(), 9)).decode()


def bake_ao(P, F, n_dirs=160, res=0.45, offset=1.2, seed=1):
    """Ambient occlusion per vertex, 0..1 (P in mm). For each of n_dirs random directions, splat the surface into a
    depth map; a vertex counts as lit if, nudged `offset` mm along its normal, it is not behind the depth map.
    Cosine-weighted, then smoothed a little along the mesh."""
    rng = np.random.default_rng(seed)
    dirs = rng.normal(size=(n_dirs, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    nv = len(P)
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
        Q = P + N * offset
        uq = np.clip(np.floor(Q @ a / res).astype(np.int64) - u0, 0, H - 1); vq = np.clip(np.floor(Q @ b / res).astype(np.int64) - v0, 0, W - 1)
        c = N @ d; m = c > 0; seen = Q @ d >= img[uq, vq] - 0.3
        vis += np.where(m, seen * c, 0); wsum += np.where(m, c, 0)
    ao = vis / np.maximum(wsum, 1e-6); Avg = mesh_average(F, nv)
    for _ in range(4): ao = Avg @ ao
    return ao
