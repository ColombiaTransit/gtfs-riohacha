#!/usr/bin/env python3
"""Review OSM candidate points against named street geometry; not a GTFS generator."""
import csv
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))).strip()

def distance(a, b):
    lat, lon = a
    y, x = b
    return math.hypot((lat-y)*111195, (lon-x)*111195*math.cos(math.radians(lat)))

def nearest_segment(point, geometry):
    lat, lon = point
    k = 111195*math.cos(math.radians(lat))
    xy = [((g["lon"]-lon)*k,(g["lat"]-lat)*111195) for g in geometry]
    best = (float("inf"), None, None)
    for (ax,ay),(bx,by) in zip(xy,xy[1:]):
        dx,dy=bx-ax,by-ay
        t=max(0,min(1,-(ax*dx+ay*dy)/(dx*dx+dy*dy))) if dx or dy else 0
        x,y=ax+t*dx,ay+t*dy
        dist=math.hypot(x,y)
        if dist<best[0]:
            best=(dist,lat+y/111195,lon+x/k)
    return best

def main():
    directory=Path(sys.argv[1] if len(sys.argv)>1 else "inventory")
    data=json.loads(Path("data/geographic_anchors.json").read_text())
    roads=json.loads((directory/"roads.json").read_text())["elements"]
    roads=[r for r in roads if len(r.get("geometry",[]))>=2 and r.get("tags",{}).get("access") not in ("private","no") and r.get("tags",{}).get("motor_vehicle")!="no" and r.get("tags",{}).get("bus")!="no"]
    aliases={"carrera_7":["carrera 7","cra 7"],"avenida_francisco_el_hombre":["francisco el hombre"],"avenida_estudiantes":["estudiantes"],"calle_primera":["calle 1","calle primera","calle 1a"],"calle_15":["calle 15"],"calle_ancha":["calle ancha"],"salida_maicao":["maicao"]}
    with (directory/"street_candidates.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["anchor","osm_way","name","ref","oneway","first_lat","first_lon","last_lat","last_lon"])
        for key,names in aliases.items():
            n=0
            for r in roads:
                tags=r.get("tags",{})
                roadname=norm(tags.get("name","")+" "+tags.get("alt_name",""))
                if not any(re.search(r"(?<![a-z0-9])"+re.escape(norm(a))+r"(?![a-z0-9])",roadname) for a in names):continue
                g=r["geometry"];n+=1
                w.writerow([key,r["id"],tags.get("name"),tags.get("ref"),tags.get("oneway"),g[0]["lat"],g[0]["lon"],g[-1]["lat"],g[-1]["lon"]])
            print(f"street {key}: {n} named ways")
    with (directory/"anchor_road_candidates.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["anchor","osm_type","osm_id","candidate_road","road_name","distance_m","snapped_lat","snapped_lon"])
        for group in data["points"]:
            for c in group["candidates"]:
                p=(c["lat"],c["lon"])
                nearest=sorted((nearest_segment(p,r["geometry"]),r["id"],r.get("tags",{}).get("name","")) for r in roads)[:3]
                for (d,y,x),rid,name in nearest:
                    w.writerow([group["key"],c["osm_type"],c["osm_id"],rid,name,round(d,1),y,x])
                if nearest:
                    print(f"anchor {group['key']} {c['osm_id']}: nearest road {nearest[0][1]} {nearest[0][2]} {nearest[0][0][0]:.1f}m")
    print("Geographic candidates only. No route alignment, boarding locations or direction established.")

if __name__=="__main__":
    main()
