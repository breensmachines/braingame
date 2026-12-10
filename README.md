# braingame

A browser game for learning lobar, gyral and sulcal anatomy on a 3D brain. Choose your brain:

- **Starter brain** (entry tier): a pial surface. Name the highlighted lobe, gyrus or sulcus, or find the one asked for, across five levels from Beginner to Expert. Play it on the 3D surface or, harder, on MRI slices (beta; skull-stripped T1, axial, coronal and sagittal).
- **7T brain** (harder tier): a Klingler-style white-matter surface. Seed gyri and watch them flood to the sulcal fundi, or name highlighted regions. Choose lobes or gyri, a single lobe, either or both hemispheres, practice or test mode, how much leeway to allow at borders, and how many hints to show.

A select screen with a turning preview brain shows how hard the chosen game is, from a cool green to on fire. Both share the views, the hemisphere filter and a Sylvian spread slider that opens the fissure to show the insula. The other brain loads only when you choose it.

Open `index.html` from any static web server (GitHub Pages works). No build step.

## Data

Surfaces are derived from Edlow BL et al., *7 Tesla MRI of the ex vivo human brain at 100 micron resolution*, Sci Data 2019 ([doi:10.1038/s41597-019-0254-8](https://doi.org/10.1038/s41597-019-0254-8); data [doi:10.5061/dryad.119f80q](https://doi.org/10.5061/dryad.119f80q)), Athinoula A. Martinos Center, Massachusetts General Hospital.

Gyral answer key: Matt B.

Starter brain: pial surface, gyral labels, Sylvian spread and quiz from the [brain playground](https://github.com/breensmachines/brain).

## Files

- `index.html`: the game (self-contained WebGL2)
- `data/surf/lh.js`, `data/surf/rh.js`: white-matter surfaces
- `data/key.js`: gyral answer key
- `data/spread.js`: Sylvian spread displacement field
- `data/ao.js`: baked ambient occlusion
- `data/pg/lh.js`, `data/pg/rh.js`: the starter brain (surface, depth, gyral labels, spread, ambient occlusion), built by `tools/build_pg.py`
- `data/eyes.js`: the globes and optic apparatus shown on the select screen, built by `tools/build_eyes.py`
- `data/pg/mri.js`: the starter brain's skull-stripped T1 and gyral label map for the MRI mode, built by `tools/build_pg_mri.py`
