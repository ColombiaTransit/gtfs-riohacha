#!/usr/bin/env python3
"""Research reports only; does not emit a publishable GTFS."""
import argparse,calendar,csv,json,math
from datetime import date,datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import holidays

def add_months(d,n):
    y,m=divmod(d.year*12+d.month-1+n,12)
    return date(y,m+1,min(d.day,calendar.monthrange(y,m+1)[1]))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--inventory",type=Path,default=Path("inventory"))
    p.add_argument("--start",type=date.fromisoformat,default=datetime.now(ZoneInfo("America/Bogota")).date())
    args=p.parse_args()
    out=args.inventory
    out.mkdir(parents=True,exist_ok=True)
    spec=json.loads(Path("data/service_assumptions.json").read_text())
    assert spec["publication"]["allow"] is False
    end=add_months(args.start,spec["calendar"]["months"])-timedelta(days=1)
    co=holidays.country_holidays("CO",years=range(args.start.year,end.year+1))
    with (out/"research-service-days.csv").open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["date","service_class","holiday","window_start","window_end","applies_to","status"])
        day=args.start
        while day<=end:
            short=day.weekday()==6 or day in co
            window=spec["confirmed_launch"]["sun_holiday" if short else "mon_sat"]
            w.writerow([day.isoformat(),"sun_holiday" if short else "mon_sat",co.get(day,""),*window,"A/B","launch_baseline_only"])
            day+=timedelta(days=1)
    print(f"Calendar scenario: {args.start} through {end}, {(end-args.start).days+1} days")
    print("Colombian holidays:",", ".join(f"{d}: {co[d]}" for d in sorted(co) if args.start<=d<=end))
    with (out/"research-headways.csv").open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["route","distance_km","drive_minutes","extra_minutes","cycle_minutes","vehicles","headway_minutes_rounded_up","status"])
        for rid,name in spec["scenario"]["route_shapes"].items():
            shape=out/name
            if not shape.exists():
                raise SystemExit(f"Missing candidate geometry: {name}")
            props=json.loads(shape.read_text())["properties"]
            assert props["route_id"]==rid and props["status"]=="candidate_not_approved"
            drive=props["time_ms"]/60000
            for extra in spec["scenario"]["extra_minutes"]:
                for fleet in spec["scenario"]["fleet_per_route"]:
                    headway=math.ceil((drive+extra)/fleet)
                    w.writerow([rid,round(props["distance_m"]/1000,3),round(drive,2),extra,round(drive+extra,2),fleet,headway,"unverified_scenario"])
                    if extra==8:
                        print(f"{rid}: {fleet} buses, {drive+extra:.1f} min cycle, {headway} min headway (scenario)")
    print("C: no complete route or verified service hours/fleet; no headway derived.")
    print("No GTFS produced; designated boarding points and current schedules unverified.")
if __name__=="__main__":
    main()
