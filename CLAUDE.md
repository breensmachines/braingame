# braingame: notes for Claude

"Brain Game": a browser game for learning gyral and lobar anatomy, by Matt B (neuroradiologist, teaching-focused). This repo is the game's only home: both datasets, the shared code and the build scripts live here. Keep game work in this repo and its own chat.

## Where things stand (Dec 2026)

- `index.html` holds **both tiers** behind one select screen ("Choose your brain"), one difficulty meter and shared controls. It is a self-contained WebGL2 page with no build step.
  - **Starter brain** (`S.brain==='pg'`, the entry tier, default for new visitors): the brain playground's pial surface and its quiz (Name it / Find it; levels 1-5 Beginner..Expert; lobes, gyri and sulci), shown on the 3D surface or on **MRI slices** (`QZ.board`).
  - **7T brain** (`S.brain==='edlow'`): the Edlow game, the harder tier aimed at senior residents, fellows and attendings.
  - Only the chosen brain loads (pg 11 MB, Edlow 28.5 MB); the choice is remembered in localStorage (`braingame-brain`).
- It is also published as a private claude.ai artifact: https://claude.ai/artifact/XJU98yqXY8HreQm4osxVkA (slug `f562879a-24c5-45ac-ab83-1af70a32b5ef`). Keep the artifact and `main` in step when publishing.
- **Next planned work**
  1. ~~Bring in the easier entry tier~~ (done Dec 2026, merged to `main` and published to the artifact). "Starter brain" and "7T brain" are placeholder names for Matt to replace.
  2. **Fix border leeway as a constant.** The Tight/Normal/Loose choice gives too little leniency; Matt can't get above about 95% even on Loose with an attempt he's happy with. Measure it rather than guess: score the key against itself with borders shifted by known amounts, and look at where real attempts lose points (stray islands in the key, unlabelled areas, regions merged or split differently). Then pick one leeway and possibly rescale the score so a good-faith attempt lands around 95-100%. Remove the selector afterwards.
  2b. ~~Starter brain relabel~~ Done (Dec 2026): the playground now labels gyri with a seed/sulcus-stop flood computed in its page (`seedFlood`, baked seeds, `MW_ADD`), not in its label files. `tools/playground.py` ports that flood exactly (checked vertex for vertex against the playground's own JS in Node), so `build_pg.py`, `build_pg_mri.py` and `build_spread.py` use the new labels. If Matt changes the baked seeds again, rerun those three.
  3. ~~New answer key~~ Done (Dec 2026): the key now labels fusiform (20) and lateral occipital (24); isthmus (23) stays merged into cingulate and circular sulcus (29) into insula. `data/spread.js` was rebuilt from it. For any later key: drop it in as `data/key.js` (`window.__KEY=` + the JSON his editor exports, no trailing newline) and rerun `tools/build_spread.py` with the playground path.

## Matt's preferences and constraints

- He picks names himself; offer titles and labels as placeholders.
- Always credit **Edlow et al. and the Athinoula A. Martinos Center, MGH** for the 7T data (footer and README already do).
- **Playground dataset privacy:** this repo is public. Never say or hint anywhere here (code, comments, commits, README, page text) whose brain the playground dataset is. Any MRI volume from it may be public only with the nose cropped; nothing showing a face.
- His **gyral segmentation editor and MPR explorer are private** (separate artifacts, not on GitHub). Never copy editor or explorer code or volumes in here. The game gets only the white surfaces and the exported answer key.
- He wants non-cortical areas (callosum, deep nuclei, medial cut) excluded from scoring so players aren't unfairly penalised.
- Erase removes seeds; free painting was judged too much freedom.
- Difficulty: any Gyri game must rate harder than any Lobes game (lobes 0.05-0.40, gyri 0.50-1.0). The starter quiz on the surface spans 0.04-0.42 (`QDIFF` by level, +0.07 for Find it); on MRI 0.48-0.90 (0.48 + 0.09 per level, +0.06 for Find it), harder than any surface option as Matt asked. Placeholders for Matt to tune.

## The starter brain quiz (index.html, `setupPG` .. `selectBrain`)

Ported from the playground's quiz onto this page's renderer; keep it faithful to the playground unless Matt asks otherwise.
- Each question picks a hemisphere, a kind (lobe / gyrus / sulcus, mixed by `TIERS[t].mix`) and a teaching view (`QVIEW`, `QLVIEW`, `SDEF[k][3]`); insula and Heschl's questions open the Sylvian spread.
- Levels (`TIERS`): what is asked, how finely gyri are split (`gyriItems`: coarse / binned / half / split), number of choices, same-lobe decoys at 4-5.
- Name it: the region lights in a new random hue on the asked hemisphere (both for the interhemispheric fissure), the rest goes grey; keys 1-8 answer, Enter for next.
- Find it: click the region; sulcus questions light the sulcus under the pointer in the complementary hue (`sulAt` searches 8 rings of neighbours).
- Sulci (`sulcInit`) are computed in the page on first Start with the playground's algorithm, run in its RAS frame so results match: deep vertices look out along their smoothed normals for the opposite bank, and the gyral pair names the sulcus.
- Score, streak and best streak (per level and game, localStorage `braingame-pg-best-<level>-<game>`). It runs until New game, like the playground.
- **MRI slices, beta** (`mrLoad` .. `mrEnsure`): labelled beta in the UI. The starter brain's labels now come from the seed-flood method, which cleaned up most of the deep white-matter intermingling; Matt decides when to drop the beta label. the same questions (lobes and gyri only, no sulci) on the starter brain's skull-stripped T1, one pane with Axial/Coronal/Sagittal, slice slider, wheel and arrow keys, radiological convention (R on screen left; A/P on sagittal). Each question opens on a plane and slice that show the target well (`mrFrame`). Name it tints the target in every slice; Find it takes a click, with one voxel of leeway in plane, and ignores clicks on unlabelled voxels. After an answer it jumps to a slice that shows the target if the current one doesn't.
- Lobes: Beginner uses the four classic lobes, split as in the 7T game (insula and circular sulcus frontal, parahippocampal temporal, cingulate split frontal/parietal by surface distance; `lobe4Init`, `lobeOf`). Novice uses the playground's six (limbic and insula their own). Higher levels ask no lobe questions.

## The 7T game (index.html)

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

**Select screen ("lobby", shared by both brains; `body.lobby`, `lobby()`)**
- Matt wanted it more video-gamey and less plain: always-dark arcade theme, "BRAIN GAME" logo in Russo One (Google Fonts, falls back to Archivo), the menu as a glass panel on the left.
- Animated background (`#bg`): a slow neural network whose links carry sparks; tinted by difficulty on the select screen, faint and blue in play; still under reduced motion.
- The preview brain is small and not interactive (it is only a picture of the difficulty and a preview): slow turntable on a glowing pedestal that starts facing the player whenever the select screen opens or the brain changes (`faceUser`; zoom fitted to the side view) and keeps turning even under reduced motion, at Matt's request, then rank, a 12-block meter and a pulsing Start in `#hud` (`hud()`, `showDiff`).
- Difficulty colour (`HEAT`, `heatRGB`, matched in the shader): mint and aqua when chill, then gold, orange, red, then charred with shader fire, rim glow, CSS glow and canvas embers from 0.86 ("On fire"). The same colour drives `--tint` (buttons, headings, logo, network).
- Globes and optic apparatus from the playground (`data/eyes.js`, `eyesFrame`): two yoked eyes (one shared gaze, aimed from their midpoint) with painted irises that follow the cursor only while it is within 62 degrees of straight ahead (their field of view), drifting back to straight ahead otherwise, optic nerves whose front segment bends with the eye, and the blended chiasm/tracts mesh. Drawn only on the select screen, untinted. On the 7T brain they are placed by an affine fitted on gyral centroids.
- No lobe colours or outlines before Start (no spoilers).
- Sulcal depth shading is always on.

**First-game tips** (`TIPS`, `tour`, `maybeTour`): on the first 3D game (any brain), a spotlight, arrow and note for each of: drag to rotate, the Sylvian spread slider, the Medial view button. Shown once (localStorage `braingame-tips-v1`); the "?" button at the bottom right of the stage replays them. Not shown on the MRI board.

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
| `data/eyes.js` | globes and optic apparatus for both brains (`pg`, `edlow`): centres, radius, rest gaze, free nerve polylines, deflated chiasm/tracts mesh (Int16 /100 mm, page world) | `tools/build_eyes.py` |
| `data/pg/mri.js` | starter brain MRI: `dims` [nx,ny,nz], `o` LPS mm of voxel 0, deflated `img` (Uint8 skull-stripped T1, brain only, no face) and `lab` (Uint8: 0 none, else 1 + gyrus + 64 if right; cingulate 22 anterior/frontal, 23 posterior/parietal); arrays [z][y][x], 1 mm, x left+, y posterior+, z superior+ | `tools/build_pg_mri.py` |
| `data/pg/lh.js`, `rh.js` | starter brain: `nv nf lo hi dmax` plus deflated `v` (Uint16 xyz quantised between lo and hi, page world), `f` faces, `d` depth (mm = d/255*dmax), `g` gyral label (key scheme, isthmus merged into cingulate, 30 medial wall), `D` spread (Int16 /100 mm), `ao` | `tools/build_pg.py` |

## Build scripts (tools/)

Python 3 with numpy and scipy.
- `python3 tools/build_spread.py /path/to/brain` transfers the playground's spread field gyrus by gyrus:
  - affine fitted on gyral centroids (rms about 6.5 mm left, 8.5 mm right);
  - nearest same-label playground vertex;
  - 250 mesh-smoothing passes with the insula fixed.
  
  The playground field is elastic: the frontal operculum lifts 12-33 mm, the temporal operculum drops 15-40 mm, the vertex and medial surface give 2-5 mm, and the occipital lobe and insula barely move.
- `python3 tools/build_ao.py` bakes AO (160 directions, depth-map visibility, normal offset 1.2 mm; `common.bake_ao`). It uses the unspread surface.
- `python3 tools/build_pg.py /path/to/brain` exports the starter brain from the playground (surface, depth, cleaned gyral labels, spread field, AO). No MRI volumes are copied.
- `python3 tools/build_pg_mri.py /path/to/brain` exports the skull-stripped T1 (largest component only, cropped, windowed to 8 bits) and labels each brain voxel from the nearest pial vertex it lies beneath (within 5 mm). Only the skull-stripped series: never the full T1, which shows the face.
- `python3 tools/build_eyes.py /path/to/brain` exports the playground's globes (EYES), blended optic mesh and free nerve segments (OPT2), for the starter brain directly and for the 7T brain through an affine fitted on gyral centroids of both hemispheres.
- `tools/edlow_acpc.json`: AC point and AC-PC rotation for native -> aligned mm (`common.native_to_aligned`).
- `tools/playground.py` reads the playground's surfaces, labels and spread field from a checkout of `breensmachines/brain`. Labels are recomputed with `seed_flood` (a line-for-line port of the playground's `seedFlood` with its `BAKED_SEEDS` and `MW_ADD`), so they match what the playground shows. Its gyral label scheme matches the answer key's indices.

All five build scripts reproduce the committed data files exactly.

## Known rough edges

- At full spread the inner opercular walls stretch into "curtains"; the right hemisphere opens less than the left.
- AO is baked for the unspread surface.
- Test pages headlessly with Playwright + Chromium (`--use-angle=swiftshader --enable-unsafe-swiftshader`), served by `python3 -m http.server`. Wait for `#load` to be hidden; the surfaces are ~25 MB.
