#!/usr/bin/env python3
"""Stop passage review, not automatic route assignment. Distances in metres."""
import csv,json,math,sys
from pathlib import Path
from review_anchors import nearest_segment

def main():
    directory=Path(sys.argv[1] if len(sys.argv)>1 else "inventory")
    elements=json.loads((directory/"osm-transit.json").read_text())["elements"]
    rows=[]
    for shape in sorted(directory.glob("*-candidate.geojson")):
        feat=json.loads(shape.read_text())
        coords=feat["geometry"]["coordinates"]
        lengths=[0.]
        for (x,y),(xx,yy) in zip(coords,coords[1:]):
            lengths.append(lengths[-1]+111195*math.hypot((xx-x)*math.cos(math.radians((y+yy)/2)),yy-y))
        for e in elements:
            t=e.get("tags",{})
            if not (t.get("highway")=="bus_stop" or t.get("public_transport") in ("platform","stop_position") or t.get("amenity")=="bus_station"):continue
            p=e.get("center",e)
            if "lat" not in p or "lon" not in p:continue
            matches=[]
            for i,(a,b) in enumerate(zip(coords,coords[1:])):
                g=[dict(lon=x,lat=y) for x,y in (a,b)]
                d,y,x=nearest_segment((p["lat"],p["lon"]),g)
                if d>50:continue
                delta=111195*math.hypot((x-a[0])*math.cos(math.radians(y)),y-a[1])
                matches.append((i,d,lengths[i]+delta))
            groups=[]
            for item in matches:
                if not groups or item[0]>groups[-1][-1][0]+1:groups.append([])
                groups[-1].append(item)
            for k,group in enumerate(groups,1):
                i,d,along=min(group,key=lambda a:a[1])
                name=t.get("name","")
                rows.append(dict(shape=shape.stem,osm_type=e["type"],osm_id=e["id"],name=name,lat=p["lat"],lon=p["lon"],passage=k,passages=len(groups),distance_m=round(d,1),along_m=round(along,1),segment=i,review="historical_university" if "universidad" in name.lower() else "unverified",approved="false"))
    fields=["shape","osm_type","osm_id","name","lat","lon","passage","passages","distance_m","along_m","segment","review","approved"]
    with (directory/"stop-passages-review.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        w.writerows(sorted(rows,key=lambda a:(a["shape"],a["along_m"],a["osm_id"])))
    for shape in sorted({r["shape"] for r in rows}):
        rr=[r for r in rows if r["shape"]==shape]
        print(f"{shape}: {len(rr)} candidate passages, {len({(r['osm_type'],r['osm_id']) for r in rr})} distinct objects, {len({(r['osm_type'],r['osm_id']) for r in rr if r['passages']>1})} objects with multiple candidate passes")
    print("All passages require review; no boarding status inferred from distance.")
if __name__=="__main__":main()
