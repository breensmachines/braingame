# braingame: notes for Claude

"Brain Game": a browser game for learning gyral and lobar anatomy, by Matt B (neuroradiologist, teaching-focused). This repo is the game's only home: both datasets, the shared code and the build scripts live here. Keep game work in this repo and its own chat.

## Where things stand (Dec 2026)

- `index.html` holds **both tiers** behind one select screen ("Choose your brain"), one difficulty meter and shared controls. It is a self-contained WebGL2 page with no build step.
  - **The main game** (`S.brain==='pg'`; Matt, Jan 2027: not called "Starter brain" any more, it is simply the game until he has a library of well-annotated brains; shown by default): the brain playground's pial surface and its quiz (Name it / Find it; levels 1-5 Beginner..Expert; lobes, gyri and sulci), shown on the 3D surface or on **MRI slices** (`QZ.board`); plus **Seed** (`QZ.type==='seed'`, `pgSeed()`), the 7T seed game run on the starter brain.
  - **7T brain, beta** (`S.brain==='edlow'`): the Edlow game. Matt hasn't fixed its gyral anatomy yet, so it is offered as a small "7T brain · Beta" pill above the menu (`brainPick`, `.brainalt`), with a "Back to the main game" button while it is on.
  - Only the chosen brain loads (pg 11 MB, Edlow 28.5 MB); the choice is remembered in localStorage (`braingame-brain`).
- It is also published as a private claude.ai artifact: https://claude.ai/artifact/XJU98yqXY8HreQm4osxVkA (slug `f562879a-24c5-45ac-ab83-1af70a32b5ef`). Keep the artifact and `main` in step when publishing.
- **Next planned work**
  1. ~~Bring in the easier entry tier~~ (done Dec 2026, merged to `main` and published to the artifact). Names are placeholders for Matt to replace.
  2. **Fix border leeway as a constant.** The Tight/Normal/Loose choice gives too little leniency; Matt can't get above about 95% even on Loose with an attempt he's happy with. Measure it rather than guess: score the key against itself with borders shifted by known amounts, and look at where real attempts lose points (stray islands in the key, unlabelled areas, regions merged or split differently). Then pick one leeway and possibly rescale the score so a good-faith attempt lands around 95-100%. Remove the selector afterwards.
  2b. ~~Starter brain relabel~~ Done (Dec 2026): the playground now labels gyri with a seed/sulcus-stop flood computed in its page (`seedFlood`, baked seeds, `MW_ADD`), not in its label files. `tools/playground.py` ports that flood exactly (checked vertex for vertex against the playground's own JS in Node), so `build_pg.py`, `build_pg_mri.py` and `build_spread.py` use the new labels. If Matt changes the baked seeds again, rerun those three.
  2c. **Fusiform split** (Dec 2026, as in the playground): the starter brain's label 20 is "Fusiform gyrus, temporal part" (temporal lobe) and a new label 31 is "Fusiform gyrus, occipital part" (occipital lobe; `PGN`/`PGL` index 31). In the key scheme 31 means non-cortical, so `loadPG` maps 31 -> 20 for `BR.pg.key` (the Seed game and anything else keyed to the answer key treat the fusiform as one gyrus), and `build_spread.py` merges 31 into 20 before matching the 7T key. The quiz bins the two parts as "Fusiform gyrus" (`BIN_FUS`, level 4) and asks the parts at Expert (`OB_G[5]`); the collateral and occipitotemporal sulci border both parts, and the occipitotemporal sulcus also takes the lateral occipital gyri on its outer side.
  2d. **Cingulate and paracentral split** (Dec 2026, as in the playground): label 22 is "Cingulate gyrus, anterior part", 9 "Paracentral lobule, anterior part", and new labels 32 "Cingulate gyrus, posterior part" (isthmus merged in) and 33 "Paracentral lobule, posterior part"; the playground splits them by a coronal plane through the medial end of the central sulcus (`splitParts`, ported in `tools/playground.py`). `loadPG` folds 32 -> 22 and 33 -> 9 for `BR.pg.key` (key scheme), `build_spread.py` folds them likewise, and `build_pg_mri.py` writes the posterior cingulate as code 23 (`mrCode` reads it back as 32). Beginner's four lobes now take the cingulate split from these labels (`lobe4Init`). Matt: the paracentral parts count as precentral (anterior) and postcentral (posterior): `pclHit`/`pclOk` in the quiz, `h.pcl` in the Seed game's `eff`. The quiz bins each pair as "Cingulate gyrus"/"Paracentral lobule" and asks the parts at Expert.
  3. ~~New answer key~~ Done (Dec 2026): the key now labels fusiform (20) and lateral occipital (24); isthmus (23) stays merged into cingulate and circular sulcus (29) into insula. `data/spread.js` was rebuilt from it. For any later key: drop it in as `data/key.js` (`window.__KEY=` + the JSON his editor exports, no trailing newline) and rerun `tools/build_spread.py` with the playground path.

## Matt's preferences and constraints

- He picks names himself; offer titles and labels as placeholders.
- Always credit **Edlow et al. and the Athinoula A. Martinos Center, MGH** for the 7T data (footer and README already do).
- **Playground dataset privacy:** this repo is public. Never say or hint anywhere here (code, comments, commits, README, page text) whose brain the playground dataset is. Any MRI volume from it may be public only with the nose cropped; nothing showing a face.
- His **gyral segmentation editor and MPR explorer are private** (separate artifacts, not on GitHub). Never copy editor or explorer code or volumes in here. The game gets only the white surfaces and the exported answer key.
- He wants non-cortical areas (callosum, deep nuclei, medial cut) excluded from scoring so players aren't unfairly penalised.
- Erase removes seeds; free painting was judged too much freedom.
- Difficulty (`difficulty`), Matt's rules (Dec 2026), on one 0-1 scale (ranks Gentle <0.2, Fair <0.42, Tough <0.66, Brutal <0.86, On fire):
  - Jan 2027: the two brains are about equally hard, and Seed is only slightly harder than Name it (it used to be rated far harder). Name it: lobes 0.08, gyri of one lobe 0.24, all gyri 0.34. Seed (either brain, same numbers): lobes 0.18, gyri of one lobe 0.34, all gyri 0.44.
  - Both hemispheres: Seed +0.06 lobes, +0.08 gyri; Name it +0.03 (the side-to-side step).
  - With these numbers nothing reaches "On fire" (0.86); the top is about 0.78 (Expert Find it on MRI), and Seed tops out about 0.67. Matt to decide whether to rescale.
  - Seed modifiers: Test +0.04, Tight leeway +0.04 (Loose -0.03), no outlines +0.03, no lobe colours on gyri +0.04. Name it: Test +0.03.
  - Starter quiz: the level is the obscurity: surface 0.04 / 0.12 / 0.22 / 0.32 / 0.40, Find it +0.04. MRI is moderately harder for lobes and main gyri but much harder for obscure ones (it depends on the plane): +0.08 / 0.12 / 0.20 / 0.28 / 0.34 by level.
  - Within the same settings gyri still rate above lobes; the old "every gyri game above every lobes game" rule is gone (a hard Seed lobes game can outrank an easy Name gyri game).
  - All numbers are placeholders for Matt to tune.

## The starter brain quiz (index.html, `setupPG` .. `selectBrain`)

Ported from the playground's quiz onto this page's renderer; keep it faithful to the playground unless Matt asks otherwise.
- Each question picks a hemisphere, a kind (lobe / gyrus / sulcus, mixed by `TIERS[t].mix`) and a teaching view (`QVIEW`, `QLVIEW`, `SDEF[k][3]`); insula and Heschl's questions open the Sylvian spread.
- Levels (`TIERS`) follow Matt's obscurity grading (`OB_G`, `OB_S`), cumulative, each leaning toward what it adds (`favor`); decoys come only from structures the level includes:
  1 Beginner: four lobes; central sulcus, Sylvian and interhemispheric fissures; pre/postcentral and cingulate gyri. 3 choices.
  2 Novice: + six lobes; SFG/MFG/IFG, STG/MTG/ITG; parieto-occipital, calcarine and cingulate sulci. 4 choices.
  3 Intermediate: + parietal and medial gyri (SPL, SMG, angular, precuneus, paracentral, cuneus, lingual), insula, orbital gyri, gyrus rectus; main lateral sulci and circular sulcus. 5 choices.
  4 Advanced: + frontal and temporal poles, fusiform, parahippocampal, lateral occipital, Heschl's; basal sulci. 6 choices, same-lobe decoys.
  5 Expert: everything with IFG and insula split into parts. 8 choices, mostly neighbours.
  Matt graded 1-2 explicitly ("the rest become harder from there"); the 3/4 split is Claude's and his to adjust.
- Name it: the region lights in a new random hue on the asked hemisphere (both for the interhemispheric fissure), the rest goes grey; keys 1-8 answer, Enter for next.
- Find it: click the region; sulcus questions light the sulcus under the pointer in the complementary hue (`sulAt` searches 8 rings of neighbours).
- Sulci (`sulcInit`) are computed in the page on first Start with the playground's algorithm, run in its RAS frame so results match: deep vertices look out along their smoothed normals for the opposite bank, and the gyral pair names the sulcus.
- Score, streak and best streak (per level and game, localStorage `braingame-pg-best-<level>-<game>`). It runs until New game, like the playground.
- **MRI slices** (`mrLoad` .. `mrEnsure`): no longer beta (Matt vouched for it, Jan 2027, after the seed-flood labels cleaned up the deep white-matter intermingling). The same questions (lobes and gyri only, no sulci) on the starter brain's skull-stripped T1, one pane with Axial/Coronal/Sagittal, slice slider, wheel and arrow keys, radiological convention (R on screen left; A/P on sagittal). Each question opens on a plane and slice that show the target well (`mrFrame`): Matt's picks in `MR_PICK` first (key from `mrKey`: `l4:`/`l6:` + lobe for the four- and six-lobe schemes, else the item key such as `g:Fusiform gyrus`; `pl` = planes to choose from at random, `sl[h][plane]` = a pinned slice per side), otherwise automatically: a plane where the target's largest cross-section is at least half its best, and a slice where it is at least 70% of that plane's largest. Switching planes is linked (`mrGo`, Matt, Dec 2026: it used to drop you on the middle slice, i.e. the midline on sagittal): the new plane opens on the pinned slice for it if there is one (`MP.pin`), else on the slice through the target's centroid on the slice in view (`mrCentroid`), falling back to the target's best band nearest that (`MP.C`). A locator (`mrScout`, `#mScout`, top right) shows a scout image (axial for sagittal and coronal, coronal for axial) with the current slice line, the midline dashed (`mrMid`, from the label map's hemisphere bit) and R/L, plus a badge: LEFT (amber) / RIGHT (blue) and mm from midline on sagittal; tap or drag it to move the slice. Name it tints the target in every slice; Find it takes a click, with one voxel of leeway in plane, and ignores clicks on unlabelled voxels. After an answer it jumps to a slice that shows the target if the current one doesn't.
- Lobes: Beginner uses the four classic lobes, split as in the 7T game (insula and circular sulcus frontal, parahippocampal temporal, cingulate split frontal/parietal by surface distance; `lobe4Init`, `lobeOf`). Novice uses the playground's six (limbic and insula their own). Higher levels ask no lobe questions.

## MRI plane picker (private, dev only)

Matt picks which plane (and optionally which slice, per side) each MRI question opens on in a separate private artifact, "Brain Game plane picker (dev)": https://claude.ai/artifact/59AaxNoxaWdUG9zqPDdn76 (slug `2188697a-be31-45ed-8d21-71878419a355`). It is a copy of this page with a dev overlay injected inside the main script block; its code is deliberately not in this repo. Picks are saved to that artifact's db (collection `planes`, one document per question: `{key, pl, sl, t}`; owner/editors only). To bring them into the game: read them with the artifact db tools (`db_list` on `planes`) and write them into `MR_PICK` in index.html, then publish. Built in on 29 Dec 2026 (31 questions), updated 30 Dec 2026 (38: + fusiform, cingulate and paracentral parts, middle frontal gyrus; the rest stay automatic); slices are pinned for the left side only, so right-side questions use Matt's planes with an automatically chosen slice.

## Seed on the starter brain (`pgSeed()`)

The 7T seed game's code runs unchanged on the starter brain: `BR.pg.key` is the starter's seed-flood labels (same label scheme as the answer key), `LOBE` defaults to `KLOBES` (the key's lobe list), and `shown`, `dispUI`, `colours`, `setup` and `difficulty` branch on `pgSeed()`. The setup panel is the 7T one with the starter's Name it / Find it / Seed switch (`qTypeClick`). Rated the same as the 7T seed game.

## Coins, streaks and multipliers (`COIN`, `award`, `rightAnswer`, `comboHTML`)

Matt asked for a high-dopamine, Candy Crush-style layer.
- A persistent coin bank in the header (localStorage `braingame-coins`), with a sound toggle (`braingame-mute`; tiny WebAudio blips, no audio files).
- Every right answer in a quiz (starter Name it / Find it, 3D or MRI, and the 7T Name it) pays (20 + 80 x difficulty) x a streak multiplier: x1, x2 from 5 in a row, x3 from 10, x4 from 16, x5 from 25 (`TIER_AT`). Matt (Dec 2026) found the first version too generous: make them earn it. Coins burst from the answer and fly along a curve into the bank, which ticks up and bumps as each lands.
- A badge in the quiz panel shows the multiplier and a bar to the next tier; tier-ups get a "Combo xN!" banner and fanfare, streak milestones (8, 20, 30, 50, 75) a cheer banner (placeholder words for Matt to rename). A wrong answer after a streak of 5+ shows "Streak lost".
- Seed games pay only for the part of the score above 50%: ((score - 0.5) / 0.5)^2 x (300 + 2000 x difficulty) x hemispheres, half in practice, with Great / Amazing / Perfect banners at 80 / 90 / 97%.
- Reduced motion: no flying coins, the bank just updates and bumps. Nothing is spent yet; coins are only a score.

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
- Lateral/Medial/Top/Bottom/Front/Back; `frame()` zooms to fit the projected outline. Top and Bottom put anterior at the top of the screen (Matt: the ventral view must not be upside down); when the camera looks straight up or down its up vector follows the orbit (`up` in `mats`/`frame`/`camRay`/`orient`), so dragging through the poles doesn't flip.
- Left/Right/Both display filter (`visible()`); Medial with both shown switches to one hemisphere so the cut face shows. Name it draws only the hemisphere asked about.
- Sylvian spread slider: `P + t*D`, normals recomputed.
- Pinch zoom.

**Layout: one screen, no page scroll** (Matt, Dec 2026: on tablet Start was below the fold; on phone the questions were below the brain)
- `body` is a 100dvh flex column: header, `.wrap` grid, one-line credits footer (`<details>`; the summary keeps the Edlow / Martinos Center, MGH credit, "Credits" expands the full citation). Only panels scroll, never the page.
- `.wrap` grid: desktop and sideways tablets have the panel on the left (`.side`, rows 1-2), the stage (row 1) and, on the select screen, the rank/meter/Start bar `#hud` under the stage (row 2; it is no longer inside the stage).
- Phones and portrait tablets (`max-width:760px`, or portrait up to 1100px): stacked. Stage on top (takes the spare height), panel below (content height, capped at 50dvh in play and 46dvh on the select screen, scrolls inside), Start docked as a bar at the bottom. View buttons in one row, tools along the bottom of the stage, smaller orientation box.
- Sideways phones (landscape, height <= 560px): panel 300px on the left, compact header, tools in one row along the bottom.
- Quiz actions are one row (`.qfoot`: score, New game, Skip/Next). Key numbers on choices are hidden on touch screens (`pointer:coarse`), and touch gets touch wording (`TOUCH`).
- The stage changes size as the panel below it does, so a ResizeObserver on `#cv` re-runs `frame()` (on the select screen it refits to the side view, as `faceUser` does).
- MRI on touch: swipe up/down on the image pages slices (8 px per slice; a swipe is not a click).

**Select screen ("lobby", shared by both brains; `body.lobby`, `lobby()`)**
- Matt wanted it more video-gamey and less plain: always-dark arcade theme, "BRAIN GAME" logo in Russo One (Google Fonts, falls back to Archivo), the menu as a glass panel on the left.
- Animated background (`#bg`): a sparse net of neurons (soma, dendrites, curved axons). Neurons fire at random (more often the harder the game); the soma flashes and a spike runs down each axon; the neuron it reaches may fire in turn unless refractory. Tinted by difficulty on the select screen, faint and blue in play; still under reduced motion.
- **Mascot** (`MASC`, `mascot()`, Matt, Jan 2027; he is rolling the brain out as the brand mascot): no turntable. The brain floats in place like Lakitu (Matt: little tilt, stay pointed at the player, faster): a springy vertical bob (about 0.7 Hz, 5 mm, quick at the bottom, hanging at the top), a slight nose-dip that follows it and a faint sway, all on the camera (`cam.az`/`el`, `cam.ctr` around `MASC.ctr0` from `fit()`). A drag on the background spins it (`MASC.spin`, fling), then it turns back to face the player. Grab the brain (`mascotGrab` picks a vertex; any button): local and global together (Matt, Jan 2027): the whole hemisphere shifts a little (weight 0.12), the lobe under the pointer stretches out (+0.55, `lobeOf3`: 0 at the lobe's border to 1 at 14 mm inside it, so it pulls out of its sulci rather than tearing) and the grabbed gyrus further (+0.55 over a 30 mm patch; Matt: more local, less lobe), normalised so the grabbed point follows the pointer; Mario 64 style, softly capped at 45 mm, and springs back with a jiggle; then he glares (`MASC.glare`, 1.55 s; Matt: with the mouse left still it didn't read as a reaction): at the pulled spot, then at the player (the camera, not the cursor), then back at the spot, eyes aimed clamped to 52 degrees of their rest gaze by `fovClamp`, with a slight frown) before the shiver: a Sylvian ripple (`applySpread`) and a small "no" head shake. After a shiver (brain or eye) there is a 30% chance of a full Sylvian spread (`MASC.wantSpread`, played as the spread idle). Grab an eye (ray vs globe): it pulls out as far as you like; the optic nerve straightens and thins as it goes taut (`MASC.taut`), the brain winces (the frontal cortex over the eyes, `browOf`, pulled toward them); on release the eye snaps back on a stiff spring and the brain flinches (surprise: brows raised, a jolt back, shiver, shake). Deformations are composed per frame in `mascotCompose` (positions only; normals left as they were). Kept subtle on purpose.
- A pulled eye is kept inside the stage (`eyeClamp`: the pointer is clamped so the globe keeps its on-screen radius from every edge). At rest he sits in a 3/4 view turned toward the menu (Matt, Jan 2027; `menuDir`, `MASC.turn` = 0.44 rad (split the difference after 0.72 was too much), +az turns the face to screen left): toward the menu on the left on wide screens; when stacked, 3/4 to the left and looking a little down at the menu. The eyes' rest gaze leans toward the menu too.
- Cursor is a grab hand over the stage on the select screen. The view resets to face the player whenever the select screen opens or the brain changes (`faceUser`); the zoom (`lobbyFit`) fits the side view and the turned rest poses (0, ±0.5 rad) so the far globe, drawn even with one hemisphere shown, never runs off the stage; it reruns on resize and on a hemisphere change; below the stage, rank, a 12-block meter and a pulsing Start in `#hud` (`hud()`, `showDiff`).
- **Idle animations** every 8-14 s, never the same twice in a row (`idle`, `idleStart`, `IDLE_DUR`; Matt, Jan 2027): Sylvian stretch; eye bulge; **book** (the frontal poles swing apart about 9 degrees on a hinge at the occipital poles while the medial surfaces ripple toward the player); **spin** (one turn with a hop, no dizziness: Matt); **double spin** (`spin2`: two fast turns, then he keeps turning ever more slowly while dizzy (Matt: so the player feels a little woozy too), the momentum running out just as he faces the player again: a woozy wobble, eyes rolling round, four stars circling over the head on the `#stars` canvas); **woozy** (the dizzy part alone, played after a hard fling: `MASC.flung` counts how far a fling turns him, over 1.1 turns sets `MASC.wantDizzy`, so the dizziness starts while he is still coasting); **backflip** (crouch, hop with a nose-up flip, little bounce on landing); **drift** (the hemispheres drift 20 mm apart and come back with a soft bump); **eye roll** (up and over, left to right, brows lifting); **belly** (rolls about 70 degrees to show the ventral surface, eyes peeking back at the player, and waves the left temporal lobe, bent about a vertical hinge 45% of the way along it). **skull** (Matt, Jan 2027: an explosion in reverse): seven cartoon bones, neurocranium only (`data/skull.js`, `SK`, `skullLoad`: frontal, parietals, occipital, temporals, sphenoid; Matt: a bone that is shown is shown whole, and no zygomatic bones) fly in from fully off screen (Matt), each along its outward direction flattened onto the screen plane, tumbling, and clack into place one at a time, half a second apart (occipital first, frontal last). He reacts to each (Matt): his eyes follow the incoming bone, and on landing he is knocked away from it (5 mm and a small tip, a damped wobble) with brows and eyes popping. Encased, he peeks up at the helmet, shakes, and the bones blow off again. Drawn per bone with its own matrix on top of `MASC.Mx.mid`. **Sphenoid goose** (`skull2`, Matt, Jan 2027): the sphenoid swoops up from straight below and curls back to goose him in the backside; he leaps (up, nose up, eyes bulging, brows up, looking down and back), the sphenoid slides into place under him (its matrix undoes his leap via `M4.inv`, so it stays put in the world) and he lands on it with a thunk; the other six bones then fly in from off screen, he peeks up at them, shakes, and they all blow off. Rigid moves use a per-draw model matrix in the shader (`uniform mat4 M`, `MASC.Mx` = lh / rh / mid for eyes and optic apparatus, built from `IDLE.mid` and `IDLE.hemi`; normals rotate too, so lighting stays right; each eye follows its own hemisphere via `MASC.eyeOff`); bends (medial ripple, temporal wave) go through `IDLE.def` in `mascotCompose`. Whole-body tricks (`IDLE_BODY`) ignore grabs until they finish; a grab otherwise stops the idle (`idleStop`). No overlaps (Matt: the spread used to cut in halfway through the shiver): an idle starts only when the mascot isn't busy (`busy()` counts a pending shiver or flinch too), and the shiver's ripple stands aside while the spread idle runs.
- **Secret emote menu** (Matt, Jan 2027; `#emoBtn`, `#emo`, `EMOTES`, `emoMenu`): a faint dot at the top right of the stage on the select screen opens a list of every idle (names are placeholders); picking one stops the current idle and plays it (not while grabbing).
- Difficulty colour (`HEAT`, `heatRGB`, matched in the shader): mint and aqua when chill, then gold, orange, red, smouldering from 0.55 (glowing sulcal cracks, char, a few embers, faint stage glow), then full shader flames, rim glow, CSS glow and embers from 0.86 ("On fire"). The same colour drives `--tint` (buttons, headings, logo, network).
- Globes and optic apparatus from the playground (`data/eyes.js`, `eyesFrame`): two yoked eyes (one shared gaze, aimed from their midpoint) with painted irises that follow the cursor only while it is within 62 degrees of straight ahead (their field of view), drifting back to straight ahead otherwise, optic nerves whose front segment bends with the eye, and the blended chiasm/tracts mesh. Drawn only on the select screen, untinted, and kept inside the frame (`frame` includes them). Both globes are drawn even when only one hemisphere is shown (`eyeSides`; Matt, Jan 2027). On the 7T brain they are placed by an affine fitted on gyral centroids, and only the globes are drawn (no nerves or chiasm: they clipped oddly and dangled with one hemisphere).
- No lobe colours or outlines before Start (no spoilers).
- Sulcal depth shading is always on.

**First-game tips** (`TIPS`, `TIPS_MRI`, `tour`, `maybeTour`): on the first 3D game (any brain), a spotlight, arrow and note for each of: drag to rotate, the Sylvian spread slider, the Medial view button (localStorage `braingame-tips-v1`). On the first MRI game: check other planes (Matt wants this stressed: obscure gyri depend on the plane), page through slices, radiological convention (`braingame-tips-mri-v1`). The "?" button replays the set for the current board.

**Orientation box** (`orient`, `#orient`, bottom right in 3D play): the anatomical direction each screen side points to (A/P/L/R/S/I) plus a small cube turning with the brain.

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
| `data/skull.js` | cartoon cranium for the select screen, both brains: per bone `v` (Int16 xyz /50 mm, page world), `f`, `e` (Uint8, 255 on sutures and edges) | `tools/build_skull.py` |
| `data/pg/lh.js`, `rh.js` | starter brain: `nv nf lo hi dmax` plus deflated `v` (Uint16 xyz quantised between lo and hi, page world), `f` faces, `d` depth (mm = d/255*dmax), `g` gyral label (key scheme, isthmus merged into cingulate, 30 medial wall, 31 fusiform occipital part), `D` spread (Int16 /100 mm), `ao` | `tools/build_pg.py` |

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
- `python3 tools/build_skull.py /path/to/brain /path/to/peds_sphenoid.npz` builds the skull from the playground's brain surfaces only (both hemispheres and the cerebellum; no head or face data): a star-shaped shell around them on an icosphere (level 5), inner table 3 mm out, 6.5 mm thick, split into bones by direction with wavy sutures (Matt, Jan 2027: the greater wings of the sphenoid are their own bones at the temple, checked before the frontal; the frontal only roofs the orbits, everything in front below the orbits' mid-height is open; the squamosal suture arches), the orbits and foramen magnum open. The base is closed: anterior fossa frontal (orbital plates, carried on behind the globes, where the globes hide them from the front), then the whole sphenoid as a butterfly (body in the midline, lesser wings tapering laterally in front, greater wings spreading behind them and up to the temple, superior orbital fissures open between the wings), the petrous temporals running anteromedially, the basiocciput and posterior fossa occipital around the foramen magnum; the cribriform plate is open (ethmoid not shown). Orbit holes are just the globes (radius + 2 mm). Processes are extra closed meshes merged into their bones (`sweep`, `cone`, `blob`): mastoid and styloid processes and the zygomatic process of each temporal (ending free; the zygomatic bones are not shown), the occipital condyles. The sphenoid's body (pre- and postsphenoid), lesser wings (orbitosphenoids) and pterygoid processes are Matt's own segmentations from his private Skull Base Playground, Pediatric Bones artifact (labels 20, 21, 23/29, 24/30; Matt, Jan 2027: "see the peds skull bones for reference"), decimated on a 1.1 mm grid, mirrored into RAS and scaled (0.72 of the shell-temple to reference-wing-tip ratio, about 1.4) under the floor; the greater wings stay the shell's (a modest temporal patch, the pterion above it). The reference parts are not in this repo: `build_skull.py` takes them as a second argument, an .npz (`'<label>'` vertices in mm, x left / y superior / z anterior, and `'f<label>'` faces), exported from that artifact's `hi_<label>.txt` files (gzip + base64; per mesh uint32 id, nv, nt, Int16 xyz x 0.005 in LPS, padding, uint32 faces). The 7T copy goes through the globes' affine.
- `tools/edlow_acpc.json`: AC point and AC-PC rotation for native -> aligned mm (`common.native_to_aligned`).
- `tools/playground.py` reads the playground's surfaces, labels and spread field from a checkout of `breensmachines/brain`. Labels are recomputed with `seed_flood` (a line-for-line port of the playground's `seedFlood` with its `BAKED_SEEDS` and `MW_ADD`), so they match what the playground shows. Its gyral label scheme matches the answer key's indices.

All six build scripts reproduce the committed data files exactly (`build_skull.py` given the same reference .npz).

## Known rough edges

- At full spread the inner opercular walls stretch into "curtains"; the right hemisphere opens less than the left.
- AO is baked for the unspread surface.
- Test pages headlessly with Playwright + Chromium (`--use-angle=swiftshader --enable-unsafe-swiftshader`), served by `python3 -m http.server`. Wait for `#load` to be hidden; the surfaces are ~25 MB.
