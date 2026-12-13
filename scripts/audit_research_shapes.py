#!/usr/bin/env python3
"""Flag repeated road segments, not automatically remove legitimate revisits."""
import json,sys
from pathlib import Path
from collections import Counter
from build_gtfs import dist
from review_anchors import nearest_segment

def main():
    directory,out=map(Path,sys.argv[1:3])
    out.mkdir(parents=True,exist_ok=True)
    results=[]
    for route,prefix in (("A","route-a"),("B","probe-b_full")):
        feat=json.loads((directory/f"{prefix}-candidate.geojson").read_text())
        controls=json.loads((directory/f"{prefix}-controls.json").read_text())
        coords=feat["geometry"]["coordinates"]
        segments=Counter()
        total=repeat=reverse=0.
        for a,b in zip(coords,coords[1:]):
            key=(tuple(round(x,6) for x in a),tuple(round(x,6) for x in b))
            d=dist(a,b);total+=d
            if segments[key]:repeat+=d
            if segments[key[::-1]]:reverse+=d
            segments[key]+=1
        g=[dict(lon=x,lat=y) for x,y in coords]
        coverage=[dict(name=c["name"],distance_m=round(nearest_segment((c["point"][1],c["point"][0]),g)[0],1)) for c in controls]
        if max(x["distance_m"] for x in coverage)>50:raise ValueError(f"{route}: control coverage failed")
        result=dict(route=route,length_m=round(total,1),repeated_same_direction_m=round(repeat,1),repeated_reverse_direction_m=round(reverse,1),control_coverage=coverage,decision="retain original candidate; repetitions do not prove an unnecessary detour; operator itinerary unavailable")
        results.append(result)
        print(f"{route}: {total/1000:.2f} km; repeated same direction {repeat:.0f} m, reverse {reverse:.0f} m; all {len(coverage)} controls within 50m")
    (out/"shape-audit.json").write_text(json.dumps(results,indent=2)+"\n")
if __name__=="__main__":main()
