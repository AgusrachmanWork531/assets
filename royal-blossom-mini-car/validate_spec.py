#!/usr/bin/env python3
"""R004 specification-only preflight. No bpy or external packages required.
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
        check(g["schema_version"]=="1.1.0","unsupported geometry schema")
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
