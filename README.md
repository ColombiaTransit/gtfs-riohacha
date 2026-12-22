# GTFS Riohacha

Independent GTFS reconstruction for the urban bus network of Riohacha, La Guajira, Colombia (TransPadilla).

**Download:** https://github.com/ColombiaTransit/gtfs-riohacha/releases/latest/download/gtfs-riohacha.zip

This feed is unofficial. The alignments of routes A, B and C come from the operator's own maps. **Stops, run times and headways are estimates**, because the operator has not published a stop list or timetable. The [release notes](https://github.com/ColombiaTransit/gtfs-riohacha/releases/latest) list all assumptions.

Five routes were authorized in 2023; three are known to operate.

## Operating baseline

The district's [20 May 2026 announcement](https://www.riohacha-laguajira.gov.co/NuestraAlcaldia/SaladePrensa/Paginas/Alcalde-Genaro-Redondo-pone-fin-a-m%C3%A1s-de-dos-d%C3%A9cadas-sin-transporte-p%C3%BAblico-organizado-en-Riohacha.aspx) gives Monday–Saturday 06:00–20:00 and Sundays/holidays 06:00–18:00; COP 3000 introductory regular fare. Both initial routes start and finish at the Terminal de Transportes. These are service windows, not confirmed last departure times.

The [authorization report](https://guajiranews.com/actualidad-politica/exalcalde-jose-ramiro-bermudez-destaca-adjudicacion-de-nuevas-rutas-de-transporte-en-riohacha/) describes five routes with 5-minute peak and 10-minute off-peak headways and 61–73 vehicles. The initial operation used just ten vehicles, so do not adopt those authorized headways as actual service.

[Route C was reported operating on 5 June 2026](https://guajiranews.com/actualidad/mas-conectividad-para-riohacha-con-la-entrada-en-operacion-de-la-ruta-c-de-transpadilla/). No evidence yet of D/E operation. Current operation after June needs verification.

## Building the feed

The routes follow the [official TransPadilla maps](research/official-route-maps.md) of routes A, B and C. `data/official_routes.json` lists the streets of each route and the assumptions for stops, speed and headways. `scripts/trace_official_routes.py` traces them over OpenStreetMap and writes `data/feed_input.json`: shapes, stops, times and headways. **Stops, times and headways are estimates.** The workflow *Build GTFS* builds and validates the feed from that file, so it does not depend on artifacts from earlier runs. To build locally:

```sh
pip install 'holidays>=0.60,<1'
python scripts/build_gtfs.py --estimated --input data/feed_input.json --output build/gtfs.zip
```

To trace the routes again, for example after a change in `data/official_routes.json` or OpenStreetMap:

1. Run *OSM transit inventory* on `main`.
2. Run *Trace official routes*.
3. Review `feed_input.json` in its artifact and commit it as `data/feed_input.json`.

*Release GTFS* builds, validates and publishes the feed. It runs when the feed input or the builder changes on `main`, and every month, because the calendar covers three months from the build date. The download address stays the same.

## Next steps

- Request the complete Resolución 1501 of 22 December 2023 from Instramd and check whether the operational routes differ from the authorization. The [official maps of routes A, B and C](research/official-route-maps.md) have been found; the resolution is not online.
- Replace the estimated stops, run times and headways with observed or official data.
- Confirm the current number of buses per route, the last departures and whether route C runs the city loop or the university first.
- Verify that the routes still run as mapped; no operator news was found after June 2026.

No Moovit data is used. OSM-derived data must retain appropriate attribution and comply with ODbL.
