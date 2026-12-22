#!/usr/bin/env python3
"""Build a fixed-stop feed only from explicitly reviewed input; no automatic publication."""
import argparse, csv, io, json, math, zipfile, calendar
from pathlib import Path
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import holidays

ESTIMATE_NOTE="Recorrido según el mapa oficial de TransPadilla. Paradas, horarios y frecuencias estimados, no confirmados."

def dist(a,b):
    return 6371000*math.hypot(math.radians(a[0]-b[0])*math.cos(math.radians((a[1]+b[1])/2)),math.radians(a[1]-b[1]))

def sec(s):
    h,m,s=map(int,s.split(":"))
    if h<0 or not 0<=m<60 or not 0<=s<60:raise ValueError("Invalid time")
    return h*3600+m*60+s

def time(s):
    return f"{s//3600:02d}:{s//60%60:02d}:{s%60:02d}"

def datecode(d):return d.strftime("%Y%m%d")

def addmonths(d,n):
    y,m=divmod(d.year*12+d.month-1+n,12)
    return date(y,m+1,min(d.day,calendar.monthrange(y,m+1)[1]))

def build(data, out, start, test=False, estimated=False):
    if test and estimated:raise ValueError("Conflicting modes")
    if data.get("status")!=("synthetic_test" if test else "estimated" if estimated else "reviewed"):
        raise ValueError("Only explicitly reviewed input accepted (or synthetic test mode)")
    if not test and not data.get("review_sources"):raise ValueError("Missing review sources")
    end=addmonths(start,3)-timedelta(days=1)
    co=holidays.country_holidays("CO",years=range(start.year,end.year+1))
    agency=data["agency"]
    routes=data["routes"]
    if not routes:raise ValueError("No reviewed routes")
    if len({r["id"] for r in routes})!=len(routes):raise ValueError("Duplicate route id")
    tables={}
    def add(name,**row):tables.setdefault(name,[]).append(row)
    add("agency",agency_id="transpadilla",agency_name=agency["name"],agency_url=agency["url"],agency_timezone="America/Bogota",agency_lang="es")
    stop_registry={}
    for service in ("mon_sat","sun_holiday"):
        for day in (start+timedelta(days=n) for n in range((end-start).days+1)):
            short=day.weekday()==6 or day in co
            if (service=="sun_holiday")==short:
                add("calendar_dates",service_id=service,date=datecode(day),exception_type=1)
    for route in routes:
        rid=route["id"]
        if not route.get("source") or not route.get("schedule_source") or not route.get("stops_source"):
            raise ValueError(f"{rid}: missing evidence")
        coords=route["coordinates"]
        visits=route["visits"]
        if len(coords)<2 or len(visits)<2:raise ValueError(f"{rid}: incomplete route")
        if any(not (-73<x<-72.7 and 11.4<y<11.7) for x,y in coords):raise ValueError(f"{rid}: shape outside Riohacha")
        length=[0.]
        for a,b in zip(coords,coords[1:]):length.append(length[-1]+dist(a,b))
        if length[-1]<=0:raise ValueError("Zero-length shape")
        add("routes",route_id=rid,agency_id="transpadilla",route_short_name=rid,route_long_name=route["name"],route_desc=ESTIMATE_NOTE if estimated else "",route_type=3,route_color=route.get("color",""),route_text_color=route.get("text_color",""),continuous_pickup=1,continuous_drop_off=1)
        for i,(x,y) in enumerate(coords):
            add("shapes",shape_id=rid,shape_pt_lat=y,shape_pt_lon=x,shape_pt_sequence=i+1,shape_dist_traveled=round(length[i]/1000,6))
        last_index=-1
        last_depart=-1
        for v in visits:
            i=v["shape_index"]
            a,b=v["arrival_secs"],v["departure_secs"]
            if not isinstance(i,int) or not last_index<i<len(coords) or not isinstance(a,int) or not isinstance(b,int) or not 0<=a<=b or a<=last_depart:
                raise ValueError(f"{rid}: invalid stop order/times")
            if dist(coords[i],[v["lon"],v["lat"]])>50:raise ValueError(f"{rid}: stop >50m from reviewed shape point")
            if not v.get("source"):raise ValueError(f"{rid}: missing stop evidence")
            row=dict(stop_id=v["stop_id"],stop_name=v["name"],stop_desc=v["source"] if estimated else "",stop_lat=v["lat"],stop_lon=v["lon"])
            if v["stop_id"] in stop_registry and stop_registry[v["stop_id"]]!=row:raise ValueError("Conflicting stop identity")
            stop_registry[v["stop_id"]]=row
            last_index,last_depart=i,b
        if visits[0]["arrival_secs"]!=0 or visits[0]["departure_secs"]!=0:raise ValueError("Frequency template must start at zero")
        for service in ("mon_sat","sun_holiday"):
            trip=f"{rid}_{service}"
            add("trips",route_id=rid,service_id=service,trip_id=trip,shape_id=rid,trip_headsign=route["name"],direction_id=0)
            for i,v in enumerate(visits):
                add("stop_times",trip_id=trip,arrival_time=time(v["arrival_secs"]),departure_time=time(v["departure_secs"]),stop_id=v["stop_id"],stop_sequence=i+1,shape_dist_traveled=round(length[v["shape_index"]]/1000,6),pickup_type=1 if i==len(visits)-1 else 0,drop_off_type=1 if i==0 else 0,timepoint=0)
            previous=-1
            for window in route["service"][service]:
                s,e=sec(window["start"]),sec(window["end"])
                h=window["headway_secs"]
                if not 0<=s<e<=86400 or s<previous or not isinstance(h,int) or h<=0:raise ValueError("Invalid frequency window")
                add("frequencies",trip_id=trip,start_time=time(s),end_time=time(e),headway_secs=h,exact_times=0)
                previous=e
            if previous<0:raise ValueError("Missing service window")
    tables["stops"]=list(stop_registry.values())
    if data.get("fare_cop") is not None:
        add("fare_attributes",fare_id="regular",price=data["fare_cop"],currency_type="COP",payment_method=0,transfers="",agency_id="transpadilla")
        for route in routes:add("fare_rules",fare_id="regular",route_id=route["id"])
    add("feed_info",feed_publisher_name="ColombiaTransit",feed_publisher_url="https://colombiatransit.co",feed_lang="es",feed_start_date=datecode(start),feed_end_date=datecode(end),feed_version=f"{'synthetic-' if test else ''}{datecode(start)}",feed_contact_url="https://github.com/ColombiaTransit/gtfs-riohacha/issues")
    if data.get("attribution"):add("attributions",attribution_id="osm",is_producer=1,**data["attribution"])
    out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,rows in tables.items():
            f=io.StringIO(newline="")
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader();w.writerows(rows)
            z.writestr(name+".txt",f.getvalue())
    print(f"{'SYNTHETIC TEST' if test else 'REVIEWED INPUT'}: {len(routes)} routes, {len(stop_registry)} stops, {start} through {end}")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--start",type=date.fromisoformat,default=datetime.now(ZoneInfo("America/Bogota")).date())
    p.add_argument("--synthetic-test",action="store_true")
    p.add_argument("--estimated",action="store_true",help="Accept input with estimated stops, times and headways")
    a=p.parse_args()
    build(json.loads(a.input.read_text()),a.output,a.start,a.synthetic_test,a.estimated)
