"""Build data/skull.js: a cartoon cranium for the select-screen mascot, in separate bones that fly in and lock together around the brain.

The vault is a star-shaped shell around the playground brain (both hemispheres and the cerebellum): for each direction on an
icosphere (from the middle of the brain's box) the farthest brain vertex sets the radius, spread to the neighbours and smoothed,
then the inner table sits 3 mm outside that and the outer table 6.5 mm further out. Nothing of the head or face is used: only the
brain surfaces, so the shell is a smoothed envelope of the brain, not anyone's real skull.
Neurocranium only, each bone whole: faces are split by direction into the frontal, parietals, occipital, temporals and the
sphenoid (body, lesser and greater wings) with slightly wavy sutures and a closed base; the orbits (around the playground's globes),
the foramen magnum, the superior orbital fissures and the cribriform area (ethmoid, not shown) are open. Processes are added as
extra meshes (see below).
Placed on the 7T brain with the same affine as the globes (tools/build_eyes.py).
window.__SKULL = {pg: {bones: [{name, v, f, e}]}, edlow: {...}}
  v  deflated Int16 xyz /50 mm (page world), f deflated Uint32 faces, e deflated Uint8 per vertex: 255 = on a suture or edge
The sphenoid's body (pre- and postsphenoid), lesser wings (orbitosphenoids) and pterygoid processes come from Matt's segmented
reference skull (his private Skull Base Playground, Pediatric Bones: labels 20, 21, 23/29 and 24/30), decimated and scaled to this
skull; its greater wings are the shell's. That file is not in this repo: pass it as the second argument, an .npz with the parts'
vertices (mm; x left, y superior, z anterior) and faces as '<label>' and 'f<label>'. Without it the build stops.
Usage: python3 tools/build_skull.py /path/to/breensmachines/brain /path/to/peds_sphenoid.npz
"""
import sys, os, re, json, base64
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
from common import load_surface, load_key, native_to_aligned, pack, DATA
from playground import load_playground

brain = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(DATA), '..', 'brain')
PEDS = sys.argv[2] if len(sys.argv) > 2 else None        # reference sphenoid parts (see the docstring)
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

# bones by direction (RAS unit vector: x right, y anterior, z superior), with wavy sutures. Matt (Jan 2027): a bone that is shown is
# shown whole, so the skull base is closed (anterior fossa: frontal; middle: sphenoid and the petrous temporals; posterior: occipital,
# around the foramen magnum) and the processes are added as extra geometry below. The ethmoid, maxillae and nasal bones are not shown.
FM = np.array([0, -.25, -1.]); FM /= np.linalg.norm(FM)
tree0 = cKDTree(U); EYE_Y = float(np.mean(eyes[:, 1])); EYE_Z = float(np.mean(eyes[:, 2]))
def bone(u):
    x, y, z = u; ax = abs(x); az = np.arctan2(x, z)
    if np.dot(u, FM) > np.cos(.2): return None                         # foramen magnum
    for e in eyes:                                                   # orbits
        v = e - C; dist = np.linalg.norm(v)
        if np.dot(u, v / dist) > np.cos(np.arcsin(min(.99, (EYE_R + 2) / dist)) + .02): return None   # orbits: just the globes
    w = .022 * np.sin(38 * az) + .012 * np.sin(91 * az + 1)
    side = 'R' if x > 0 else 'L'
    P = C + u * Rout[tree0.query(u)[1]]
    roof = P[2] > EYE_Z - .15 * EYE_R                                # the frontal's orbital plates are the orbital roofs: nothing of it below them
    if z < -.5:                                                      # the base
        if ax < .07 and y > .24: return None                         # cribriform plate: ethmoid, not shown
        if y > .34 + w: return ('frontal' if roof else None) if ax < .4 else ('sphenoid' if y < .62 else None)   # orbital plates medially; laterally the greater wing, then the face (not shown)
        # sphenoid, the butterfly: body in the midline, lesser wings tapering laterally in front, greater wings spreading
        # laterally behind them (and up to the temple), the superior orbital fissure between the wings
        if .24 < y <= .34 + w and ax < .5 - 2.6 * (y - .24): return 'sphenoid'                    # lesser wings
        if .24 < y <= .34 + w: return 'frontal' if roof else None
        if .15 < y <= .24 and .13 < ax < .46: return None                                          # superior orbital fissure
        if ax < .13 and -.1 < y <= .24: return 'sphenoid'                                          # body
        if -.03 + .12 * max(0, ax - .45) < y <= .24: return 'sphenoid'                              # greater wings (middle fossa floor)
        if ax < .13: return 'occipital'                                                             # basiocciput, the clivus
        if y > -.44 + .28 * (ax - .13) + w: return 'temporal' + side                               # petrous part, running anteromedially
        return 'occipital'
    # greater wing of the sphenoid first (Matt: the frontal was taking it): the temple in front of the temporal squama, up to the
    # pterion, and forward to the lateral orbital wall; the frontal meets it along the sphenofrontal suture
    if ax > .5 and z < .1 + .3 * w and .1 < y < .72 + w: return 'sphenoid'
    # the frontal bone only roofs the orbits: below the orbits' mid-height at the front (zygomatic, maxilla, nasal and ethmoid
    # territory) is open
    if y > .4 and z < EZ:
        # behind the globes: the orbital plates of the frontal (roof, medially) and the orbital surface of the greater wing (lateral wall)
        if P[1] < EYE_Y - EYE_R * .6 and z < EZ - .06:
            if ax < .36: return 'frontal' if roof and ax > .16 else None   # between the orbits is ethmoid and nasal (not shown)
            if ax < .62: return 'sphenoid'
        return None
    if y > .34 - .26 * z + w: return 'frontal'
    if y < -.5 - .1 * z + w: return 'occipital'
    if ax > .35 and z < .24 - 1.1 * (y + .15) ** 2 + .6 * w and y <= .1: return 'temporal' + side   # squama: an arched squamosal suture
    if ax > .35 and z < -.3 and y <= .1: return 'temporal' + side
    return 'parietal' + side

lab = [bone(U[T[f]].mean(0) / np.linalg.norm(U[T[f]].mean(0))) for f in range(len(T))]
names = ['frontal', 'parietalL', 'parietalR', 'occipital', 'temporalL', 'temporalR', 'sphenoid']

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

# processes as extra geometry (RAS): mastoid and styloid processes and the zygomatic process of each temporal bone, the pterygoid
# processes and the body of the sphenoid and the occipital condyles. Each is a closed mesh merged into its bone. Neurocranium only:
# the zygomatic bones and the rest of the face are not shown.
tree = cKDTree(U)
def shell(u, off=0.):
    u = np.asarray(u, float); u = u / np.linalg.norm(u); return C + u * (Rout[tree.query(u)[1]] + off)
def frame(d, up=(0, 0, 1)):
    d = d / np.linalg.norm(d); a = np.cross(d, up)
    if np.linalg.norm(a) < 1e-3: a = np.cross(d, (0, 1, 0))
    a /= np.linalg.norm(a); return a, np.cross(a, d)
def sweep(path, ra, rb, up=(0, 0, 1), n=14):
    """a closed tube along a polyline, elliptical cross-section (ra along the 'up' side, rb across), radii per point, capped"""
    path = np.asarray(path, float); m = len(path); ra = np.broadcast_to(ra, m); rb = np.broadcast_to(rb, m); V = []; F = []
    for i in range(m):
        d = path[min(i + 1, m - 1)] - path[max(i - 1, 0)]; a, b = frame(d, up)
        for k in range(n):
            t = 2 * np.pi * k / n; V.append(path[i] + b * ra[i] * np.cos(t) + a * rb[i] * np.sin(t))
    for i in range(m - 1):
        for k in range(n):
            p, q = i * n + k, i * n + (k + 1) % n; F += [[p, p + n, q], [q, p + n, q + n]]
    c0 = len(V); V.append(path[0]); c1 = len(V); V.append(path[-1])
    for k in range(n):
        F += [[c0, (k + 1) % n, k], [c1, (m - 1) * n + k, (m - 1) * n + (k + 1) % n]]
    return np.array(V), np.array(F)
def cone(base, axis, length, r0, n=14, up=(0, 1, 0)):
    axis = np.asarray(axis, float); axis /= np.linalg.norm(axis); ts = np.linspace(0, 1, 7)
    return sweep([base + axis * (length * t - 3) for t in ts], r0 * (1 - ts) ** 1.2 + .3, r0 * (1 - ts) ** 1.2 + .3, up, n)
def blob(c, axes, n=12):
    """an ellipsoid; axes = three vectors (semi-axes)"""
    V = []; F = []
    for i in range(n + 1):
        th = np.pi * i / n
        for k in range(2 * n):
            ph = np.pi * k / n; V.append(c + axes[0] * np.sin(th) * np.cos(ph) + axes[1] * np.sin(th) * np.sin(ph) + axes[2] * np.cos(th))
    for i in range(n):
        for k in range(2 * n):
            p, q = i * 2 * n + k, i * 2 * n + (k + 1) % (2 * n); F += [[p, q, p + 2 * n], [q, q + 2 * n, p + 2 * n]]
    return np.array(V), np.array(F)

EXTRA = {nm: [] for nm in names}
nrm = lambda v: np.asarray(v, float) / np.linalg.norm(v)
for sgn, sd in ((1, 'R'), (-1, 'L')):
    eye = eyes[0] if np.sign(eyes[0][0]) == sgn else eyes[1]
    # mastoid: behind and below the ear, pointing down
    EXTRA['temporal' + sd].append(cone(shell([sgn * .8, -.3, -.5], -2), [sgn * .15, .1, -1], 17, 8.5))
    # styloid: thin, down and forward from under the ear
    EXTRA['temporal' + sd].append(cone(shell([sgn * .74, -.1, -.62], -2), [sgn * -.15, .4, -1], 24, 2.4, n=10))
    # zygomatic process of the temporal bone only (Matt: neurocranium; the rest of the arch is the zygomatic bone, not shown):
    # from its root above the ear, forward and slightly out, flattened, ending free at the zygomaticotemporal suture
    root = shell([sgn * .93, .0, -.36], -2)
    zp = [root, root + [sgn * 3.5, 7, -1.5], root + [sgn * 5, 16, -3], root + [sgn * 5, 25, -4]]
    EXTRA['temporal' + sd].append(sweep(zp, [5, 4.6, 4.2, 3.6], [2.2, 2, 1.8, 1.6], up=(0, 0, 1)))
    # occipital condyle beside the foramen magnum
    cpos = shell(nrm(FM + np.array([sgn * .28, .14, 0])), -1)
    EXTRA['occipital'].append(blob(cpos, [np.array([sgn * 5., 0, 0]), np.array([0, 10., 1.5]), np.array([0, 0, 5.])]))

# the sphenoid's body, lesser wings (orbitosphenoids) and pterygoid processes from the reference skull (see the docstring)
def decimate(P, F, cell):
    """vertex clustering on a grid: average the vertices in each cell, drop collapsed faces"""
    key = np.floor(P / cell).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    n = inv.max() + 1; V = np.zeros((n, 3)); np.add.at(V, inv, P); V /= np.bincount(inv, minlength=n)[:, None]
    G = inv[F]; ok = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2]); G = G[ok]
    G = np.unique(np.sort(G, 1), axis=0, return_index=True)[1]; G = inv[F][ok][np.sort(G)]
    used = np.unique(G); remap = -np.ones(n, np.int64); remap[used] = np.arange(len(used)); return V[used], remap[G]
if not PEDS: sys.exit('build_skull.py needs the reference sphenoid parts (.npz) as its second argument; see the docstring')
ref = np.load(PEDS)
part = lambda k: (ref[str(k)].astype(float), ref['f' + str(k)].astype(np.int64))
xm = np.mean([part(k)[0][:, 0].mean() for k in (23, 29, 24, 30)])                 # midline from the paired parts
span_ref = max(abs(part(k)[0][:, 0] - xm).max() for k in (22, 28))                 # greater wing tip to midline
sph_out = np.array([C + U[v] * Rout[v] for f in range(len(T)) if lab[f] == 'sphenoid' for v in T[f]])
scale = .72 * abs(sph_out[:, 0] - C[0]).max() / span_ref   # the shell's temples sit wider than a real sphenoid's wing tips (it wraps the brain, not a skull), so about 0.7 of the wing-to-wing ratio
body = np.concatenate([part(20)[0], part(21)[0]]); bc = body.mean(0)
target = shell([0, .1, -1.], -8)                                                    # the body under the floor, between the temporal lobes
to_ras = lambda X: target + scale * np.stack([-(X[:, 0] - xm), X[:, 2] - bc[2], X[:, 1] - bc[1]], 1)   # ref (x left, y sup, z ant) -> RAS
for k in (20, 21, 23, 29, 24, 30):
    V, Fk = decimate(*part(k), 1.1)
    if k in (24, 30):   # pterygoid processes (Matt, Jan 2027): a child's are short; an adult's hang well below the skull base, so stretch them
        r = bc[1] + 1.5                                          # their roots, at the body's floor
        V = V.copy(); dn = V[:, 1] < r; V[dn, 1] = r + (V[dn, 1] - r) * 1.75
        V[:, 0] = xm + (V[:, 0] - xm) * 1.15
    EXTRA['sphenoid'].append((to_ras(V), Fk))
print('reference sphenoid scale', round(scale, 2))

def with_extra(nm, V, F, E):
    for (v, f) in EXTRA[nm]:
        F = np.concatenate([F, (f + len(V)).astype(np.uint32)]) if len(F) else f.astype(np.uint32)
        V = np.concatenate([V, v]) if len(V) else v; E = np.concatenate([E, np.zeros(len(v), np.uint8)])
    return V, F, E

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

pieces = {nm: with_extra(nm, *piece(nm)) for nm in names}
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
