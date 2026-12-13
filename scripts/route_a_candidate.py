#!/usr/bin/env python3
"""Build a research-only bus path; never export as GTFS."""
import json, math, os, re, sys, urllib.request, urllib.error
from pathlib import Path
from review_anchors import norm, nearest_segment

def gap(a,b):
    return 6371000*math.hypot(math.radians(a[0]-b[0])*math.cos(math.radians((a[1]+b[1])/2)),math.radians(a[1]-b[1]))

def main():
    directory=Path(sys.argv[1] if len(sys.argv)>1 else "inventory")
    spec_path=Path(sys.argv[2]) if len(sys.argv)>2 else Path("data/route_a_candidate.json")
    spec=json.loads(spec_path.read_text())
    prefix=spec.get("output_prefix","route-a")
    route_id=spec["route_id"]
    anchors=json.loads(Path("data/geographic_anchors.json").read_text())
    raw=json.loads((directory/"roads.json").read_text())
    roads={r["id"]:r for r in raw["elements"] if r.get("geometry") and r.get("tags",{}).get("access") not in ("private","no") and r.get("tags",{}).get("bus")!="no" and r.get("tags",{}).get("motor_vehicle")!="no"}
    def name_match(r,name):
        tags=r.get("tags",{})
        names=[norm(tags.get(k,"")) for k in ("name","alt_name")]
        aliases={"carrera 7":{"carrera 7","avenida carrera 7","avenida francisco el hombre"},"carrera 15":{"carrera 15","avenida carrera 15","avenida de los estudiantes"},"calle 7":{"calle 7","calle ancha","calle 7 calle ancha"},"calle 15":{"calle 15","avenida calle 15","avenida el progreso"},"calle 1":{"calle 1","calle primera","calle 1a","calle 1 a","avenida primera","la marina","avenida la marina","calle 1 la marina","calle 1a la marina","calle 1 avenida la marina","calle 1a avenida la marina"}}
        if name=="calle 1":
            return any(n in aliases[name] or re.match(r"^calle 1(?:a)? (?:avenida |av )?(?:de )?(?:la )?marina$",n) for n in names)
        return bool(set(names)&aliases.get(name,{name}))
    controls=[]
    for c in spec["controls"]:
        if "near_named_road" in c:
            names={norm(n) for n in c["near_named_road"]}
            lon,lat=c["reference"]
            options=[]
            for road in roads.values():
                t=road.get("tags",{})
                if not any(n in norm(t.get(k,"")) for n in names for k in ("name","alt_name")):continue
                if len(road["geometry"])<2:continue
                dist,y,x=nearest_segment((lat,lon),road["geometry"])
                options.append((dist,road["id"],y,x))
            if not options or min(options)[0]>c["max_distance_m"]:
                controls.append({"name":c["name"],"error":"named corridor proxy unresolved","nearest_distance_m":round(min(options)[0],1) if options else None})
                continue
            dist,wid,y,x=min(options)
            controls.append({"name":c["name"],"point":[x,y],"method":"provisional_named_corridor_proxy","osm_way":wid,"reference_distance_m":round(dist,1)})
        elif "osm_node" in c:
            matches=[(r["id"],[g["lon"],g["lat"]]) for r in roads.values() for nid,g in zip(r.get("nodes",[]),r["geometry"]) if nid==c["osm_node"]]
            if not matches or any(gap(p,c["point"])>2 for _,p in matches):
                controls.append({"name":c["name"],"error":"OSM node missing or moved"})
                continue
            controls.append({"name":c["name"],"point":matches[0][1],"osm_node":c["osm_node"],"method":"provisional_named_road_control","note":c.get("note","")})
        elif "intersection" in c:
            a,b=c["intersection"]
            def nodes(name):
                return {nid:[g["lon"],g["lat"]] for r in roads.values() if name_match(r,name) for nid,g in zip(r.get("nodes",[]),r["geometry"])}
            n1,n2=nodes(a),nodes(b)
            shared=sorted(set(n1)&set(n2))
            if not shared:
                pairs=sorted((gap(p,q),i,j) for i,p in n1.items() for j,q in n2.items())[:5]
                print(f"Unresolved exact intersection {a} / {b}: {len(n1)} and {len(n2)} nodes")
                for d,i,j in pairs:
                    print(f"Nearby named-road endpoints: {d:.1f}m {i} {n1[i]} / {j} {n2[j]}")
                if pairs and pairs[0][0]<=75:
                    d,i,j=pairs[0]
                    # Do not draw a straight connection; use a real OSM road node
                    # and let the bus router choose legal connecting streets.
                    controls.append({"name":c["name"],"point":n1[i],"method":"provisional_nearby_named_road_node","separation_m":round(d,1),"other_road_node":n2[j],"osm_nodes":[i,j]})
                else:
                    controls.append({"name":c["name"],"error":"unresolved intersection beyond 75m","nearest_distance_m":round(pairs[0][0],1) if pairs else None})
                continue
            # Multiple shared nodes may represent divided roads. Use deterministic
            # medoid solely for the test and retain every alternative in output.
            options=[n1[n] for n in shared]
            point=min(options,key=lambda p:sum(gap(p,q) for q in options))
            controls.append({"name":c["name"],"point":point,"alternatives":options})
        else:
            if "point" in c:
                lon,lat=c["point"]
                choices=[r for r in roads.values() if len(r["geometry"])>1]
            else:
                g=next(g for g in anchors["points"] if g["key"]==c["anchor"])
                p=next(p for p in g["candidates"] if p["osm_id"]==c["osm_id"])
                lon,lat=p["lon"],p["lat"]
                choices=[roads[c["way_id"]]] if c["way_id"] in roads else []
            if not choices:
                controls.append({"name":c["name"],"error":"candidate road missing"})
                continue
            d,y,x=min(nearest_segment((lat,lon),r["geometry"]) for r in choices)
            controls.append({"name":c["name"],"point":[x,y],"anchor_snap_m":round(d,1)})
    (directory/f"{prefix}-controls.json").write_text(json.dumps(controls,indent=2)+"\n")
    for c in controls:print("Control:",c)
    if any("error" in c for c in controls):
        print(f"{prefix} remains blocked: incomplete controls. No geometry generated.")
        return False
    points=[c["point"] for c in controls]
    if points[0]!=points[-1]:raise SystemExit("Loop does not close")
    url=os.getenv("GRAPHHOPPER_URL","").strip().rstrip("/")
    if not url:raise SystemExit("GRAPHHOPPER_URL missing")
    if not url.endswith("/route"):url+="/route"
    headers={"User-Agent":"Mozilla/5.0","Accept":"application/json","Content-Type":"application/json"}
    cid,secret=os.getenv("CF_ACCESS_CLIENT_ID"),os.getenv("CF_ACCESS_CLIENT_SECRET")
    if cid and secret:headers.update({"CF-Access-Client-Id":cid,"CF-Access-Client-Secret":secret})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    opener=urllib.request.build_opener(NoRedirect())
    try:
        request=urllib.request.Request(url,headers=headers,data=json.dumps({"profile":"bus","points":points,"points_encoded":False,"instructions":False,"calc_points":True}).encode())
        with opener.open(request,timeout=90) as response:
            path=json.load(response)["paths"][0]
    except urllib.error.HTTPError as e:raise SystemExit(f"GraphHopper HTTP {e.code}") from None
    except Exception as e:raise SystemExit(f"GraphHopper {type(e).__name__}") from None
    coords=path["points"]["coordinates"];snaps=path["snapped_waypoints"]["coordinates"]
    if len(snaps)!=len(points) or len(coords)<2 or max(gap(a,b) for a,b in zip(points,snaps))>50 or gap(coords[0],coords[-1])>5:
        raise SystemExit("GraphHopper snap/loop check failed")
    feature={"type":"Feature","properties":{"route_id":route_id,"status":"candidate_not_approved","probe_id":prefix,"distance_m":path["distance"],"time_ms":path["time"],"source":"OpenStreetMap contributors (ODbL), private GraphHopper bus profile","notes":spec["notes"]},"geometry":{"type":"LineString","coordinates":coords}}
    (directory/f"{prefix}-candidate.geojson").write_text(json.dumps(feature,indent=2)+"\n")
    print(f"{prefix} research-only: {path['distance']/1000:.2f} km, {path['time']/60000:.1f} minutes drive time, {len(coords)} points; no service/headway or boarding claims.")
    return True
if __name__=="__main__":main()
