# R004 — regression review
- A: geometry schema 1.1.0; height and ornament_max_height restored as mandatory aliases. Rig schema 2.0.0 explicitly versions incompatible mass field changes; old consumers must migrate. Preflight fails on missing/mismatch.
- B: cowl and cabin front Y=2.15; hood rear edge/hinge Y=2.185, finished closed gap .035. No overlap in nominal datum. Actual sweep not tested.
- C: match concept's gold three-slat grille and roof rack; explicit dimensions, mount, parent and decoration policy. Concept still non-metric. Rack/crown assembly top 6.70 below 6.80 ceiling. No new full-res concept art added.
- D: fixed rear roof seam Y=-2.715, hatch hinge Y=-2.75, shared X/Z endpoints, .035 gap. Added front windshield top seam datum. Actual skin and sweep require Blender.
- E: explicit front/rear slider masses and per-corner breakdown. 1.5+.25+.25=2 front; 1.5+.5=2 rear. Chassis collider residual mass avoids double-counting seats. Initial suspension parameters retained; one fixed tuning must pass all load cases.
- Additional: corrected decoration measurement set; required rack/crown/bow plus heart caps on decorated hero, exclude rack descendants from body height; require named meshes before decorated QA. Fixed runtime tuning policy.
- Run python3 validate_spec.py before modeling. This checks data relationships, not mesh collisions, avatar clearance, actual density or runtime physics.
- New dimensions/feature details are candidate design choices. No Blender or Roblox execution.