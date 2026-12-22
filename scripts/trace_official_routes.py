#!/usr/bin/env python3
"""Trace the official route maps over OpenStreetMap streets, respecting one-way streets."""
import collections,heapq,json,math,re,sys
from pathlib import Path

OFF_STREET=8  # cost factor for a street that is not named in the leg
TERMINAL="terminal"

def dist(a,b):
    """Metres between two (lat, lon) points."""
    return 6371000*math.hypot(math.radians(a[1]-b[1])*math.cos(math.radians((a[0]+b[0])/2)),math.radians(a[0]-b[0]))

def clean(name):
    return re.sub(r"^Avenida ","",name or "")

class Network:
    def __init__(self,ways):
        self.xy={};self.out=collections.defaultdict(list);self.names=collections.defaultdict(set)
        for way in ways:
            tags=way.get("tags",{})
            if tags.get("access") in ("no","private"):continue
            nodes,name=way["nodes"],clean(tags.get("name"))
            for n,p in zip(nodes,way["geometry"]):
                self.xy[n]=(p["lat"],p["lon"])
                if name:self.names[n].add(name)
            oneway=tags.get("oneway") or ("yes" if tags.get("junction")=="roundabout" else "no")
            for a,b in zip(nodes,nodes[1:]):
                if oneway!="-1":self.out[a].append((b,name))
                if oneway not in ("yes","true","1"):self.out[b].append((a,name))

    def crossing(self,a,b):
        found=[n for n,names in self.names.items() if a in names and b in names]
        if not found:raise ValueError(f"No crossing {a} / {b}")
        return found

    def split_at(self,label,point,street=None,limit=60):
        """Insert nodes on the nearest edge in each direction; returns them."""
        best={}
        for a in list(self.out):
            for b,name in self.out[a]:
                if street and name!=street:continue
                p,q=self.xy[a],self.xy[b];k=math.cos(math.radians(point[0]))
                dx,dy=(q[1]-p[1])*k,q[0]-p[0];l=dx*dx+dy*dy
                if not l:continue
                t=max(0.02,min(0.98,((point[1]-p[1])*k*dx+(point[0]-p[0])*dy)/l))
                m=(p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1]))
                d=dist(point,m);heading="E" if q[1]>p[1] else "W"
                if d<=limit and d<best.get(heading,(1e9,))[0]:best[heading]=(d,a,b,name,m)
        if not best:raise ValueError(f"{label}: no street within {limit} m")
        made=[]
        for heading,(d,a,b,name,m) in best.items():
            n=f"{label}-{heading}";self.xy[n]=m;self.names[n].add(name)
            self.out[a]=[(n,x) if (c,x)==(b,name) else (c,x) for c,x in self.out[a]]
            self.out[n].append((b,name));made.append(n)
        return made

    def leg(self,start,streets,targets):
        """Cheapest path from any start (node -> cost, path) to every target."""
        heap=[(c,i,n,None) for i,(n,(c,_)) in enumerate(start.items())];heapq.heapify(heap)
        done={};todo=set(targets);count=len(heap)
        while heap and todo:
            cost,_,node,prev=heapq.heappop(heap)
            if node in done:continue
            done[node]=(cost,prev);todo.discard(node)
            for b,name in self.out[node]:
                if b in done:continue
                if prev is None:
                    path=start[node][1]
                    if len(path)>1 and path[-2]==b:continue  # no U-turn at a leg boundary
                count+=1
                heapq.heappush(heap,(cost+dist(self.xy[node],self.xy[b])*(1 if name in streets else OFF_STREET),count,b,node))
        result={}
        for t in targets:
            if t not in done:continue
            tail=[t]
            while done[tail[-1]][1] is not None:tail.append(done[tail[-1]][1])
            tail.reverse()
            result[t]=(done[t][0],start[tail[0]][1]+tail[1:])
        if not result:raise ValueError(f"Leg on {streets}: target not reachable")
        return result

def trace(net,route,terminals):
    state={n:(0,[n]) for n in terminals};uturn_ok=set()
    for leg in route["legs"]:
        to=leg["to"]
        if to==TERMINAL:targets=terminals
        elif isinstance(to,dict):targets=to["nodes"]
        else:targets=net.crossing(*to)
        state=net.leg(state,leg["on"],targets)
        if isinstance(to,dict):  # turning point: allow leaving the way the bus came
            n,(c,path)=min(state.items(),key=lambda x:x[1][0])
            state={m:(c,path+([m] if m!=n else [])) for m in targets}
    return min(state.values(),key=lambda x:x[0])[1]

def edge_names(net,path):
    out=[]
    for a,b in zip(path,path[1:]):
        out.append(next((name for c,name in net.out[a] if c==b),None))
    return out

def load(inventory,definition):
    net=Network(json.loads((Path(inventory)/"roads.json").read_text())["elements"])
    spec=json.loads(Path(definition).read_text());t=spec["terminal"]
    terminals=net.split_at(TERMINAL,t["point"],t["street"],limit=150)
    for route in spec["routes"]:
        for leg in route["legs"]:
            if isinstance(leg["to"],dict):leg["to"]["nodes"]=net.split_at(leg["to"]["name"],leg["to"]["point"],limit=600)
    return net,spec,terminals

def along(points):
    out=[0.]
    for a,b in zip(points,points[1:]):out.append(out[-1]+dist(a,b))
    return out

def project(p,a,b):
    """Distance, fraction along a-b, projected point and side (positive = left of travel)."""
    k=math.cos(math.radians(p[0]))*111195
    dx,dy=(b[1]-a[1])*k,(b[0]-a[0])*111195;px,py=(p[1]-a[1])*k,(p[0]-a[0])*111195
    l=math.hypot(dx,dy) or 1e-9;t=max(0,min(1,(px*dx+py*dy)/l**2))
    q=(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))
    return dist(p,q),t,q,(dx*py-dy*px)/l

def right_of(p,a,b,metres):
    k=math.cos(math.radians(p[0]))*111195
    dx,dy=(b[1]-a[1])*k,(b[0]-a[0])*111195;l=math.hypot(dx,dy) or 1e-9
    return (p[0]-dx/l*metres/111195,p[1]+dy/l*metres/k)

def heading(a,b):
    return math.degrees(math.atan2((b[1]-a[1])*math.cos(math.radians(a[0])),b[0]-a[0]))%360

def turn(a,b):
    return abs((a-b+180)%360-180)

def osm_candidates(points,cum,elements,rules):
    found=[]
    for e in elements:
        tags=e.get("tags",{})
        if f"{e['type']}/{e['id']}" in rules["exclude_osm"]:continue
        if tags.get("highway")!="bus_stop" and tags.get("public_transport")!="platform":continue
        pos=e.get("center",e);p=(pos["lat"],pos["lon"]);near=[]
        for i,(a,b) in enumerate(zip(points,points[1:])):
            d,t,q,side=project(p,a,b)
            if d<=rules["osm_max_distance_m"] and side<=3:near.append((cum[i]+t*(cum[i+1]-cum[i]),d,i,q))
        near.sort()
        while near:  # one candidate per separate passage
            group=[x for x in near if x[0]-near[0][0]<100];near=near[len(group):]
            s,d,i,q=min(group,key=lambda x:x[1])
            found.append(dict(s=s,seg=i,q=q,pos=p,id=f"osm_{e['type']}_{e['id']}",label=tags.get("name","")))
    return found

def street_label(net,path,names,j):
    """'<street> con <cross street>' at path node j, or None."""
    street=names[j]
    if not street or street.startswith("Rotonda"):return None
    cross=sorted(n for n in net.names[path[j]] if n and n!=street and not n.startswith(("Rotonda","Puente")))
    return re.sub(r"\bCircunvalar\b","Avenida Circunvalar",f"{street} con {cross[0]}") if cross else None

def choose_stops(net,path,names,points,cum,elements,rules,ends):
    """OSM stops first; then fill gaps with estimated stops at named crossings."""
    total=cum[-1];chosen=[dict(s=s,fixed=True) for s in ends]
    def free(s,gap):return all(abs(s-c["s"])>=gap for c in chosen)
    options=[]
    for j in range(1,len(path)-1):
        if names[j]!=names[j-1]:continue  # not on the corner itself
        label=street_label(net,path,names,j)
        if label and names[j] not in rules["no_estimates_on"] and names[j-1] not in rules["no_estimates_on"]:
            options.append(dict(s=cum[j],seg=j,q=points[j],pos=None,id=None,label=label))
    osm=sorted(osm_candidates(points,cum,elements,rules),key=lambda c:c["s"])
    for mark in rules["landmarks"]:  # places named on the official maps
        near=[c for c in osm+options if dist(c["q"],mark["point"])<=mark["within_m"]]
        if near:
            c=min(near,key=lambda c:(c["id"] is None,dist(c["q"],mark["point"])))
            if free(c["s"],rules["min_spacing_m"]):chosen.append(dict(c,landmark=mark["name"]))
    for c in osm:
        if free(c["s"],rules["min_spacing_m"]):chosen.append(c)
    while True:
        chosen.sort(key=lambda c:c["s"]);added=None
        for a,b in zip(chosen,chosen[1:]):
            gap=b["s"]-a["s"]
            if gap<=rules["max_gap_m"]:continue
            goal=a["s"]+gap/max(2,round(gap/rules["spacing_m"]))
            fit=[o for o in options if o["s"]-a["s"]>=rules["min_spacing_m"] and b["s"]-o["s"]>=rules["min_spacing_m"]]
            if fit:
                added=min(fit,key=lambda o:abs(o["s"]-goal));break
        if not added:break
        chosen.append(added)
    return [c for c in chosen if "fixed" not in c]

def hms(s):
    return f"{int(s)//3600:02d}:{int(s)//60%60:02d}:{int(s)%60:02d}"

def build_input(net,spec,terminals,elements,inventory_run):
    rules,service=spec["stops"],spec["service"];registry=[];routes=[];report=[]
    def register(pos,head,stop_id,name,source):
        for r in registry:
            if r["id"]==stop_id or (dist(r["pos"],pos)<rules["share_within_m"] and turn(r["head"],head)<60):return r
        r=dict(id=stop_id,pos=pos,head=head,name=name,source=source);registry.append(r);return r
    for route in spec["routes"]:
        path=trace(net,route,terminals);names=edge_names(net,path)
        keep=[0]+[i for i in range(1,len(path)) if dist(net.xy[path[i-1]],net.xy[path[i]])>0.05]
        path=[path[i] for i in keep];names=[names[i-1] for i in keep[1:]]
        points=[net.xy[n] for n in path];cum=along(points)
        visits=[]
        for i,n in enumerate(path):
            if n in terminals:visits.append(dict(s=cum[i],seg=i,q=points[i],terminal=True))
        for leg in route["legs"]:
            if isinstance(leg["to"],dict):
                i=next(i for i,n in enumerate(path) if n in leg["to"]["nodes"])
                visits.append(dict(s=cum[i],seg=i,q=points[i],pos=points[i],id="est_uniguajira",label=leg["to"]["name"],plain=True))
        visits+=choose_stops(net,path,names,points,cum,elements,rules,[v["s"] for v in visits])
        visits.sort(key=lambda v:v["s"])
        shape=list(points);offset=0;out=[];clock=0.;previous=0.
        def travel(s0,s1):
            t=0
            for i,name in enumerate(names):
                part=min(s1,cum[i+1])-max(s0,cum[i])
                if part>0:t+=part/(service["speed_kmh_by_street"].get(name or "",service["speed_kmh"])/3.6)
            return t
        for k,v in enumerate(visits):
            i=min(v["seg"],len(points)-2);head=heading(points[i],points[i+1])
            if v.get("terminal"):
                if k==len(visits)-1:head=heading(points[-2],points[-1])
                side="E" if head<180 else "W"
                stop=register(right_of(v["q"],points[i],points[i+1],5),head,f"terminal_calle15_{side}",spec["terminal"]["name"]+" (Calle 15)","Punto de salida según el mapa oficial; posición estimada")
            else:
                generic=not v["label"] or re.search("ruta|parada",v["label"],re.I)
                label=v["label"]
                if generic:
                    j=min(range(len(path)),key=lambda j:abs(cum[j]-v["s"])+(0 if street_label(net,path,names,min(j,len(names)-1)) else 1e6))
                    label=street_label(net,path,names,min(j,len(names)-1))
                if v.get("landmark"):label=f"{v['landmark']} ({label})"
                pos=v["pos"] or right_of(v["q"],points[i],points[i+1],5)
                estimated=v["id"] is None or v["id"].startswith("est_")
                sid=v["id"] or f"est_{path[v['seg']]}_{round(head/90)%4}"
                stop=register(pos,head,sid,label,"Parada estimada sobre el recorrido oficial; sin confirmar" if estimated else f"Parada de OpenStreetMap ({v['id'][4:].replace('_',' ')}); uso por TransPadilla sin confirmar")
            if out and out[-1]["stop_id"]==stop["id"]:continue
            clock+=travel(previous,v["s"]);previous=v["s"]
            i=v["seg"]+offset
            if i+1<len(shape) and dist(shape[i+1],v["q"])<=0.5:i+=1  # stop is at the next node
            elif dist(shape[i],v["q"])>0.5:
                offset+=1;i+=1;shape.insert(i,v["q"])
            arrive=round(clock);last=k==len(visits)-1
            if out and not last:clock+=service["dwell_secs"]
            out.append(dict(stop_id=stop["id"],name=stop["name"],lat=round(stop["pos"][0],7),lon=round(stop["pos"][1],7),shape_index=i,arrival_secs=arrive,departure_secs=round(clock),source=stop["source"]))
        duration=out[-1]["arrival_secs"];buses=service["buses"][route["id"]]
        step=service["round_headway_to_secs"];headway=math.ceil((duration+service["layover_secs"])/buses/step)*step
        windows={day:[dict(start=a,end=hms(int(b[:2])*3600-duration+1),headway_secs=headway)] for day,(a,b) in service["windows"].items()}
        routes.append(dict(id=route["id"],name=route["name"],color=route["color"],text_color=route["text_color"],source=spec["source"],schedule_source=service["source"],stops_source=rules["source"],coordinates=[[round(p[1],7),round(p[0],7)] for p in shape],visits=out,service=windows))
        report.append(f"{route['id']}: {cum[-1]/1000:.2f} km, {len(out)} stop visits, {duration/60:.0f} min, every {headway//60} min with {buses} buses")
    data=dict(status="estimated",review_sources=[f"{spec['source']}; OSM inventory run {inventory_run}; stops, times and headways estimated"],agency=spec["agency"],fare_cop=spec["fare_cop"],attribution=spec["attribution"],routes=routes)
    return data,report

if __name__=="__main__":
    inventory,definition,output=map(Path,sys.argv[1:4])
    net,spec,terminals=load(inventory,definition)
    for route in spec["routes"]:
        path=trace(net,route,terminals);named={s for leg in route["legs"] for s in leg["on"]}
        off=sum(dist(net.xy[a],net.xy[b]) for a,b,n in zip(path,path[1:],edge_names(net,path)) if n not in named)
        print(f"{route['id']}: {off:.0f} m on streets not named in the definition")
    elements=json.loads((inventory/"osm-transit.json").read_text())["elements"]
    data,report=build_input(net,spec,terminals,elements,(inventory/"source-run.txt").read_text().strip())
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n")
    print("\n".join(report))
