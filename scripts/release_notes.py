#!/usr/bin/env python3
"""Check a built feed and print the release notes in Markdown."""
import csv,io,json,sys,zipfile
from pathlib import Path

def main(directory,definition):
    spec=json.loads(definition.read_text());service,rules=spec["service"],spec["stops"]
    notices=json.loads((directory/"validator-report/report.json").read_text())["notices"]
    count=lambda level:sum(n.get("totalNotices",0) for n in notices if n.get("severity")==level)
    if count("ERROR"):raise SystemExit("Validator errors; refusing release")
    with zipfile.ZipFile(directory/"gtfs-riohacha.zip") as z:
        rows=lambda name:list(csv.DictReader(io.StringIO(z.read(name+".txt").decode())))
        routes,stops,trips,info=rows("routes"),rows("stops"),rows("trips"),rows("feed_info")[0]
        route_of={t["trip_id"]:t["route_id"] for t in trips}
        headways={route_of[f["trip_id"]]:int(f["headway_secs"])//60 for f in rows("frequencies")}
        fare=rows("fare_attributes")[0]["price"]
    day=lambda d:f"{d[:4]}-{d[4:6]}-{d[6:]}"
    osm=sum(s["stop_id"].startswith("osm_") for s in stops)
    hours=lambda key:"–".join(t[:5] for t in service["windows"][key])
    print(f"""GTFS feed for the TransPadilla city buses in Riohacha, La Guajira. Unofficial: made by ColombiaTransit, not by the operator.

**Download:** https://github.com/ColombiaTransit/gtfs-riohacha/releases/latest/download/gtfs-riohacha.zip

| Route | Course | Headway (estimated) |
|---|---|---|""")
    for r in routes:print(f"| {r['route_short_name']} | {r['route_long_name']} | {headways[r['route_id']]} min |")
    print(f"""
Valid from {day(info['feed_start_date'])} to {day(info['feed_end_date'])}. {len(stops)} stops. MobilityData validator: errors 0, warnings {count('WARNING')}.

## From published sources

- **Routes:** streets and direction of travel follow the [operator's own maps](https://github.com/ColombiaTransit/gtfs-riohacha/blob/main/research/official-route-maps.md) of A, B and C. A few turns that are unclear on the maps are interpreted.
- **Service hours:** {hours('mon_sat')} Monday to Saturday, {hours('sun_holiday')} on Sundays and holidays, as announced for A and B in May 2026.
- **Fare:** COP {fare}, the introductory fare of May 2026.

## Assumptions

- **Stops:** the operator has not published a stop list. {osm} stops come from OpenStreetMap; the other {len(stops)-osm} are placed at crossings or landmarks on the route. Buses may stop elsewhere. `stop_desc` gives the origin of each stop.
- **Headways:** calculated from {sum(service['buses'].values())} buses, divided over A, B and C as {'/'.join(str(service['buses'][r['route_id']]) for r in routes)}. Ten buses were reported at launch, before route C; the current number is unknown. Passengers have reported longer waits.
- **Run times:** {service['speed_kmh']} km/h in the city, faster on the roads out of town, plus {service['dwell_secs']} seconds per stop. Not measured.
- **Last departures:** set so that each trip ends within the service hours.
- **Route C:** the same hours as A and B are assumed. The city loop is assumed to come before the university.
- **Current operation:** no operator news was found after June 2026.

Corrections are welcome as an [issue](https://github.com/ColombiaTransit/gtfs-riohacha/issues), in Spanish or English. Map data © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).

> **En español:** feed no oficial. Los recorridos siguen los mapas publicados por TransPadilla. Las paradas, los horarios de paso y las frecuencias son estimados y no están confirmados por la empresa.""")

if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
