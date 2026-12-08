"""Build data/pg/mri.js: the starter brain's skull-stripped T1 (no face) and a gyral label map for the MRI quiz.

window.__PGMRI = {dims:[nx,ny,nz], o:[x,y,z], img, lab}
  axes: x patient left+, y posterior+, z superior+ (LPS), 1 mm voxels, o = LPS mm of voxel (0,0,0); arrays are [z][y][x]
  img  deflated Uint8 intensity (windowed 1st-99.7th percentile of brain)
  lab  deflated Uint8 label: 0 none (deep white matter, nuclei, cerebellum, medial cut), else 1 + g + 64 * (right hemisphere),
       g the gyral label of the nearest pial vertex that the voxel lies beneath (within 5 mm, normal test);
       the cingulate is split as in the four-lobe scheme: 22 anterior (frontal), 23 posterior (parietal)
Usage: python3 tools/build_pg_mri.py /path/to/breensmachines/brain
"""
import sys, os, re, json, base64, gzip
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
from common import pack, DATA
from playground import load_playground

brain = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(DATA), '..', 'brain')
html = open(os.path.join(brain, 'index.html')).read()
info = json.loads(re.search(r'const MRI_INFO=/\*MRI\*/(\{.*?\})/\*/MRI\*/;', html).group(1))
ser = next(s for s in info['series'] if s['id'] == 'mri_ss')
A = np.array(ser['A']); M2L = np.array(info['meshToLPS'])
nk, ni, nj = ser['dims']
assert np.allclose(np.abs(A[:3, :3]), [[1, 0, 0], [0, 0, 1], [0, 1, 0]]) and A[0, 0] < 0 and A[2, 1] < 0 and A[1, 2] > 0
t = open(os.path.join(brain, 'data', 'mri_ss.js')).read()
v = np.frombuffer(gzip.decompress(base64.b64decode(re.search(r'="([^"]+)"', t).group(1))), np.uint16).reshape(nk, ni, nj).astype(np.float32)
# (k, i, j) -> LPS: x = -k + A03, y = j + A13, z = -i + A23  =>  array [z][y][x] with x = nk-1-k, z = ni-1-i
L = v[::-1, ::-1, :].transpose(1, 2, 0)
o = np.array([A[0, 3] - (nk - 1), A[1, 3], A[2, 3] - (ni - 1)])        # LPS of index (0,0,0) as (x, y, z)

p1, p997 = np.percentile(L[L > 0], [1, 99.7])
m = L > p1
lab, n = ndimage.label(m); m = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1   # main brain only, drop specks
m = ndimage.binary_closing(m, iterations=1)
zz, yy, xx = np.nonzero(m); lo = np.array([zz.min(), yy.min(), xx.min()]) - 2; hi = np.array([zz.max(), yy.max(), xx.max()]) + 3
lo = np.maximum(lo, 0); hi = np.minimum(hi, L.shape)
L = L[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]]; m = m[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]]
o = o + lo[::-1]
img = np.where(m, np.clip((L - p1) / (p997 - p1) * 255, 0, 255), 0).astype(np.uint8)

# label map from the pial surfaces
FR = set(range(10)) | {27, 28, 29}; PA = set(range(10, 15))
idx = np.argwhere(m); pts = idx[:, ::-1] + o                          # LPS mm (x, y, z)
best_d = np.full(len(pts), np.inf); best_c = np.zeros(len(pts), np.uint8)
for hs, s in enumerate(('lh', 'rh')):
    P, F, gy, _ = load_playground(s, brain)
    gy = np.where(gy == 23, 22, gy)
    nv = len(P)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, F[:, k], fn)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    if ((P - P.mean(0)) * N).sum() < 0: N = -N
    Q = P @ M2L[:3, :3].T + M2L[:3, 3]; NQ = N @ M2L[:3, :3].T
    # cingulate split: nearer (along the surface) to frontal or to parietal cortex
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); w = np.linalg.norm(Q[E[:, 0]] - Q[E[:, 1]], axis=1)
    cg = gy == 22; keep = cg[E[:, 0]] | cg[E[:, 1]]
    G = sparse.coo_matrix((w[keep], (E[keep, 0], E[keep, 1])), shape=(nv, nv)).tocsr(); G = G.maximum(G.T)
    src = np.nonzero(~cg & np.isin(gy, list(FR | PA)) & (np.asarray((G > 0).sum(1)).ravel() > 0))[0]
    _, _, srcs = dijkstra(G, indices=src, min_only=True, return_predecessors=True)
    g2 = gy.copy(); post = cg & (srcs >= 0) & np.isin(gy[np.maximum(srcs, 0)], list(PA)); g2[post] = 23
    code = np.where(gy == 30, 0, 1 + g2 + 64 * hs).astype(np.uint8)
    tree = cKDTree(Q); d, j = tree.query(pts, k=8, distance_upper_bound=5.0)
    for c in range(8):
        jj = j[:, c]; ok = np.isfinite(d[:, c]); jj2 = np.where(ok, jj, 0)
        under = ((Q[jj2] - pts) * NQ[jj2]).sum(1) > -0.5                # voxel lies beneath this vertex
        sel = ok & under & (d[:, c] < best_d)
        best_d[sel] = d[sel, c]; best_c[sel] = code[jj2[sel]]
    print(s, 'cingulate posterior share', round(post.sum() / max(cg.sum(), 1), 2))
labv = np.zeros(m.shape, np.uint8); labv[tuple(idx.T)] = best_c
rec = dict(dims=[int(m.shape[2]), int(m.shape[1]), int(m.shape[0])], o=[round(float(x), 4) for x in o], img=pack(img), lab=pack(labv))
open(os.path.join(DATA, 'pg', 'mri.js'), 'w').write('window.__PGMRI=' + json.dumps(rec, separators=(',', ':')) + ';')
print('dims', rec['dims'], 'labelled share of brain', round((labv > 0).sum() / m.sum(), 2),
      'size MB', round(os.path.getsize(os.path.join(DATA, 'pg', 'mri.js')) / 1e6, 2))
