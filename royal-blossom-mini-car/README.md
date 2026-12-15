# Royal Blossom Mini Car — R005

Start with [PROMPT.md](PROMPT.md), [geometry_lock.json](geometry_lock.json) and [rig.json](rig.json). R004 adds schema compatibility, cowl/roof seam datums, gold grille slats, roof rack, and axle-specific masses; retains 11 × 6 × 6 body and 0.65 clearance. Use [dimensional envelope](references/dimensional-envelope.svg) for measurements; old [visual guide](references/visual-guide.svg) is intentionally non-metric and has documented drift. [Rig guide](references/rig-guide.svg) is schematic.

![Dimensional envelope](references/dimensional-envelope.svg)

Concept art is optional visual guidance; decorated hero requires rack, crown, bow, and heart caps described in the JSON. See [concept thumbnail](references/concept/hero-preview.jpg) if present. Full-resolution concept pack remains external until uploaded.

Run `python3 validate_spec.py` before modeling. Geometry schema 1.2.0 retains legacy height aliases; rig schema 2.0.0 requires migration of legacy mass readers. R005 adds exact decoration object names, independently bound wheel-cap collection, bounded rack-foot contact exceptions and exact body exclusions. Status: R005 candidate; Blender geometry and Roblox runtime are not executed. Numeric suspension/drive settings are initial engineering targets, not measured results. See [REVIEW_R005.md](REVIEW_R005.md), [REVIEW_R004.md](REVIEW_R004.md) and [prior review](REVIEW_R003.md).
