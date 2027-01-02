"""Build data/skull.js: a cartoon cranium for the select-screen mascot, in separate bones that fly in and lock together around the brain.

The vault is a star-shaped shell around the playground brain (both hemispheres and the cerebellum): for each direction on an
icosphere (from the middle of the brain's box) the farthest brain vertex sets the radius, spread to the neighbours and smoothed,
then the inner table sits 3 mm outside that and the outer table 6.5 mm further out. Nothing of the head or face is used: only the
brain surfaces, so the shell is a smoothed envelope of the brain, not anyone's real skull.
Faces are split into bones by direction (frontal, parietals, occipital, temporal squamae, greater wings of the sphenoid) with
slightly wavy sutures; the underside is left open, and so are the orbits (around the playground's globes).
Placed on the 7T brain with the same affine as the globes (tools/build_eyes.py).
window.__SKULL = {pg: {bones: [{name, v, f, e}]}, edlow: {...}}
  v  deflated Int16 xyz /50 mm (page world), f deflated Uint32 faces, e deflated Uint8 per vertex: 255 = on a suture or edge
Usage: python3 tools/build_skull.py /path/to/breensmachines/brain
"""
import sys, os, re, json, base64
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
from common import load_surface, load_key, native_to_aligned, pack, DATA
from playground import load_playground

brain = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(DATA), '..', 'brain')
html = open(os.path.join(brain, 'index.html')).read()
world = lambda X: np.stack([-X[:, 0], X[:, 2], X[:, 1]], 1)          # RAS -> page world (x left, y up, z forward)

# brain points (RAS): both hemispheres and the cerebellum / brainstem
pts = []
for s in ('lh', 'rh'):
    P, F, gy, D = load_playground(s, brain); pts.append(P)
cbl = json.loads(open(os.path.join(brain, 'data', 'cbl.js')).read().split('=', 1)[1].rstrip(';\n'))
for nm in ('cerebellum',):
    pts.append(np.frombuffer(base64.b64decode(cbl[nm]['v']), np.int16).reshape(-1, 3) / 50)
pts = np.concatenate(pts)
lo, hi = pts.min(0), pts.max(0); C = (lo + hi) / 2; C[2] -= 4        # a little low, so the vault is not too tall
eyes = np.array(json.loads(re.search(r'for\(const c of (\[\[.*?\]\])\)EYES\.list', html).group(1)), float)
EYE_R = float(re.search(r'EYE_R=([\d.]+)', html).group(1))
EZ = float(np.mean([(e - C)[2] / np.linalg.norm(e - C) for e in eyes]))   # orbits' mid-height, as a direction from the centre

# icosphere
def icosphere(n):
    t = (1 + 5 ** .5) / 2
    V = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]]
    F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
         [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    for _ in range(n):
        mid = {}; NF = []
        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                p = V[a] + V[b]; V.append(p / np.linalg.norm(p)); mid[k] = len(V) - 1
            return mid[k]
        for a, b, c in F:
            ab, bc, ca = m(a, b), m(b, c), m(c, a); NF += [[a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]]
        F = NF
    return np.array(V), np.array(F)

U, T = icosphere(5)
nbr = [set() for _ in range(len(U))]
for a, b, c in T:
    nbr[a] |= {b, c}; nbr[b] |= {a, c}; nbr[c] |= {a, b}
nbr = [np.array(sorted(x)) for x in nbr]

# farthest brain point per direction, spread two rings, gaps filled, smoothed, never inside the raw envelope
d = pts - C; r = np.linalg.norm(d, axis=1); k = cKDTree(U).query(d / r[:, None])[1]
R0 = np.zeros(len(U)); np.maximum.at(R0, k, r)
for _ in range(2):
    R0 = np.array([max(R0[i], R0[nbr[i]].max()) for i in range(len(U))])
for _ in range(200):
    z = R0 == 0
    if not z.any(): break
    R0[z] = [R0[nbr[i]][R0[nbr[i]] > 0].mean() if (R0[nbr[i]] > 0).any() else 0 for i in np.where(z)[0]]
Rs = R0.copy()
for _ in range(25):
    Rs = np.maximum(np.array([Rs[nbr[i]].mean() for i in range(len(U))]), R0)
for _ in range(6):
    Rs = np.array([(Rs[i] + Rs[nbr[i]].mean()) / 2 for i in range(len(U))])
Rin = np.maximum(Rs, R0) + 3.0; Rout = Rin + 6.5

# bones by direction (RAS unit vector: x right, y anterior, z superior), with wavy sutures
def bone(u):
    x, y, z = u; ax = abs(x); az = np.arctan2(x, z)
    if z < -.52: return None                                         # open underside
    for e in eyes:                                                   # orbits
        v = e - C; dist = np.linalg.norm(v)
        if np.dot(u, v / dist) > np.cos(np.arcsin(min(.99, (EYE_R + 5) / dist)) + .05): return None
    w = .022 * np.sin(38 * az) + .012 * np.sin(91 * az + 1)
    # the frontal bone only roofs the orbits: below the orbits' mid-height at the front (zygomatic, maxilla, nasal and ethmoid
    # territory, not modelled) is left open
    if y > .4 and z < EZ and not (ax > .5 and y < .62): return None
    side = 'R' if x > 0 else 'L'
    # greater wing of the sphenoid: the temple, in front of the temporal squama and below the frontal and parietal bones
    # (pterion above it); checked before the frontal bone, which stops at the sphenofrontal suture
    if ax > .5 and z < .06 + .3 * w and .1 < y < .62 + w: return 'sphenoid' + side
    if y > .34 - .26 * z + w: return 'frontal'
    if y < -.5 - .1 * z + w: return 'occipital'
    if ax > .35 and z < .24 - 1.1 * (y + .15) ** 2 + .6 * w and y <= .1: return 'temporal' + side   # squama: an arched squamosal suture
    return 'parietal' + side

lab = [bone(U[T[f]].mean(0) / np.linalg.norm(U[T[f]].mean(0))) for f in range(len(T))]
names = ['frontal', 'parietalL', 'parietalR', 'occipital', 'temporalL', 'temporalR', 'sphenoidL', 'sphenoidR']

# which bone lies on the other side of each edge
edge = {}
for f, (a, b, c) in enumerate(T):
    for p, q in ((a, b), (b, c), (c, a)): edge[(p, q)] = f

def piece(name):
    fs = [f for f in range(len(T)) if lab[f] == name]
    vs = sorted({int(i) for f in fs for i in T[f]}); idx = {v: i for i, v in enumerate(vs)}; n = len(vs)
    seam = np.zeros(len(U), bool)
    for f in fs:
        a, b, c = T[f]
        for p, q in ((a, b), (b, c), (c, a)):
            o = edge.get((q, p))
            if o is None or lab[o] != name: seam[p] = seam[q] = True
    Vo = C + U[vs] * Rout[vs, None]; Vi = C + U[vs] * Rin[vs, None]
    V = [Vo, Vi]; E = [np.where(seam[vs], 255, 0), np.where(seam[vs], 255, 0)]; Fo = []; Fi = []
    for f in fs:
        a, b, c = (idx[int(i)] for i in T[f]); Fo.append([a, b, c]); Fi.append([n + a, n + c, n + b])
    W = []; WV = []; base = 2 * n
    for f in fs:                                                     # side walls along the bone's edges
        a, b, c = T[f]
        for p, q in ((a, b), (b, c), (c, a)):
            o = edge.get((q, p))
            if o is None or lab[o] != name:
                i0 = base + len(WV); WV += [Vo[idx[int(p)]], Vo[idx[int(q)]], Vi[idx[int(q)]], Vi[idx[int(p)]]]
                W += [[i0, i0 + 1, i0 + 2], [i0, i0 + 2, i0 + 3]]
    Vall = np.concatenate([Vo, Vi, np.array(WV).reshape(-1, 3)]); Eall = np.concatenate(E + [np.full(len(WV), 255)])
    return Vall, np.array(Fo + Fi + W, np.uint32), Eall.astype(np.uint8)

# playground -> Edlow affine on gyral centroids (as tools/build_eyes.py)
key = load_key(); A, B = [], []
for s in ('lh', 'rh'):
    nat, _ = load_surface(s); a = native_to_aligned(nat); X = np.stack([-a[:, 2], -a[:, 1], -a[:, 0]], 1)
    P, _, gy, _ = load_playground(s, brain); L = key[s]
    for g in range(30):
        if (L == g).sum() > 300 and (gy == g).sum() > 300:
            A.append(P[gy == g].mean(0)); B.append(X[L == g].mean(0))
A, B = np.array(A), np.array(B)
Taff = np.linalg.lstsq(np.c_[A, np.ones(len(A))], B, rcond=None)[0]
aff = lambda X: np.c_[X, np.ones(len(X))] @ Taff

pieces = {nm: piece(nm) for nm in names}
out = {}
for brain_name, f in (('pg', lambda X: X), ('edlow', aff)):
    bones = []
    for nm in names:
        V, Fc, E = pieces[nm]
        if not len(Fc): continue
        W = world(f(V))
        bones.append(dict(name=nm, v=pack(np.clip(np.round(W * 50), -32768, 32767).astype(np.int16)), f=pack(Fc), e=pack(E)))
    out[brain_name] = dict(bones=bones)
open(os.path.join(DATA, 'skull.js'), 'w').write('window.__SKULL=' + json.dumps(out, separators=(',', ':')) + ';')
print({nm: (len(pieces[nm][0]), len(pieces[nm][1])) for nm in names})
print('size KB', round(os.path.getsize(os.path.join(DATA, 'skull.js')) / 1e3))
