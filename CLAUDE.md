# braingame: notes for Claude

A browser game for learning gyral and lobar anatomy, by Matt B (neuroradiologist, teaching-focused). This repo is the game's only home: both datasets, the shared code and the build scripts live here. Keep game work in this repo and its own chat.

## Where things stand (Dec 2026)

- `index.html` is the **Edlow 7T game** ("Paint the gyri"), the harder tier aimed at senior residents, fellows and attendings. It is a self-contained WebGL2 page with no build step.
- It is also published as a private claude.ai artifact: https://claude.ai/artifact/XJU98yqXY8HreQm4osxVkA (slug `f562879a-24c5-45ac-ab83-1af70a32b5ef`). Keep the artifact and `main` in step when publishing.
- **Next planned work**
  1. Bring in the easier entry tier: the **quiz mode and dataset from the brain playground** (`breensmachines/brain`, public). Matt likes the playground quiz as the on-ramp. Both tiers should sit in one game: one select screen ("choose your brain"), one difficulty meter, shared controls.
  2. **Fix border leeway as a constant.** The Tight/Normal/Loose choice gives too little leniency; Matt can't get above about 95% even on Loose with an attempt he's happy with. Measure it rather than guess: score the key against itself with borders shifted by known amounts, and look at where real attempts lose points (stray islands in the key, unlabelled areas, regions merged or split differently). Then pick one leeway and possibly rescale the score so a good-faith attempt lands around 95-100%. Remove the selector afterwards.
  3. The answer key has **no vertices yet for fusiform (20), lateral occipital (24), isthmus (23, merged into cingulate) or circular sulcus (29)**. Matt will relabel and send a new key. Drop it in as `data/key.js` (`window.__KEY=` + the JSON his editor exports) and rerun `tools/build_spread.py`.

## Matt's preferences and constraints

- He picks names himself; offer titles and labels as placeholders.
- Always credit **Edlow et al. and the Athinoula A. Martinos Center, MGH** for the 7T data (footer and README already do).
- **Playground dataset privacy:** this repo is public. Never say or hint anywhere here (code, comments, commits, README, page text) whose brain the playground dataset is. Any MRI volume from it may be public only with the nose cropped; nothing showing a face.
- His **gyral segmentation editor and MPR explorer are private** (separate artifacts, not on GitHub). Never copy editor or explorer code or volumes in here. The game gets only the white surfaces and the exported answer key.
- He wants non-cortical areas (callosum, deep nuclei, medial cut) excluded from scoring so players aren't unfairly penalised.
- Erase removes seeds; free painting was judged too much freedom.
- Difficulty: any Gyri game must rate harder than any Lobes game (lobes 0.05-0.40, gyri 0.50-1.0).

## The current game (index.html)

**Modes**
- Seed the gyri: pick a region, click a gyral crown, and it floods to the sulcal fundi.
- Name it: the camera turns to a highlighted region and the player picks its name.
- Practice gives live per-region feedback; Test scores at the end.

**Targets**
- Lobes: four lobes. Insula, circular sulcus and the anterior cingulate count as frontal; posterior cingulate and isthmus as parietal; parahippocampal as temporal. The cingulate (label 22) is split between frontal and parietal by surface distance to SFG/paracentral vs precuneus (`remap`).
- Gyri: all gyri, optionally restricted to one lobe (other lobes greyed and out of play, `h.t = -3`).

**Scoring** (`overall`, `score`, `eff`)
- Headline: area-weighted share of in-play cortex named the same as the key.
- Per region: share of that region the player got.
- `eff` lets either neighbouring label count within `S.tol` mm (along the surface) of a key border.

**Views and controls**
- Lateral/Medial/Top/Bottom/Front/Back; `frame()` zooms to fit the projected outline.
- Left/Right/Both display filter (`visible()`); Medial with both shown switches to one hemisphere so the cut face shows. Name it draws only the hemisphere asked about.
- Sylvian spread slider: `P + t*D`, normals recomputed.
- Pinch zoom.

**Select screen**
- Slow turntable (off under reduced motion) and a difficulty meter (`difficulty`, `RANKS`).
- Brain tint goes cool, then gold, then red, then charred with shader fire, rim glow, CSS glow and canvas embers from 0.86 ("On fire").
- No lobe colours or outlines before Start (no spoilers).
- Sulcal depth shading is always on.

**Submit** asks the player to check every surface and whether they've spread the Sylvian fissure, then score.

**Rendering**
- Own WebGL2 renderer. Picking uses an ID buffer.
- Flood: geodesic cost = max depth along path + 0.15 × path length (`flood`).
- Lighting: key + fill + rim, baked AO, soft tone curve.

## Data files

| file | what | made by |
|---|---|---|
| `data/surf/lh.js`, `rh.js` | Edlow white surfaces, base64 fields `nv nf v f d x` (v in 0.2 mm native voxel index coords; d sulcal depth) | exported from the private explorer |
| `data/key.js` | answer key: `gyri`, `lobes`, `merge`, per-vertex deflated Int8 labels `lh`/`rh` (-1 unlabelled; 31 callosum; 32 deep grey/ventricle walls) | Matt's editor, "Download answer key" |
| `data/spread.js` | Sylvian spread, deflated Int16 per vertex xyz /100 mm in page world (x left, y up, z forward) | `tools/build_spread.py` |
| `data/ao.js` | ambient occlusion, deflated Uint8 per vertex | `tools/build_ao.py` |

## Build scripts (tools/)

Python 3 with numpy and scipy.
- `python3 tools/build_spread.py /path/to/brain` transfers the playground's spread field gyrus by gyrus:
  - affine fitted on gyral centroids (rms about 6.5 mm left, 8.5 mm right);
  - nearest same-label playground vertex;
  - 250 mesh-smoothing passes with the insula fixed.
  
  The playground field is elastic: the frontal operculum lifts 12-33 mm, the temporal operculum drops 15-40 mm, the vertex and medial surface give 2-5 mm, and the occipital lobe and insula barely move.
- `python3 tools/build_ao.py` bakes AO (160 directions, depth-map visibility, normal offset 1.2 mm). It uses the unspread surface.
- `tools/edlow_acpc.json`: AC point and AC-PC rotation for native -> aligned mm (`common.native_to_aligned`).
- `tools/playground.py` reads the playground's surfaces, labels and spread field from a checkout of `breensmachines/brain`. Its gyral label scheme matches the answer key's indices.

Both build scripts reproduce the committed data files exactly.

## Known rough edges

- At full spread the inner opercular walls stretch into "curtains"; the right hemisphere opens less than the left.
- AO is baked for the unspread surface.
- Test pages headlessly with Playwright + Chromium (`--use-angle=swiftshader --enable-unsafe-swiftshader`), served by `python3 -m http.server`. Wait for `#load` to be hidden; the surfaces are ~25 MB.
