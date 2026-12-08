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
