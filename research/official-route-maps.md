# Official TransPadilla route maps

Checked on 22 December 2026. TransPadilla publishes one map per route on its [Linktree](https://linktr.ee/transpadilla.co), which is linked from its Instagram account [@transpadilla.co](https://www.instagram.com/transpadilla.co/). The maps show street names and arrows for the direction of travel. They are the best source found so far for the alignments.

| Route | Map | Announced |
|---|---|---|
| A | [RUTA A.pdf](https://drive.google.com/file/d/1DQrDgC_b4JNXT1YFLQP2XvHC325p0vYP/view) | [23 May 2026](https://www.instagram.com/transpadilla.co/p/DYsg4rviTEy/) |
| B | [RUTA B.pdf](https://drive.google.com/file/d/1EN7wJwywJZh-iMU8GhQZnWub4TRBx2GG/view) | May 2026 |
| C | [RUTA C.pdf](https://drive.google.com/file/d/15ummomfRiFdCpnYxRfLYPOh2Q_px64EI/view) | [5 June 2026](https://www.instagram.com/transpadilla.co/p/DZLmzOSCZAW/) |
| A and B, election day | [Modification](https://drive.google.com/file/d/1Urta6Z65TJqkVNlzfYIsYJT5UuswsM9U/view) | undated; temporary |

The files are undated. Keep links only: no permission to republish the images has been confirmed.

## Turn sequences read from the maps

Street names are transcribed from the maps. Entries marked (?) are hard to read or inferred from the drawing. Verify all turns against OSM. All three routes start at "Punto de Salida" on Calle 15; the district's announcement names the Terminal de Transportes as start and end of A and B.

**Route A**, one-way loop: Calle 15 east – Carrera 7 south (police station, Mercado Nuevo) – Calle 70 west – Dividivi – north to Carrera 7H – Calle 34B west – Carrera 12A north – Calle 33 west (Iglesia Divino Niño) – Carrera 14A north (?) – Calle 28A west – Carrera 15 north (SENA) – Calle 22 west – Carrera 21 north – Calle 15 east (CC Viva Wajiira, 4 Vías) – Carrera 15 north (hospital, Centro Cultural) – Calle Primera east – south past Mercado Viejo (street not labelled) – Calle 15 west (CC Suchiimma) – start.

**Route B**, one-way loop: Calle 15 west – 4 Vías – Carrera 15 south – Calle 27 west (airport) – Calle 27A – Carrera 26 south – Calle 33 west – Carrera 33 north (?) – Calle 15 east – Carrera 26 north (Portal de Comfamiliar) – Calle 14C east – Carrera 20 north – Calle 14A east – Carrera 17 (?) – Calle 14 east – Carrera 15 north (hospital, Palacio de Justicia) – Calle Ancha east – Carrera 6 north – Calle Primera east – Circunvalar south (La Araña) – Carrera 1E (?) southeast (Aire-e office) – Carrera 3 south – Calle 24 west – Estadio Luis E. Cuéllar – Carrera 8 north – Calle 15 west (CC Suchiimma) – start.

**Route C**, two parts:
- University branch, both directions: Calle 15 – La Araña – road to Uniguajira – Universidad de La Guajira.
- City loop, one-way: Calle 15 east – Carrera 6 north (Corpoguajira) – Calle Primera west (Gobernación) – Carrera 11 south – Calle Ancha west – Carrera 15 south (Palacio de Justicia, hospital) – Calle 13 west – Carrera 20 north – Calle 12A west (Marbella) – Carrera 26 south – Calle 15 east – start.

The map does not show whether a bus serves the university before or after the city loop.

The labels on the maps are landmarks. They are not confirmed as stops.

## Election-day change

Buses on A run Calle 35, Carrera 7H, Calle 70, Carrera 12C and Calle 40 in place of Carrera 7 south of Mercado Nuevo. Buses on B use Calle 22 in place of Calle 24. Do not use this as the regular alignment.

## Use in the research feed

`data/official_routes.json` holds these sequences with OpenStreetMap street names. Nearly every turn on the maps is a real crossing in OSM. Differences and choices:

- The link from Calle 33 to Calle 15 on route B is labelled Carrera 33 on the map; in OSM that crossing does not exist there and the bus is routed over Carrera 37 and 36.
- "Carrera 1E" on route B is taken as the road towards Maicao, then Diagonal 22A to Carrera 3.
- The southern part of Carrera 7 on route A is Vía Riohacha - Villa Martín in OSM.
- Route A returns from the coast over Carrera 7 and 6A, which are not labelled on the map.
- Route C is modelled as the city loop first, then the university. The order is not on the map.

## Resolución 1501 of 22 December 2023

The text was not found. The publications page of [Instramd](https://instram.gov.co/sitio/publicacionesLst.php) does not list it, and the press reports do not link to it. A press summary is available from [Guajira News](https://guajiranews.com/actualidad-politica/exalcalde-jose-ramiro-bermudez-destaca-adjudicacion-de-nuevas-rutas-de-transporte-en-riohacha/).

| | Authorization, as reported | Operation, as reported |
|---|---|---|
| Routes | 5 | 3 (A, B, C) |
| Vehicles | 61–73 | 10 at launch; number after C unknown |
| Headway | 5 min peak, 10 min off-peak | not published |
| Coverage | Centro, Copacabana, universities, airport, residential areas | consistent for centre, university and airport; Copacabana not checked |
| Start | within six months | 23 May 2026 |

The authorized alignments are unknown, so it is still open whether the operated routes differ from them. The resolution has to be requested from Instramd.

## Service quality reports

Public comments under the posts above are anecdotal, but suggest that a 10-minute headway is too optimistic: one passenger reported a wait of more than 40 minutes in June, another reported that B did not come on two occasions in July. In November someone still asked for the departure times of C, so no public timetable appears to exist.

## Other leads

- [Q'ruta](https://x.com/QRuta1/status/2058319571396727260) says its app has all routes and stops in Riohacha. Third-party data: compare only, reuse terms unknown.
- [calo159/Transpadilla](https://github.com/calo159/Transpadilla) is a bus tracking app. The routes and stops in the repository are demo data and must not be used. The live app did not start on 22 December. No licence file.
