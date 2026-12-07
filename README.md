# braingame

A browser game for learning gyral and lobar anatomy on a 3D white-matter surface. Seed gyri and watch them flood to the sulcal fundi, or name highlighted regions. Choose lobes or gyri, a single lobe, either or both hemispheres, practice or test mode, how much leeway to allow at borders, and how many hints to show. There is also a Sylvian spread slider that opens the fissure to show the insula.

Open `index.html` from any static web server (GitHub Pages works). No build step.

## Data

Surfaces are derived from Edlow BL et al., *7 Tesla MRI of the ex vivo human brain at 100 micron resolution*, Sci Data 2019 ([doi:10.1038/s41597-019-0254-8](https://doi.org/10.1038/s41597-019-0254-8); data [doi:10.5061/dryad.119f80q](https://doi.org/10.5061/dryad.119f80q)), Athinoula A. Martinos Center, Massachusetts General Hospital.

Gyral answer key: Matt B.

## Files

- `index.html`: the game (self-contained WebGL2)
- `data/surf/lh.js`, `data/surf/rh.js`: white-matter surfaces
- `data/key.js`: gyral answer key
- `data/spread.js`: Sylvian spread displacement field
- `data/ao.js`: baked ambient occlusion
