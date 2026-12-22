#!/usr/bin/env python3
"""Provisional stop/shape selection for internal review. Never an official schedule."""
import csv,json,math,os,sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from build_gtfs import build,dist,time

def projection(p,a,b):
    k=111195*math.cos(math.radians(p[1]))
    ax,ay=(a[0]-p[0])*k,(a[1]-p[1])*111195
    dx,dy=(b[0]-a[0])*k,(b[1]-a[1])*111195
    l=math.hypot(dx,dy)
    t=max(0,min(1,-(ax*dx+ay*dy)/l**2)) if l else 0
    q=[a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])]
    side=(dx*(-ay)-dy*(-ax))/l if l else 0
    return dist(p,q),t,q,side

def main():
    directory=Path(sys.argv[1])
    raw=Path(sys.argv[2])
    out=Path(sys.argv[3])
    out.mkdir(parents=True,exist_ok=True)
    elements=json.loads((raw/"osm-transit.json").read_text())["elements"]
    objects={(e["type"],str(e["id"])):e for e in elements}
    terminal=[-72.9112715,11.5407389]
    audit=[]
    inventory_run=(raw/"source-run.txt").read_text().strip()
    data={"status":"research_estimate","review_sources":[f"Municipal launch information; OSM snapshot run {inventory_run}; candidate route run {os.environ.get('GITHUB_RUN_ID','local')}; explicit estimate for internal review"],"agency":{"name":"Transportes Padilla S.A.S.","url":"https://www.riohacha-laguajira.gov.co/"},"fare_cop":3000,"routes":[]}
    allrows=list(csv.DictReader((directory/"stop-passages-review.csv").open()))
    for rid,stem in (("A","route-a-candidate"),("B","probe-b_full-candidate")):
        feat=json.loads((directory/(stem+".geojson")).read_text())
        coords=feat["geometry"]["coordinates"]
        lengths=[0.]
        for a,b in zip(coords,coords[1:]):lengths.append(lengths[-1]+dist(a,b))
        total=lengths[-1]
        if dist(coords[0],terminal)>50 or dist(coords[-1],terminal)>50:raise ValueError("Terminal too far from shape")
        selected=[]
        for row in allrows:
            if row["shape"]!=stem:continue
            key=(row["osm_type"],row["osm_id"])
            e=objects[key];tags=e.get("tags",{})
            p=[float(row["lon"]),float(row["lat"])]
            i=int(row["segment"])
            d,t,q,side=projection(p,coords[i],coords[i+1])
            along=lengths[i]+dist(coords[i],q)
            reason="candidate"
            if d>25:reason="distance"
            elif dist(p,terminal)<50 or along<30 or total-along<30:reason="terminal vicinity"
            elif tags.get("highway")!="bus_stop" and tags.get("public_transport") not in ("platform","stop_position"):reason="not a boarding object"
            elif tags.get("public_transport")!="stop_position" and side>3:reason="left-side platform"
            rec={"route":rid,"osm_type":key[0],"osm_id":key[1],"name":row["name"],"lat":p[1],"lon":p[0],"segment":i,"t":t,"q":q,"along":along,"distance_m":round(d,1),"side_m":round(side,1),"status":reason,"historical":row["review"]}
            audit.append(rec)
            if reason=="candidate":selected.append(rec)
        # One plausible boarding object per near-coincident passage. Retain repeat
        # visits on separate traversals, but never confuse nearby opposite platforms.
        chosen=[]
        for rec in sorted(selected,key=lambda a:(a["distance_m"],a["osm_id"])):
            if any(abs(rec["along"]-x["along"])<35 for x in chosen):
                rec["status"]="duplicate nearby passage"
            else:
                rec["status"]="selected_estimate";chosen.append(rec)
        chosen.sort(key=lambda a:a["along"])
        if not chosen:raise ValueError(f"{rid}: no plausible intermediate boarding objects")
        # Insert projections into the existing polyline rather than moving stops.
        expanded=[coords[0]]
        visits=[dict(stop_id="osm_node_10760104351",name="Terminal de Transportes de Riohacha",lon=terminal[0],lat=terminal[1],shape_index=0,arrival_secs=0,departure_secs=0,source="Known A/B terminal; OSM node 10760104351")]
        drive=math.ceil(feat["properties"]["time_ms"]/1000)
        duration=drive+300
        dwell=min(10,300//max(1,len(chosen)))
        moving=duration-len(chosen)*dwell
        previous=0
        for i in range(len(coords)-1):
            for j,rec in enumerate(chosen):
                if rec["segment"]!=i:continue
                q=rec["q"]
                if dist(expanded[-1],q)>0.01:expanded.append(q)
                elif len(expanded)-1==visits[-1]["shape_index"]:continue
                arr=max(previous+1,round(moving*rec["along"]/total)+j*dwell)
                dep=arr+dwell
                visits.append(dict(stop_id=f"osm_{rec['osm_type']}_{rec['osm_id']}",name=rec["name"] or f"Paradero OSM {rec['osm_id']} (estimado)",lon=rec["lon"],lat=rec["lat"],shape_index=len(expanded)-1,arrival_secs=arr,departure_secs=dep,source=f"OSM {rec['osm_type']} {rec['osm_id']}; proximity and side estimate only"))
                previous=dep
            if dist(expanded[-1],coords[i+1])>0.01:expanded.append(coords[i+1])
        duration=max(duration,previous+1)
        visits.append(dict(stop_id=visits[0]["stop_id"],name=visits[0]["name"],lon=terminal[0],lat=terminal[1],shape_index=len(expanded)-1,arrival_secs=duration,departure_secs=duration,source=visits[0]["source"]))
        service={s:[dict(start="06:00:00",end=time(hours*3600-duration+1),headway_secs=600)] for s,hours in (("mon_sat",20),("sun_holiday",18))}
        data["routes"].append(dict(id=rid,name=f"Ruta {rid} (recorrido estimado)",source="Provisional GraphHopper candidate; exact alignment unverified",schedule_source="Launch service window; 10-minute estimated headway; last trip completes within window",stops_source="OSM boarding candidates <=25m, side screening and duplicate passage screening; unconfirmed",coordinates=expanded,visits=visits,service=service))
        print(f"{rid}: {len(visits)} estimated stop visits, {len({v['stop_id'] for v in visits})} unique stops, {duration/60:.1f} min runtime, {math.ceil((duration+180)/600)} buses at 10-min intervals")
    (out/"research-input.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    with (out/"stop-selection-audit.csv").open("w",newline="") as f:
        fields=[k for k in audit[0] if k!="q"]
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(audit)
    build(data,out/"gtfs-riohacha-RESEARCH-NOT-OFFICIAL.zip",datetime.now(ZoneInfo("America/Bogota")).date(),research=True)
    (out/"README.txt").write_text("RESEARCH ONLY / NO OFICIAL / NO PUBLICAR\nA/B estimated geometry, OSM stop passage estimates and 10-minute headways. C omitted. Not suitable for passenger journey planning. OSM contributors (ODbL).\n")
if __name__=="__main__":main()
