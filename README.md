# GTFS Riohacha

Independent GTFS reconstruction for the urban bus network of Riohacha, La Guajira, Colombia (TransPadilla).

**Research stage — not a passenger-ready GTFS feed.** Three routes are documented as having entered operation; five were authorized in 2023. The alignments of A, B and C come from the operator's own maps. No stop list, timetable or observed headways are available yet.

## Operating baseline

The district's [20 May 2026 announcement](https://www.riohacha-laguajira.gov.co/NuestraAlcaldia/SaladePrensa/Paginas/Alcalde-Genaro-Redondo-pone-fin-a-m%C3%A1s-de-dos-d%C3%A9cadas-sin-transporte-p%C3%BAblico-organizado-en-Riohacha.aspx) gives Monday–Saturday 06:00–20:00 and Sundays/holidays 06:00–18:00; COP 3000 introductory regular fare. Both initial routes start and finish at the Terminal de Transportes. These are service windows, not confirmed last departure times.

The [authorization report](https://guajiranews.com/actualidad-politica/exalcalde-jose-ramiro-bermudez-destaca-adjudicacion-de-nuevas-rutas-de-transporte-en-riohacha/) describes five routes with 5-minute peak and 10-minute off-peak headways and 61–73 vehicles. The initial operation used just ten vehicles, so do not adopt those authorized headways as actual service.

[Route C was reported operating on 5 June 2026](https://guajiranews.com/actualidad/mas-conectividad-para-riohacha-con-la-entrada-en-operacion-de-la-ruta-c-de-transpadilla/). No evidence yet of D/E operation. Current operation after June needs verification.

## Building the feed

The routes follow the [official TransPadilla maps](research/official-route-maps.md) of routes A, B and C. `data/official_routes.json` lists the streets of each route and the assumptions for stops, speed and headways. `scripts/trace_official_routes.py` traces them over OpenStreetMap and writes `data/research_input.json`: shapes, stops, times and headways. **Stops, times and headways are estimates.** The workflow *Build research GTFS* builds and validates the feed from that file, so it does not depend on artifacts from earlier runs. To build locally:

```sh
pip install 'holidays>=0.60,<1'
python scripts/build_gtfs.py --research --input data/research_input.json --output build/gtfs.zip
```

To make new estimates, run *OSM transit inventory* on `main`, then *Reconstruct route candidates*. Review `build/research-input.json` in its artifact before committing it as `data/research_input.json`.

## Next steps

- Request the complete Resolución 1501 of 22 December 2023 from Instramd and check whether the operational routes differ from the authorization. The [official maps of routes A, B and C](research/official-route-maps.md) have been found; the resolution is not online.
- Replace the estimated stops, run times and headways with observed or official data.
- Inventory OSM stops, route relations and named streets; independently verify stop-to-route association and sequence.
- Reconstruct bus-compatible street geometry and travel times using verified waypoints, not straight lines between neighborhoods.
- Confirm actual headways, fleet allocation after C, last departures and holiday schedule. Use Python holidays for Colombia when building the feed.
- Generate and validate GTFS, with a rolling three-month service calendar. Do not publish a feed until geometry and service assumptions are documented and checked.

No Moovit data is used. OSM-derived data must retain appropriate attribution and comply with ODbL.
