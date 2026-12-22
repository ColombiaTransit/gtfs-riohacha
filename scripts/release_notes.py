#!/usr/bin/env python3
"""Check a built research feed and print the release notes in Markdown."""
import csv,io,json,sys,zipfile
from pathlib import Path

def main(directory):
    notices=json.loads((directory/"validator-report/report.json").read_text())["notices"]
    count=lambda level:sum(n.get("totalNotices",0) for n in notices if n.get("severity")==level)
    if count("ERROR"):raise SystemExit("Validator errors; refusing release")
    with zipfile.ZipFile(directory/"gtfs-riohacha-RESEARCH-NOT-OFFICIAL.zip") as z:
        rows=lambda name:list(csv.DictReader(io.StringIO(z.read(name+".txt").decode())))
        routes,stops,trips,info=rows("routes"),rows("stops"),rows("trips"),rows("feed_info")[0]
        headways={next(t["route_id"] for t in trips if t["trip_id"]==f["trip_id"]):int(f["headway_secs"])//60 for f in rows("frequencies")}
        fare=rows("fare_attributes")[0]["price"]
    if not info["feed_version"].startswith("RESEARCH-UNVERIFIED-"):raise SystemExit("Not a research feed")
    day=lambda d:f"{d[:4]}-{d[4:6]}-{d[6:]}"
    print("## Riohacha: research GTFS, not official")
    print()
    print("Reconstruction of the TransPadilla bus routes in Riohacha. The streets and directions follow the operator's own route maps. **Stops, run times and headways are estimates** and are not confirmed by the operator.")
    print()
    print("| Route | Course | Estimated headway |")
    print("|---|---|---|")
    for r in routes:print(f"| {r['route_short_name']} | {r['route_long_name']} | {headways[r['route_id']]} min |")
    print()
    print(f"- {len(stops)} stops; `stop_desc` gives the origin of each one.")
    print(f"- Valid from {day(info['feed_start_date'])} to {day(info['feed_end_date'])}. Fare: COP {fare}.")
    print("- Service: 06:00–20:00 Monday to Saturday, 06:00–18:00 on Sundays and holidays, as announced in May 2026.")
    print(f"- MobilityData validator: errors 0, warnings {count('WARNING')}.")
    print("- Prerelease `research-20261213` used guessed routes and is replaced by this one.")
    print("- Sources: [route maps and turn sequences](https://github.com/ColombiaTransit/gtfs-riohacha/blob/main/research/official-route-maps.md); map data © OpenStreetMap contributors (ODbL).")
    print()
    print("**No oficial. Paradas, horarios y frecuencias estimados. No utilizar como información confirmada de viaje.**")

if __name__=="__main__":main(Path(sys.argv[1]))
