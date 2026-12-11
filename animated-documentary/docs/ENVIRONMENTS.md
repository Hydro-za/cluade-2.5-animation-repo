# Environments

A location is a named entry in `locations.json`: a **kit** (a seeded painter function in `docu/env.py`), a
**seed**, **params** and the **times of day** it is used at. The same entry is the same place in every shot.

```json
"rue": {"kit": "paris_street", "seed": 11, "params": {"tower_x": 1450}, "tods": ["day", "golden", "dusk", "night"]}
```

## Kits and their params
| Kit | Params (defaults) | Use for |
|---|---|---|
| `paris_street` | tower_x 1450 | 19th/20th-century city street, Haussmann facades, lamps, windows lit at night |
| `eiffel_plaza` | rust 0.0, tower_h 1500 | a landmark tower over a park (rust 0-1 ages it) |
| `hotel_salon` | stripe, windows [260,1460], painting_x, chandelier_x, table true, table_y | grand interiors, meetings |
| `title_wall` | text "PARIS, 1925", stone | chapter cards: an engraved plaque with torches |
| `desk_insert` | doc newspaper/letterhead, masthead, date, headline [2 lines], rust, org1, org2, tag | close inserts on documents |
| `paper_map` | pin (900,520), label | "where" beats |
| `night_forest` | moon_x 1480, bats 3 | wilderness, survival, mystery |
| `stone_interior` | banner, torches, banners, rack, rack_x | castles, cells, vaults, temples |
| `office` | wall, window_x, cabinets_x, pinboard_x, clock_x, desk, desk_y | police stations, newsrooms, labs |
| `sea` | ship, ship_x | voyages, disasters at sea |

Times of day (`TOD` in `docu/env.py`): `day`, `golden`, `dusk`, `night`, `interior`. Each sets the sky colours, a colour
grade (baked into every colour), lights on/off and moon/stars.

## Layers and parallax
A kit calls `sc.sky(fn)` once and `sc.add(depth, static=..., dynamic=..., front=..., emissive=...)` per layer.
- `depth` p: 0 = fixed sky, 1 = the ground plane the actors stand on (y = `GY` = 930), > 1 = foreground in front of the actors.
  The camera moves each layer by `p`.
- `static(cv)` is recorded once into a `skia.Picture` per (location, time of day), with the grade baked in. Put
  everything that doesn't move here.
- `dynamic(cv, t)` is drawn every frame (smoke, flicker, clouds). Keep it cheap: solid fills only.
- `emissive`: `"inline"` = drawn ungraded at its depth (lit windows), `"over"` = drawn after actors and foreground (glows).
- The world spans x -1600 to 3600, so wide pans never show an edge.

## Locking
```
python tools/sheets.py locations locations.json         # sheets/<loc>_sheet.png (every tod) + parallax tile + locations.lock
python tools/sheets.py locations locations.json --relock
```
The lock hashes kit + seed + params + `KIT_VERSION` + the kit function's source code, so editing a kit invalidates
every location built on it (rendering refuses) until you re-render the sheets, check them and relock.

## Writing a new kit
Copy the nearest kit. Use only `D.shape`/`D.fill` with flat colours, `D.INK_HEX` outlines, `rng` for all variation (never
`random`) and `D.vgradient`/`D.glow` for anything soft (they are cached). Register it in `KITS`, add it to
`assets/kit_gallery/locations.json`, run `sheets.py locations` on the gallery and look at the sheet.
