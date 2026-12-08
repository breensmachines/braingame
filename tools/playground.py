"""Read the brain playground's surfaces, gyral labels and Sylvian-spread field from a checkout of breensmachines/brain."""
import base64, json, re, os
import numpy as np


def load_playground(side, brain_repo):
    html = open(os.path.join(brain_repo, 'index.html')).read()
    meta = json.loads(re.search(r'const META=(\{.*?\}\});', html).group(1))[side]
    nv, nf = meta['nv'], meta['nf']
    b = base64.b64decode(re.search(r'"([^"]+)"', open(os.path.join(brain_repo, 'data', f'{side}.js')).read()).group(1))
    q = np.frombuffer(b, np.uint16, nv * 3).reshape(-1, 3)
    lo, hi = np.array(meta['lo']), np.array(meta['hi'])
    P = lo + q / 65535 * (hi - lo)                                   # RAS mm
    F = np.frombuffer(b[nv * 6:nv * 6 + nf * 12], np.uint32).reshape(-1, 3)
    s = base64.b64decode(re.search(r'"([^"]+)"', open(os.path.join(brain_repo, 'data', f'{side}_seg.js')).read()).group(1))
    gy = np.frombuffer(s, np.uint8, nv, nv).astype(int)               # gyral label per vertex (same scheme as the answer key)
    D = np.frombuffer(s[2 * nv:2 * nv + nv * 6], np.int16).reshape(-1, 3) / 100   # spread displacement, mm
    return P, F, gy, D


def gyrus_names(brain_repo):
    html = open(os.path.join(brain_repo, 'index.html')).read()
    return [g[0] for g in json.loads(re.search(r'const GYD=(\{.*?\});\n', html).group(1))['gyri']]
