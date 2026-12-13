#!/usr/bin/env python3
"""Run partial research probes. Never promote old stops or inferred geometry."""
import csv, json, subprocess, sys
from pathlib import Path
from review_anchors import nearest_segment

def main():
    directory=Path(sys.argv[1] if len(sys.argv)>1 else "inventory")
    manifest=json.loads(Path("data/corridor_probes.json").read_text())
    results=[]
    for probe in manifest["probes"]:
        prefix="probe-"+probe["id"].lower()
        spec={"route_id":probe["route"],"output_prefix":prefix,"controls":[c if isinstance(c,dict) else {"name":c[0],"anchor":c[0],"osm_id":c[1],"way_id":c[2]} for c in probe["controls"]],"notes":[probe["description"],"Control order is an inference; do not treat as operator route."]}
        p=directory/f"{prefix}-input.json"
        p.write_text(json.dumps(spec,indent=2)+"\n")
        result=subprocess.run([sys.executable,"scripts/route_a_candidate.py",str(directory),str(p)],check=False)
        shape=directory/f"{prefix}-candidate.geojson"
        status="candidate_generated" if result.returncode==0 and shape.exists() else ("unresolved_controls" if result.returncode==0 else "routing_error")
        results.append({"probe_id":probe["id"],"route":probe["route"],"status":status,"description":probe["description"]})
        print(f"{probe['id']}: {status}")
    (directory/"probe-status.json").write_text(json.dumps(results,indent=2)+"\n")
    elements=json.loads((directory/"osm-transit.json").read_text())["elements"]
    shapes=sorted(directory.glob("*-candidate.geojson"))
    with (directory/"stop-proximity.csv").open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["candidate_shape","osm_type","osm_id","name","lat","lon","distance_m","status"])
        for shape in shapes:
            feat=json.loads(shape.read_text())
            g=[{"lon":x,"lat":y} for x,y in feat["geometry"]["coordinates"]]
            count=0
            close25=0
            close50=0
            for e in elements:
                t=e.get("tags",{})
                if not (t.get("highway")=="bus_stop" or t.get("public_transport") in ("platform","stop_position") or t.get("amenity")=="bus_station"):continue
                p=e.get("center",e)
                if "lat" not in p or "lon" not in p:continue
                d,_,_=nearest_segment((p["lat"],p["lon"]),g)
                if d>100:continue
                name=t.get("name","")
                status="historical_university_candidate" if "universidad" in name.lower() else "unverified_proximity_only"
                w.writerow([shape.stem,e["type"],e["id"],name,p["lat"],p["lon"],round(d,1),status])
                count+=1
                close25+=d<=25
                close50+=d<=50
            print(f"{shape.stem}: {count} OSM stop candidates within 100m ({close25} within 25m, {close50} within 50m), no automatic boarding assignment")
if __name__=="__main__":main()
