# braingame

A browser game for learning lobar, gyral and sulcal anatomy on a 3D brain. Name the highlighted lobe, gyrus or sulcus, find the one asked for, or seed gyri and watch them flood to the sulcal fundi, across five levels from Beginner to Expert. Play it on the 3D pial surface or on MRI slices (skull-stripped T1, axial, coronal and sagittal).

**7T brain (beta):** a Klingler-style white-matter surface from a 7T ex vivo scan, with seed and name games (lobes or gyri, a single lobe, either or both hemispheres, practice or test, border leeway, hints). Its gyral labels are not final yet.

A select screen with a floating brain mascot shows how hard the chosen game is, from a cool green to on fire. Both brains share the views, the hemisphere filter and a Sylvian spread slider that opens the fissure to show the insula. The other brain loads only when you choose it.

Open `index.html` from any static web server (GitHub Pages works). No build step.

## Data

Surfaces are derived from Edlow BL et al., *7 Tesla MRI of the ex vivo human brain at 100 micron resolution*, Sci Data 2019 ([doi:10.1038/s41597-019-0254-8](https://doi.org/10.1038/s41597-019-0254-8); data [doi:10.5061/dryad.119f80q](https://doi.org/10.5061/dryad.119f80q)), Athinoula A. Martinos Center, Massachusetts General Hospital.

Gyral answer key: Matt B.

3D brain and MRI: pial surface, gyral labels, Sylvian spread and quiz from the [brain playground](https://github.com/breensmachines/brain).

## Files

- `index.html`: the game (self-contained WebGL2)
- `data/surf/lh.js`, `data/surf/rh.js`: white-matter surfaces
- `data/key.js`: gyral answer key
- `data/spread.js`: Sylvian spread displacement field
- `data/ao.js`: baked ambient occlusion
- `data/pg/lh.js`, `data/pg/rh.js`: the main brain (surface, depth, gyral labels, spread, ambient occlusion), built by `tools/build_pg.py`
- `data/skull.js`: the cartoon skull bones for the select screen, built by `tools/build_skull.py` from the brain surfaces only
- `data/eyes.js`: the globes and optic apparatus shown on the select screen, built by `tools/build_eyes.py`
- `data/pg/mri.js`: the main brain's skull-stripped T1 and gyral label map for the MRI mode, built by `tools/build_pg_mri.py`
