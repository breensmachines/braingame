"""Build data/pg/lh.js and data/pg/rh.js: the playground (entry tier) brain, from a checkout of breensmachines/brain.

Each file sets window.__PG.<side> = {nv, nf, lo, hi, dmax, v, f, d, g, D, ao}:
  v   deflated Uint16 xyz, quantised between lo and hi (mm, page world: x left, y up, z forward)
  f   deflated Uint32 faces
  d   deflated Uint8 sulcal depth (mm = d / 255 * dmax), as in the playground
  g   deflated Uint8 gyral label (the answer key's scheme; isthmus merged into cingulate, 30 = medial wall)
  D   deflated Int16 Sylvian spread, page world, /100 mm
  ao  deflated Uint8 baked ambient occlusion (unspread surface)
Usage: python3 tools/build_pg.py /path/to/breensmachines/brain
"""
import sys, os, re, json, base64
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import bake_ao, pack, DATA
from playground import load_playground

brain = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(DATA), '..', 'brain')
html = open(os.path.join(brain, 'index.html')).read()
meta = json.loads(re.search(r'const META=(\{.*?\}\});', html).group(1))
os.makedirs(os.path.join(DATA, 'pg'), exist_ok=True)
for s in ('lh', 'rh'):
    P, F, gy, D = load_playground(s, brain)
    nv, nf = len(P), len(F)
    b = base64.b64decode(re.search(r'"([^"]+)"', open(os.path.join(brain, 'data', f'{s}.js')).read()).group(1))
    dep = np.frombuffer(b, np.uint8, nv, nv * 6 + nf * 12)
    gy = np.where(gy == 23, 32, gy).astype(np.uint8)                  # isthmus -> posterior cingulate, as the playground does
    W = np.stack([-P[:, 0], P[:, 2], P[:, 1]], 1)                     # RAS -> page world (x left, y up, z forward)
    DW = np.stack([-D[:, 0], D[:, 2], D[:, 1]], 1)
    lo, hi = W.min(0), W.max(0)
    q = np.round((W - lo) / (hi - lo) * 65535).astype(np.uint16)
    ao = bake_ao(P, F)
    rec = dict(nv=nv, nf=nf, lo=[round(float(x), 4) for x in lo], hi=[round(float(x), 4) for x in hi], dmax=meta[s]['depthMax'],
               v=pack(q), f=pack(F.astype(np.uint32)), d=pack(dep.copy()), g=pack(gy),
               D=pack(np.clip(np.round(DW * 100), -32768, 32767).astype(np.int16)),
               ao=pack(np.clip(np.round(ao * 255), 0, 255).astype(np.uint8)))
    open(os.path.join(DATA, 'pg', f'{s}.js'), 'w').write(f'(window.__PG=window.__PG||{{}}).{s}=' + json.dumps(rec, separators=(',', ':')) + ';')
    print(s, nv, 'vertices; ao median', np.median(ao).round(2), '; spread max', np.linalg.norm(DW, axis=1).max().round(1), 'mm')
