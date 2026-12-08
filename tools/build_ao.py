"""Build data/ao.js: baked ambient occlusion for the Edlow surfaces (Monte Carlo over 160 directions, see common.bake_ao).
Uses the unspread surface.
Usage: python3 tools/build_ao.py
"""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import load_surface, bake_ao, pack, DATA

out = {}
for s in ('lh', 'rh'):
    P, F = load_surface(s)
    ao = bake_ao(P * 0.2, F)
    out[s] = pack(np.clip(np.round(ao * 255), 0, 255).astype(np.uint8))
    print(s, 'ao median', np.median(ao).round(2))
open(os.path.join(DATA, 'ao.js'), 'w').write('window.__AO=' + json.dumps(out) + ';')
