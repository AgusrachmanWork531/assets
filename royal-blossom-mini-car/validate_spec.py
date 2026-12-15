#!/usr/bin/env python3
"""R005 specification-only preflight. No bpy or external packages required.
Exit nonzero on missing/mismatched fields. Does not validate actual mesh or physics.
"""
import json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def near(a,b,tol=1e-8):
    return math.isclose(a,b,rel_tol=0,abs_tol=tol)

def validate(g,r):
    errors=[]
    def check(ok,msg):
        if not ok: errors.append(msg)
    try:
        check(g["schema_version"]=="1.2.0","unsupported geometry schema")
        check(r["schema_version"]=="2.0.0","unsupported rig schema; migrate R003 mass reader")
        check(g["asset_id"]==r["asset_id"] and g["revision"]==r["coordinate_revision"],"asset/revision mismatch")
        d=g["dimensions"]; q=g["qa"]; p=g["panels"]; i=g["interior"]; o=g["ornaments"]; b=r["runtime_baseline"]
        for alias,canonical in {"height":"body_height","ornament_max_height":"overall_max_height"}.items():
            check(near(d[alias],d[canonical]),"dimension alias mismatch: "+alias)
        check(near(d["body_height"],q["body_height"]["target"]) and near(d["overall_max_height"],q["decorated_height"]["max"]),"height QA mismatch")
        check(near(d["ground_clearance"],q["clearance"]["target"]),"ground clearance QA mismatch")
        gap=p["gap"]; c=p["cowl"]; roof=p["roof"]; hood=p["hood"]; hatch=p["trunk"]
        check(near(i["outer_cabin"]["y"][1],c["cabin_front_boundary_y"]) and near(c["windshield_base_y"],c["fixed_cowl_front_edge_y"]),"cowl/cabin boundary mismatch")
        check(near(min(v[1] for v in hood["outline_xy"]),c["hood_rear_edge_y"]) and near(c["hood_rear_edge_y"]-c["fixed_cowl_front_edge_y"],gap),"hood rear gap mismatch")
        check(all(near(v[1],c["hood_rear_edge_y"]) for v in hood["hinge_line"]),"hood hinge datum mismatch")
        for a,z in zip(roof["rear_fixed_edge_line"],hatch["hinge_line"]):
            check(near(a[0],z[0]) and near(a[2],z[2]) and near(a[1]-z[1],gap),"roof/hatch seam mismatch")
        check(roof["rear_hatch_seam_line"]==hatch["hinge_line"],"roof hatch reference mismatch")
        mp={x["name"]:x for x in r["moving_parts"]}
        for name,line in [("Hood",hood["hinge_line"]),("Trunk",hatch["hinge_line"]),("Door_L",p["door"]["left_hinge_line"]),("Door_R",p["door"]["right_hinge_line"])]:
            check(all(near(a,(u+v)/2) for a,u,v in zip(mp[name]["pivot"],*line)),"hinge midpoint mismatch: "+name)
            axis=[v-u for u,v in zip(*line)]; norm=math.sqrt(sum(v*v for v in axis))
            check(near(abs(sum(a*v/norm for a,v in zip(mp[name]["axis"],axis))),1),"hinge axis mismatch: "+name)
        for w in r["wheels"]:
            x,y,z=w["pivot"]; sx=-1 if w["id"].endswith("L") else 1; sy=1 if w["id"].startswith("F") else -1
            check(w["pivot"]==g["wheel_centers"][w["id"]] and near(x,sx*d["track"]/2) and near(y,sy*d["wheelbase"]/2) and near(z,d["wheel_diameter"]/2),"wheel datum: "+w["id"])
        check(len(r["wheels"])==4 and {w["id"] for w in r["wheels"]}=={"FL","FR","RL","RR"},"wheel IDs")
        check(i["floor_top_z"]<i["seat_surface_z"]<i["minimum_roof_underside_over_seats_z"]<=i["roof_underside_center_z"]<d["body_height"],"interior vertical order")
        check(near(i["minimum_roof_underside_over_seats_z"]-i["seat_surface_z"],i["seat_top_to_roof_minimum"]),"seat headroom datum mismatch")
        ats={x["name"]:x["position"] for x in r["attachments"]}
        check([ats["ATT_DriverSeat"],ats["ATT_PassengerSeat"]]==i["seat_top_centers"],"seat markers mismatch")
        rack=o["roof_rack"]; crown=o["crown"]
        check(mp["Crown_Ornament"]["parent"]==crown["parent"]==rack["name"] and mp["Roof_Rack"]["parent"]==rack["parent"],"rack/crown hierarchy")
        check(mp["Crown_Ornament"]["pivot"]==rack["crown_mount"] and near(crown["center"][2]-crown["size"][2]/2,rack["top_z"]),"crown base alignment")
        check(near(crown["center"][2]+crown["size"][2]/2,crown["top_z"]) and crown["top_z"]<=d["overall_max_height"],"crown height")
        check(near(rack["center"][2]+rack["size"][2]/2,rack["top_z"]),"rack top datum")
        check("Roof_Rack" in q["body_height"]["exclude"] and "Roof_Rack" in q["measurement_sets"]["decorated_required"],"rack measurement set")
        # Typed decoration naming and locally bounded rack contact contract.
        expected_roots={"Roof_Rack","Crown_Ornament","Ribbon_Hood"}
        expected_ids=expected_roots|{"Heart_WheelCaps"}
        reg={item["name"]:item for item in g["visual_features"]["decoration_registry"]}
        check(len(g["visual_features"]["decoration_registry"])==4 and set(reg)==expected_ids,"decoration registry IDs")
        check(set(q["measurement_sets"]["decorated_required"])==set(g["visual_features"]["decorated_required"])==expected_ids,"decorated required IDs")
        check(o["crown"]["name"]=="Crown_Ornament" and o["bow"]["name"]=="Ribbon_Hood" and o["roof_rack"]["name"]=="Roof_Rack","canonical ornament names")
        check(len(q["body_height"]["exclude"])==3 and set(q["body_height"]["exclude"])==expected_roots and set(g["visual_features"]["undecorated_excludes"])==expected_roots,"exact body exclusions")
        check(q["measurement_sets"]["exclude_mode"]=="exact_object_names_and_descendants","body exclusion mode")
        for name in expected_roots:
            check(reg[name]["type"]=="MESH" and reg[name]["detachable"] is True and reg[name]["parent"]==mp[name]["parent"],"decoration type/parent: "+name)
        caps=o["heart_caps_group"]
        check(caps["name"]=="Heart_WheelCaps" and caps["type"]==reg["Heart_WheelCaps"]["type"]=="COLLECTION" and reg["Heart_WheelCaps"]["detachable"] is False,"cap collection type")
        check(caps["members"]==reg["Heart_WheelCaps"]["members"],"cap group registry mismatch")
        expected_caps={"Heart_WheelCap_"+w["id"]:w["spin"]["name"] for w in r["wheels"]}
        check(len(caps["members"])==4 and {v["name"]:v["parent"] for v in caps["members"]}==expected_caps and all(v["object_type"]=="MESH" for v in caps["members"]),"cap mesh names or wheel parents")
        feet=rack["feet"]; foot_names={"Rack_Foot_"+id for id in ("FL","FR","RL","RR")}
        check(len(feet)==4 and {v["name"] for v in feet}==foot_names and set(reg["Roof_Rack"]["required_mesh_children"])==foot_names,"rack foot registry")
        contacts=q["contact_exceptions"]
        check(len(contacts)==4 and {v["object_a"] for v in contacts}==foot_names,"contact exception IDs")
        foot_map={v["name"]:v for v in feet}
        for contact in contacts:
            v=foot_map[contact["object_a"]]; zone=contact["zone"]
            check(contact["object_b"]=="Roof" and v["parent"]=="Roof_Rack" and contact["requires_contact"] is True,"contact pair: "+v["name"])
            check(near(contact["max_penetration_studs"],.06) and contact["penetration_direction"]==[0,0,1],"contact limit: "+v["name"])
            check(zone["center_xy"]==v["center_xy"] and zone["footprint_xy"]==v["footprint_xy"]==[.14,.14],"contact XY zone: "+v["name"])
            check(zone["coordinate_frame"]=="vehicle root Blender neutral coordinates" and near(zone["z_min"],rack["bottom_z"]) and near(zone["z_max"],d["body_height"]) and near(zone["z_max"]-zone["z_min"],.06),"contact Z zone: "+v["name"])
            check(near(v["z_min"],rack["bottom_z"]) and v["z_max"]<=rack["top_z"] and v["z_max"]>=zone["z_max"],"foot envelope: "+v["name"])
        grille=g["visual_features"]["grille"]
        check(len(grille["slat_vertical_centers"])==grille["slat_count"]==3 and grille["center"][1]+grille["size"][1]/2<=d["length"]/2,"grille datum")
        check("mass_target" not in b["slider"] and "mass_target" not in b["chassis_collider"],"ambiguous old mass fields")
        total=0
        check(set(b["mass_by_corner"])=={"FL","FR","RL","RR"},"mass corner IDs")
        for name,v in b["mass_by_corner"].items():
            front=name.startswith("F"); axle="front" if front else "rear"
            check(near(v["wheel"],b["wheel_collider"]["mass_target"]) and near(v["wheel"],b["wheel_mass"]) and near(v["slider"],b["slider"]["mass_target_by_axle"][axle]) and near(v["knuckle"],b["front_knuckle"]["mass_target"] if front else 0),"mass component mismatch: "+name)
            check(near(v["wheel"]+v["slider"]+v["knuckle"],v["total"]) and near(v["total"],b["corner_unsprung_mass"]),"mass sum mismatch: "+name)
            total+=v["total"]
        check(near(total+b["sprung_mass_target"],b["unladen_mass_target"]) and near(b["chassis_collider"]["mass_budget"]["sprung_assembly_target"],b["sprung_mass_target"]),"total mass mismatch")
        s=b["springs"]; m=b["sprung_mass_target"]/4
        check(near(m*b["gravity"]/s["target_static_preload"],s["stiffness"]) and near(2*s["damping_ratio"]*math.sqrt(s["stiffness"]*m),s["damping"],1),"initial spring formula mismatch")
        check(near(s["free_length"]-s["nominal_length"],s["target_static_preload"]),"spring preload mismatch")
    except (KeyError,TypeError,ValueError,IndexError,ZeroDivisionError) as e:
        errors.append("missing/invalid required specification: "+str(e))
    return errors

def main():
    try:
        g=json.loads((ROOT/"geometry_lock.json").read_text()); r=json.loads((ROOT/"rig.json").read_text())
        errors=validate(g,r)
    except (OSError,ValueError) as e:
        errors=[str(e)]
    print(json.dumps({"scope":"SPEC_ONLY","status":"FAIL" if errors else "PASS","errors":errors,"blender":"NOT_TESTED","roblox":"NOT_TESTED"},indent=2))
    return int(bool(errors))
if __name__=="__main__": sys.exit(main())
