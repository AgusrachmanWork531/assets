# R005 — targeted QA contract patch

1. Exact ornament mesh object names added to PROMPT §3 and typed decoration_registry. Crown and bow have canonical name fields. Heart_WheelCaps is a logical Blender collection with four exact independent mesh names and wheel bindings; no impossible single rigid mesh spanning four wheels.
2. Rack has four named foot meshes. Only each foot-to-Roof pair is allowed a localized vertical overlap of at most 0.06 studs within a 0.14×0.14 XY footprint and Z 5.94–6.00. Require actual contact, measure evaluated geometry; no whole-rack waiver. Foot dimensions are candidate datums; report if contact cannot be achieved inside envelope.
3. Body height exclude is exactly Roof_Rack, Crown_Ornament, Ribbon_Hood and their descendants; no free text. Heart caps remain in body. Deduplicate descendants. Missing/incorrect objects fail decorated QA.

Geometry schema 1.2.0 adds typed decoration/contact contract; legacy height aliases remain. Rig schema 2.0.0 unchanged except revision. R004 parsers must adopt typed group handling. Main dimensions, axle positions, pivots, and runtime mass/spring baseline unchanged. validate_spec.py checks data only; actual bpy mesh contact/identity and Studio tests remain NOT_TESTED. No new concept art.
