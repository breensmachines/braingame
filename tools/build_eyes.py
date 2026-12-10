"""Build data/eyes.js: the globes and optic apparatus from the brain playground, placed on both brains for the select screen.

From the playground page (index.html): globe centres (EYES, radius 12 mm), the blended chiasm/tracts/back-of-nerves mesh
(OPT2.mesh) and the free front segment of each optic nerve (OPT2.dyn), all in playground mesh space (RAS mm).
Starter brain: RAS -> page world. 7T brain: an affine from playground to Edlow space fitted on matching gyral centroids
(both hemispheres together), then RAS -> page world; the globe radius scales with the affine.
window.__EYES = {pg: {...}, edlow: {...}}, each {c: [[x,y,z],[x,y,z]], r, rest: [x,y,z], nerve: [polyL, polyR], v, f}
  v  deflated Int16 xyz /100 mm (page world), f deflated Uint32 faces
Usage: python3 tools/build_eyes.py /path/to/breensmachines/brain
"""
import sys, os, re, json, base64
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import load_surface, load_key, native_to_aligned, pack, DATA
from playground import load_playground

brain = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(DATA), '..', 'brain')
html = open(os.path.join(brain, 'index.html')).read()
O = json.loads(re.search(r'const OPT2=(\{.*?\});\n', html).group(1))
centres = np.array(json.loads(re.search(r'for\(const c of (\[\[.*?\]\])\)EYES\.list', html).group(1)), float)
R = float(re.search(r'EYE_R=([\d.]+)', html).group(1))
dec = lambda b: base64.b64decode(b)
V = np.frombuffer(dec(O['mesh']['v']), np.int16).reshape(-1, 3) / 100
F = np.frombuffer(dec(O['mesh']['f']), np.uint32 if O['mesh'].get('f32') else np.uint16).reshape(-1, 3).astype(np.uint32)
dyn = [np.array(O['dyn']['nerveL'], float), np.array(O['dyn']['nerveR'], float)]
world = lambda X: np.stack([-X[:, 0], X[:, 2], X[:, 1]], 1)          # RAS -> page world (x left, y up, z forward)

# playground -> Edlow affine on gyral centroids (labels present in both, per hemisphere, stacked)
key = load_key(); A, B = [], []
for s in ('lh', 'rh'):
    nat, _ = load_surface(s); a = native_to_aligned(nat); X = np.stack([-a[:, 2], -a[:, 1], -a[:, 0]], 1)
    P, _, gy, _ = load_playground(s, brain); L = key[s]
    for g in range(30):
        if (L == g).sum() > 300 and (gy == g).sum() > 300:
            A.append(P[gy == g].mean(0)); B.append(X[L == g].mean(0))
A, B = np.array(A), np.array(B)
T = np.linalg.lstsq(np.c_[A, np.ones(len(A))], B, rcond=None)[0]
print('affine fit rms mm', np.sqrt(((np.c_[A, np.ones(len(A))] @ T - B) ** 2).sum(1).mean()).round(1), 'scale', round(abs(np.linalg.det(T[:3])) ** (1 / 3), 3))
aff = lambda X: np.c_[X, np.ones(len(X))] @ T

out = {}
for name, f, scale in (('pg', lambda X: X, 1.0), ('edlow', aff, abs(np.linalg.det(T[:3])) ** (1 / 3))):
    rest = world(f(centres + [0, 1, 0]) - f(centres))[0]; rest /= np.linalg.norm(rest)
    out[name] = dict(c=np.round(world(f(centres)), 3).tolist(), r=round(R * scale, 3), rest=np.round(rest, 4).tolist(),
                     nerve=[np.round(world(f(p)), 3).tolist() for p in dyn],
                     v=pack(np.clip(np.round(world(f(V)) * 100), -32768, 32767).astype(np.int16)), f=pack(F))
open(os.path.join(DATA, 'eyes.js'), 'w').write('window.__EYES=' + json.dumps(out, separators=(',', ':')) + ';')
print('mesh', len(V), 'vertices', len(F), 'faces; size KB', round(os.path.getsize(os.path.join(DATA, 'eyes.js')) / 1e3))
