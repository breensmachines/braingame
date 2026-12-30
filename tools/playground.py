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
    draft = np.frombuffer(s, np.uint8, nv, nv).astype(int)            # stored gyral labels (same scheme as the answer key)
    D = np.frombuffer(s[2 * nv:2 * nv + nv * 6], np.int16).reshape(-1, 3) / 100   # spread displacement, mm
    dep = np.frombuffer(b, np.uint8, nv, nv * 6 + nf * 12).astype(int)
    pos = (lo + q / 65535 * (hi - lo)).astype(np.float32)             # the page's Float32 positions
    gy = seed_flood(side, html, draft, F, dep, meta['depthMax'], pos)
    return P, F, gy, D


MW, ISTH, CING, CIRC = 30, 23, 22, 29


def seed_flood(side, html, draft, F, dep, depth_max, pos):
    """The playground's labels as its page shows them (index.html, seedFlood with the baked seeds): the stored labels with the
    isthmus merged into the cingulate and extra medial-wall vertices (MW_ADD) give the fixed labels; then seeds on gyral crowns
    flood outward in order of sulcal depth, so gyri meet only at fundi. Ported line for line, neighbour order included."""
    n = len(draft)
    clean = np.where(draft == ISTH, CING, draft).astype(np.int64)
    mw_add = json.loads(re.sub(r'([{,])(lh|rh):', r'\1"\2":', re.search(r'const MW_ADD=(\{.*?\});', html).group(1)))
    clean[mw_add.get(side, [])] = MW
    seeds = json.loads(re.search(r'const BAKED_SEEDS=(\[.*?\]);', html).group(1))
    # neighbours exactly as nbrs(): per face add(a,b),add(a,c),add(b,a),add(b,c),add(c,a),add(c,b)
    cnt = np.zeros(n + 1, np.int64)
    np.add.at(cnt, F.ravel() + 1, 2)
    off = np.cumsum(cnt); at = off[:-1].copy(); lst = np.zeros(off[-1], np.int64)
    for a, b, c in F.tolist():
        for u, w in ((a, b), (a, c), (b, a), (b, c), (c, a), (c, b)):
            lst[at[u]] = w; at[u] += 1
    off = off.tolist(); lst = lst.tolist()
    fix = {MW, CIRC}; cl = clean.tolist()
    # seeds: balls of radius r (mm, through the mesh) around each baked seed vertex; later strokes overwrite earlier ones
    seed = [255] * n; b = pos.astype(np.float64)
    for stroke in seeds:
        for hh, v, r, g in stroke:
            if hh != side: continue
            x, y, z = b[v]; r2 = r * r; out = [v]; seen = {v}; qi = 0
            while qi < len(out):
                u = out[qi]; qi += 1
                for e in range(off[u], off[u + 1]):
                    w = lst[e]
                    if w in seen: continue
                    seen.add(w)
                    if (b[w, 0] - x) ** 2 + (b[w, 1] - y) ** 2 + (b[w, 2] - z) ** 2 <= r2: out.append(w)
            for i in out:
                if cl[i] not in fix: seed[i] = 255 if g < 0 else g
    fm = depth_max / 255; up = int(np.floor(1.5 / fm + 0.5)); d = dep.tolist()
    lab = [255] * n; pk = [0] * n; B = [[] for _ in range(256)]
    for i in range(n):
        if cl[i] in fix: lab[i] = cl[i]
        elif seed[i] != 255: lab[i] = seed[i]; pk[i] = d[i]; B[d[i]].append(i)
    for lv in range(256):
        Q = B[lv]; qi = 0
        while qi < len(Q):
            u = Q[qi]; qi += 1; pu = pk[u]; deep = pu * fm > 3
            for e in range(off[u], off[u + 1]):
                w = lst[e]
                if lab[w] != 255: continue
                if deep and d[w] < pu - up: continue      # once >3 mm into a sulcus a path can't climb back out
                lab[w] = lab[u]; pk[w] = max(pu, d[w]); B[max(lv, d[w])].append(w)
        B[lv] = []
    fr = [i for i in range(n) if lab[i] != 255]               # stragglers take their labelled neighbours' label
    while fr:
        nx = []
        for u in fr:
            for e in range(off[u], off[u + 1]):
                w = lst[e]
                if lab[w] == 255: lab[w] = lab[u]; nx.append(w)
        fr = nx
    split_parts(side, html, lab, off, lst, b)
    m = re.search(r'const BAKED_CORR=(\{.*?\});', html)           # saved corrections, applied on top of the flood
    if m:
        for st, ln, g in json.loads(m.group(1)).get(side, []):
            for i in range(st, min(st + ln, n)): lab[i] = g
    return np.array(lab, dtype=int)


def split_parts(side, html, lab, off, lst, b):
    """The playground's splitParts: anterior/posterior parts of the cingulate gyrus and paracentral lobule, split by a coronal plane
    through the medial end of the central sulcus (median y of precentral vertices touching postcentral within 15, else 30, mm of the
    hemisphere's medial edge). Anterior-part labels behind the plane become posterior parts."""
    names = [g[0] for g in json.loads(re.search(r'const GYD=(\{.*?\});\n', html).group(1))['gyri']]
    if 'Cingulate gyrus, posterior part' not in names: return
    ix = names.index
    CA, CP, PA, PP = ix('Cingulate gyrus, anterior part'), ix('Cingulate gyrus, posterior part'), ix('Paracentral lobule, anterior part'), ix('Paracentral lobule, posterior part')
    PRE, POST = ix('Precentral gyrus'), ix('Postcentral gyrus')
    n = len(lab); xs = b[:, 0]; med = xs.max() if side == 'lh' else xs.min()
    ys = []
    for tol in (15, 30):
        ys = []
        for u in range(n):
            if lab[u] != PRE or abs(xs[u] - med) > tol: continue
            if any(lab[lst[e]] == POST for e in range(off[u], off[u + 1])): ys.append(b[u, 1])
        if len(ys) >= 5: break
    if not ys: return
    ys.sort(); yc = ys[len(ys) // 2]
    for i in range(n):
        if b[i, 1] >= yc: continue
        if lab[i] == CA: lab[i] = CP
        elif lab[i] == PA: lab[i] = PP


def gyrus_names(brain_repo):
    html = open(os.path.join(brain_repo, 'index.html')).read()
    return [g[0] for g in json.loads(re.search(r'const GYD=(\{.*?\});\n', html).group(1))['gyri']]
