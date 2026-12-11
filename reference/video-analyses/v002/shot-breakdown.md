# v002 — shot breakdown

Generated from `shots.json` (verified against every 2 s contact sheet and full-resolution frames; measurements from
`metadata/frames/v002.csv`). Every cell in the table is **[OBS]** unless it says otherwise; camera sizes/lenses are
estimates from framing (**[INT]**). Frames are cited as `v002_fNNNNN`; frame n = n/30 s.

## Corrections to the automatic detection (`metadata/shots/v002.json`, 27 shots -> 33 verified)

| Auto | Verdict | Evidence |
|---|---|---|
| s01 (0-104) | **Split** at f45: smash MS vs. camera travelling off the hero to the horse | motion rises 12.9 -> 23.5 px/f f36-40 |
| boundary f162 (s02/s03) | **Not a cut** — continuous whip-zoom f152-166 (motion 25-30 px/f, hist delta <= 0.13); new shot begins at f152 | v002_f00158 (5.27 s) |
| s03 (162-461) | **Split into 5**: bench 3-shot (152-202), push to hero (203-315), truck to two-shot (316-370), mirror fly-through (371-394), street establisher (395-459) | v002_f00203, v002_f00320, v002_f00374, v002_f00396 |
| cuts f547/570/592/607 | **Iris transitions** (circular mask 3-4 f) into/out of a POV insert, not plain cuts | luma 0.66 -> 0.25 over f546-549 |
| s09 (663-821) | **Split** at f713 (fast truck right to the bench two-shot) | motion ~29 px/f f713-725 |
| s10 (822-1053) | **Split** at f933 (tracking ends, camera yaws to the far horse) | v002_f00945 (31.50 s) |
| s11-s13 (1054-1178), auto boundaries f1103, f1117 | **Re-cut**: f1103/f1117 fall inside one follow-arc (1099-1120); real beats are 1050-1098 / 1099-1165 / 1166-1294 | v002_f01105, v002_f01112, v002_f01170 |
| f1083-1085 (not flagged) | Not a shot change: a 3-frame cross-fade between two poses (seated -> standing) | v002_f01084 (36.13 s) |
| cut f1297 + dissolve 1299-1302 | One **match-dissolve** f1290-1300 (milk bottle -> milk crate) | v002_f01296 (43.20 s) |
| s16/s17 boundary f1421 | Crash-zoom starts at f1415, not 1421 | motion 25.7 at f1415, peak 67 at f1423 |
| s18/s19 (1442-1463) | **Merged**: dissolve f1440-1446 then one wire fly; f1453 is not a boundary | v002_f01446, v002_f01455 |
| cut f1464 | **Confirmed** — the only plain hard cut (dusk exterior -> daylight window) | v002_f01463 / v002_f01464 |
| s21 (1527-1537) | **Not a shot** — part of one pan desk -> board -> new character | v002_f01530 (51.00 s) |
| dissolve f1609-1612 | **False** — continuous push-in; real break is the lens fly-through f1621-1629 | v002_f01624 (54.13 s) |
| whips f1665, f1684 | **Confirmed** whip-pans with motion blur | v002_f01665, v002_f01682 |
| cut f1743 | **False** — inside dissolve f1737-1748 | v002_f01743 |
| (missed) f1857 | **Added**: payoff cash cascade starts (hist delta 0.247) | v002_f01857 (61.90 s) |

## Shot table

| ID | Time (s) / frames | Environment | Characters & action | Camera | Lighting / VFX | Out | Key frames |
|---|---|---|---|---|---|---|---|
| s01 | 0.00-1.50 / 0-44 (45 f) | outdoor grandstand rail, red-plank table, blue sky #3876f1 to #61a2fe with cumulus, dirt track behind | bettor: holds mallet raised f00-27 (tiny idle wobble), brings it down in ONE frame f27->f28, keeps a smug half-lidded face through the smash; pink piggy bank prop #e05882, shaded 3D: crack lines drawn on the 3D body at contact f28, bursts f29-35 into 30+ shards and coins — prop: mallet contact f28 (no in-between); shards fly up/right, coins scatter on planks f30-44 | MS, eye-level, ~5 deg low, normal; near-static creep f0-27; no shake observed at impact; dolly right begins f36 (motion 12.9 -> 23.5 px/f by f40) | bright midday, key from upper left, crisp cast shadows on planks; VFX: crack-line decal then rigid-body style shatter with blurred shards and coin glints | continuous | v002_f00000, v002_f00027, v002_f00028, v002_f00033, v002_f00044 |
| s02 | 1.50-3.50 / 45-104 (60 f) | same grandstand, rail and dirt track #be5929-family, dust plumes, distant fence | the bettor: left behind as camera moves; tan horse + small jockey: plods into frame through settling dust f78-99 — prop: debris lands on table edge f45-55 | WS->MLS, eye-level, wide; dolly/arc right ~60 deg along the rail f40-75, then slow push to horse f75-99, ease-in-out | same day light; dust volumes back-lit; VFX: dust cloud cards, slight motion blur on whip portion f45-60 | dissolve | v002_f00045, v002_f00060, v002_f00080, v002_f00099 |
| s03 | 3.50-5.07 / 105-151 (47 f) | interior betting hall: wall-height odds boards, ladder, ticket-strewn floor, window to street | skeptic: laughs, leans back f126-148; crowd of 5 regulars incl. feather-hat woman: laugh, small head bobs; chalker on ladder: grins | WS, eye-level, wide; static creep | warm interior, window daylight from back, floor scattered paper tickets; VFX: dissolve in f100-109 (10 f) | whip | v002_f00105, v002_f00130, v002_f00148 |
| s04 | 5.07-6.77 / 152-202 (51 f) | betting-window bench with striped cushion, open window to sunny street | glasses man in grey suit: stands, holds a bill; bettor: sits relaxed, half-lidded; cap man in red jacket: stands, frowns — prop: a bill falls from glasses man's hand f196-202 | MLS, eye-level, normal; whip-zoom push-in f152-166 (motion 25-30 px/f) landing on the bench, then slow push 4% to f202 | back-lit window, warm floor; VFX: motion blur on whip-zoom | continuous | v002_f00152, v002_f00165, v002_f00190, v002_f00202 |
| s05 | 6.77-10.53 / 203-315 (113 f) | same bench, window view of Western main street, 'BETS OPEN' sign top left | bettor: smirks, blinks f270-273, lifts small round gold hand mirror f297-315 and polishes it; grey-suit man: walks out, dropping bills that flutter down — prop: small round gold mirror on handle | MS->MCU, eye-level, normal; truck right + push-in f203-250 (~30% scale), hold with creep to f315 | soft daylight from window behind, rim on head; VFX: fluttering bill cards f205-245 | continuous | v002_f00203, v002_f00230, v002_f00260, v002_f00305 |
| s06 | 10.53-12.37 / 316-370 (55 f) | same bench, window behind | skeptic: turns to camera, talks, toothpick wags; bettor: holds mirror up, smug — prop: bettor holds mirror at shoulder | MS two-shot, eye-level, normal; truck left f316-330 revealing skeptic, then slow push | same; VFX: none | continuous | v002_f00316, v002_f00330, v002_f00350, v002_f00368 |
| s07 | 12.37-13.17 / 371-394 (24 f) | macro over bettor's shoulder into the mirror glass | skeptic: static — prop: the hand mirror becomes the portal | MCU->ECU->insert, eye-level, normal; fast push-in f371-385 (motion peak 47 at f374), through the mirror ring f385-394, ease-out | same; VFX: mirror ring frames a dissolve (inside image cross-fades f388-394) | fly-through | v002_f00371, v002_f00378, v002_f00386, v002_f00392 |
| s08 | 13.17-15.33 / 395-459 (65 f) | high view down a dirt main street, false-front shops, Model-T style cars, birds on a telegraph wire, green hill at the far end | townsfolk/cars: cars roll toward camera | EWS, high ~15 deg down, wide; slow push forward ~8% over 64 f, linear | bright day, sky #9ad2f7-family, painted clouds; VFX: dissolve out f456-465 | dissolve | v002_f00395, v002_f00420, v002_f00445 |
| s09 | 15.33-18.23 / 460-546 (87 f) | grassy hilltop #5db74e, wildflowers, telegraph pole, giant gilt mirror on an easel, crate, small chalkboard | accomplice: tips/places straw hat f462-500, grins eyes-closed f505-525 — prop: giant gilt mirror on easel (hero prop) | MLS, eye-level, slightly low, normal; slow push f460-527, then orbit right ~35 deg f528-546 (motion 15-17) | high sun, soft sky #9ad2f7, light haze; VFX: out-transition is a 3-4 f circular iris (telescope POV), classed as cut | cut | v002_f00462, v002_f00500, v002_f00520, v002_f00540 |
| s10 | 18.23-19.03 / 547-570 (24 f) | circular telescope POV over black matte: grandstand finish post with target sign | racehorses + jockeys: gallop left-to-right | POV WS, eye-level, tele; iris-in f547-549 from the mirror's position, slow pan right | day; black surround; VFX: iris transition (circle mask grows in 3 f, luma drops 0.66->0.25); out-transition is a 3-4 f circular iris (telescope POV), classed as cut | cut | v002_f00548, v002_f00555, v002_f00568 |
| s11 | 19.03-19.73 / 571-591 (21 f) | hilltop beside mirror, telegraph wires | accomplice: leans to mirror edge, adjusts angle — prop: hand on mirror frame | MLS, eye-level, normal; iris-out f569-572 then static creep | day; VFX: iris; out-transition is a 3-4 f circular iris (telescope POV), classed as cut | cut | v002_f00572, v002_f00580, v002_f00590 |
| s12 | 19.73-20.30 / 592-608 (17 f) | telescope POV of finish line | favorite horse: crosses finish post | POV WS, eye-level, tele; iris-in f592-595, slow pan, iris-out f607-610 | day; black surround; VFX: iris; out-transition is a 3-4 f circular iris (telescope POV), classed as cut | cut | v002_f00594, v002_f00600, v002_f00606 |
| s13 | 20.30-22.10 / 609-662 (54 f) | hilltop beside mirror | accomplice: pulls a canvas cover over the mirror f627-640, slumps sitting against easel f641-662, bored — prop: cloth draped over mirror (object interaction) | MLS, eye-level, normal; slight pull-back f640-655 | day; VFX: dissolve out f657-667 | dissolve | v002_f00612, v002_f00630, v002_f00638, v002_f00650 |
| s14 | 22.10-23.77 / 663-712 (50 f) | betting hall, barrel table, pink wall #dd9792, odds board 'RACE 5', shafts of window light | glasses man: laughs, leans forward f694-705; two regulars incl. feather-hat woman: laugh; skeptic: smirks — prop: cards/tickets on barrel | MLS, eye-level, normal; slow truck right, accelerating f705-712 | warm interior, god-ray stripes across floor; VFX: dissolve in | continuous | v002_f00668, v002_f00690, v002_f00705 |
| s15 | 23.77-27.37 / 713-820 (108 f) | window bench, sunny street beyond | skeptic: walks in f713-735, mocks, wipes own mirror gesture; bettor: holds pretzel, unbothered; eyes become wide O-eyes f806-820 — prop: pretzel in bettor's hand | MS two-shot, eye-level, normal; fast truck right f710-725 (motion ~29), then push-in 15% to f800 | back-lit window, warm interior; VFX: dissolve out f816-825 | dissolve | v002_f00720, v002_f00760, v002_f00790, v002_f00810 |
| s16 | 27.37-31.10 / 821-932 (112 f) | racetrack: red-and-white striped grandstand roof, packed crowd, green hill, track dirt #be5929 | favorite: brown horse + jockey: gallop cycle (~8 f stride), jockey waves f902-930; spectators with a sign: hold up a sign f912-930 | MLS, eye-level, normal; parallel tracking with the horse, slow yaw to 3/4 front f880-932 | bright day, hard shadow under horse; VFX: dust kick, motion blur on legs | continuous | v002_f00830, v002_f00870, v002_f00912, v002_f00925 |
| s17 | 31.10-35.00 / 933-1049 (117 f) | same track, looking back down the straight to a parking area with cars and a 'PARKING' sign, poplar trees | white horse + jockey: stands idle by fence | WS->MLS, eye-level, normal->tele; favorite exits right; camera yaws left ~120 deg f933-990, then pushes/zooms ~4x toward parking lot f990-1035, settles | day; VFX: none | dissolve | v002_f00945, v002_f00975, v002_f01000, v002_f01030 |
| s18 | 35.00-36.63 / 1050-1098 (49 f) | window bench; through the window the far hill | bettor: holds a cash bundle, squints at the flash; pose-swap from seated to standing done as a 3-frame cross-fade of two drawings f1083-1085; skeptic: squints, recoils from glare f1068-1082 — prop: cash bundle in bettor's hands | MS two-shot, eye-level, normal; slow push, small re-frame left f1083-1095 | back-light window; a bright glint/bloom from the distant hill f1063-1082; VFX: lens-flare glint, bloom, star streak f1063-1082; ghosted pose-swap f1083-1085 | continuous | v002_f01055, v002_f01070, v002_f01083, v002_f01092 |
| s19 | 36.63-38.87 / 1099-1165 (67 f) | betting hall: red wallpaper, framed horse picture, hanging bulbs, green-felt counter | bettor: walk cycle carrying cash f1099-1120, hands it over f1122-1160; clerk: receives cash, mouth open — prop: cash bundle handed across the counter | MS->MLS, eye-level, wide; follow-arc ~90 deg around the walking hero f1099-1120 (motion 18-28), settles behind him at counter | warm practical bulbs, window sun shafts on floor; VFX: none | continuous | v002_f01100, v002_f01112, v002_f01125, v002_f01150 |
| s20 | 38.87-43.17 / 1166-1294 (129 f) | cashier booth: dark red wall #831e33, felt counter #2d4e45, stacks of cash, a milk bottle, 'not responsible' sign | clerk: sweat drop; fake-cries f1199-1220; snatches bill, grins wide f1237-1284 — prop: bill held up; milk bottle on counter (match object) | MCU, eye-level, normal; arc around counter f1166-1180, then hold with 3-5% drift | dim interior, warm key from left; VFX: sweat drop, tear streams; match-dissolve f1290-1300 | dissolve | v002_f01175, v002_f01205, v002_f01245, v002_f01275 |
| s21 | 43.17-46.70 / 1295-1400 (106 f) | small-town main street finish line, checkered 'FINISH' banner, bunting, storefronts, spectators | white horse pulling a dairy wagon: trots toward camera past a crate with bottle — prop: milk crate + bottle in road (match object) | WS->MS, low ~8 deg, wide; track left with cart and push-in ~40% f1300-1400 | afternoon sun from right, dust; VFX: dust trail | dissolve | v002_f01300, v002_f01330, v002_f01360, v002_f01390 |
| s22 | 46.70-47.17 / 1401-1414 (14 f) | racetrack finish post, grandstand, hill | pack of 3 horses: gallop past post | WS, eye-level, normal; static creep | day; VFX: dissolve in | continuous | v002_f01404, v002_f01410 |
| s23 | 47.17-48.13 / 1415-1443 (29 f) | judges' booth: striped canopy, 'JUDGES' placard | judge: sits still, deadpan | WS->MS, low->eye, wide; fast crane-up/push-in f1415-1427 (motion peak 67 at f1423), ease-out to hold | day, booth interior shaded; VFX: sparkle glint f1436-1440; dissolve out f1440-1446 | dissolve | v002_f01418, v002_f01423, v002_f01430, v002_f01438 |
| s24 | 48.13-48.80 / 1444-1463 (20 f) | golden-hour flight along telegraph wires over a road into town | (no characters) | EWS, high, wide; forward fly along the wire ~10% per 20 f | golden hour/dusk: sky #536da0 with orange-lit clouds; VFX: dissolve in | cut | v002_f01446, v002_f01455, v002_f01462 |
| s25 | 48.80-51.17 / 1464-1534 (71 f) | betting hall: window frame, 'BETS OPEN' sign, chalk odds board, telegraph sounder on a desk under hanging bulb | (no characters) — prop: telegraph sounder lever clicks f1500-1510 | MS->CU->MS, eye-level, wide; fly-through window f1464-1474 (motion ~50), dolly along board, pan to desk f1474-1495, hold f1495-1515, pan right to odds board f1516-1534 | daylight window then warm interior; VFX: small spark at sounder f1503 | continuous | v002_f01466, v002_f01472, v002_f01505, v002_f01530 |
| s26 | 51.17-52.77 / 1535-1582 (48 f) | odds board, barrel table | feather-hat woman: grins, holds slate; skeptic: frowns — prop: chalk slate | MS, eye-level, normal; pan right continues and settles f1535-1550, static creep | warm interior; VFX: dissolve out f1578-1586 | dissolve | v002_f01538, v002_f01560, v002_f01575 |
| s27 | 52.77-54.03 / 1583-1620 (38 f) | sunset hilltop: violet sky #44238b to pink #f56675 horizon, tall grass, telegraph poles, covered mirror, easel | accomplice: looks through tripod telescope — prop: telescope on tripod | EWS->MCU, eye-level, normal; long push-in f1586-1620 (~6x scale), ease-in | sunset back-light, magenta sky; VFX: none | fly-through | v002_f01586, v002_f01600, v002_f01615 |
| s28 | 54.03-54.33 / 1621-1629 (9 f) | telescope lens close-up -> view inside lens | accomplice: eye at lens — prop: telescope lens is the portal | ECU->insert, eye-level, normal; push through lens f1621-1629 (motion peak 55 at f1626) | sunset; VFX: lens-ring wipe | fly-through | v002_f01621, v002_f01624, v002_f01628 |
| s29 | 54.33-55.43 / 1630-1662 (33 f) | track by the parking lot, poplars, sunset sky | white dappled horse + jockey reading a paper: trots onto track, rears f1647-1651, bursts into gallop with dust f1652-1662 | MS, eye-level, normal; track left with horse, accelerating | sunset warm, pink sky; VFX: red speed scribbles at hooves, dust burst | whip | v002_f01636, v002_f01648, v002_f01655 |
| s30 | 55.43-56.07 / 1663-1681 (19 f) | home straight at sunset, grandstand far right | horse nine: full gallop away | MLS, low ~10 deg, wide; whip-pan in f1660-1669, chase from behind-left | sunset; long shadows; VFX: motion blur on whip | whip | v002_f01666, v002_f01676 |
| s31 | 56.07-58.10 / 1682-1742 (61 f) | track in front of grandstand, rail in foreground | horse nine: overtakes the favorite f1700-1725; favorite + jockey: loses ground | MS, eye-level, normal; whip-pan in f1680-1684 then fast parallel tracking with foreground rail streaking | sunset light on a day set; VFX: red speed scribbles, rail motion blur; dissolve out f1737-1748 | dissolve | v002_f01686, v002_f01705, v002_f01720, v002_f01735 |
| s32 | 58.10-61.90 / 1743-1856 (114 f) | betting hall at dusk, purple-blue grade (wall #1a1b2f, floor #564164), board letters fill in one by one | regulars + skeptic: laugh f1764-1795, freeze, eyes widen f1837-1856; chalker on ladder: writes letters N-I-N-E f1806-1856; the bettor: calm, eyes half-lidded — prop: letters appearing on the board | WS, eye-level, wide; static creep ~3% | dusk interior grade, cool purple; VFX: board text reveal | continuous | v002_f01750, v002_f01790, v002_f01830, v002_f01850 |
| s33 | 61.90-64.07 / 1857-1921 (65 f) | same hall | regulars: shocked O-mouths; the bettor: stays calm as cash bundles stream down onto him; buried by f1895 — prop: money stacks rain onto bench and pile up | WS, eye-level, wide; static creep | same dusk grade; VFX: particle cascade of cash bundles from top f1857-1895 then settles | continuous | v002_f01858, v002_f01875, v002_f01895, v002_f01915 |

## Complex sequences, frame by frame

### 1. Hook smash and walk-off reveal — s01-s02, f0-104 (0.00-3.50 s)
- [OBS] f0-27: hero holds the raised mallet; only a 1-2 px idle wobble (motion 1.4-4.7 px/f) — a held anticipation
  of 0.9 s while the caption reads "He bet his life savings" (v002_f00000, v002_f00027 (0.90 s)).
- [OBS] f27 -> f28: mallet goes from fully raised to contact in **one frame**, no smear frame; crack lines are drawn on
  the piggy's 3D body on the contact frame (v002_f00028 (0.93 s)); motion spikes 8.5 -> 15.9.
- [OBS] f29-35: burst — shards and coins fly up/right with motion blur, hero keeps the same smug face
  (v002_f00030 (1.00 s), v002_f00033 (1.10 s)). No camera shake measured.
- [OBS] f36-75: camera begins a dolly/arc to the right along the rail (motion 13 -> 24 px/f), the hero exits frame
  left by ~f55; debris keeps landing in the foreground (v002_f00045 (1.50 s), v002_f00060 (2.00 s)).
- [OBS] f75-99: move decelerates into a slow push on a horse plodding out of dust (v002_f00080 (2.67 s)); dissolve
  f100-109 into the hall (v002_f00105 (3.50 s)).
- [INT] The joke lands because the camera itself "looks over" to the bad bet instead of cutting.

### 2. Mirror portal into the geography shot — s06-s08, f316-459 (10.53-15.33 s)
- [OBS] f316-330 truck left reveals the skeptic (v002_f00320 (10.67 s)); f330-370 two-shot holds while he asks the question.
- [OBS] f371-376: fast push between the two heads (motion 32 -> 47 px/f, peak f374); the hinged gold compact the
  hero holds stays centred (v002_f00372 (12.40 s), v002_f00376 (12.53 s)).
- [OBS] f377-388: heads slide out of frame left/right, the compact grows to ~70% of frame width; its glass already
  shows the hill/town (v002_f00384 (12.80 s), v002_f00388 (12.93 s)).
- [OBS] f388-395: the image inside the ring cross-fades to full frame while the ring scales past the edges
  (hist delta 0.24-0.30), landing on the high street view at f395 with motion back to ~5 px/f (v002_f00396 (13.20 s)).
- [OBS] f395-459: slow forward push down the street, cars approach; dissolve f456-465 to the hilltop.
- [INT] Speed ramp: ~25 f acceleration into the portal, ~8 f ease-out on the far side.

### 3. Iris POV ABAB — s09-s13, f460-662 (15.33-22.07 s)
- [OBS] f528-546 camera orbits ~35 deg around the accomplice so the mirror faces the lens (v002_f00535 (17.83 s)).
- [OBS] Iris-in f546-549: a circle appears at the mirror's screen position and scales to ~100% width in 3 frames,
  surround goes black (luma 0.66 -> 0.25) (v002_f00547 (18.23 s), v002_f00549 (18.30 s)).
- [OBS] Inside the circle a slow pan of a race passing the finish post (v002_f00555 (18.50 s)); iris-out f568-572 shrinks
  the circle back onto the mirror (v002_f00571 (19.03 s)).
- [OBS] The pattern repeats: s11 (21 f on the hill) -> s12 POV (17 f) -> s13 back. Inserts last 24 f and 17 f.
- [OBS] s13 resolves the loop with an action: the accomplice drapes a cloth over the mirror f627-640 and slumps
  down f641-650 (v002_f00630 (21.00 s), v002_f00650 (21.67 s)).

### 4. Signal -> all-in bet -> gloat — s18-s20, f1050-1294 (35.00-43.17 s)
- [OBS] f1063-1082: a glint grows on the far hill seen through the window, with bloom and a star streak, bright
  enough to tint both faces; the skeptic squints and recoils (v002_f01075 (35.83 s)).
- [OBS] f1083-1085: hero's pose change seated -> standing is a 3-frame cross-fade of two drawings (ghost visible
  on v002_f01084 (36.13 s)) — a cheap "pose pop" instead of animated in-betweens.
- [OBS] f1099-1120: camera follow-arc ~90 deg around the hero as he walks with the cash bundle from window to the
  cashier (motion 18-28 px/f); the room's red wall swings into view (v002_f01105 (36.83 s), v002_f01112 (37.07 s)).
- [OBS] f1122-1165: over-shoulder two-shot at the counter, hand-over (v002_f01125 (37.50 s)); f1166-1180 camera arcs
  around the counter end to a clerk MCU (v002_f01170 (39.00 s)).
- [OBS] f1180-1290: clerk holds MCU; expression changes on each phrase: sweat drop (f1170-1198), fake cry
  (f1199-1220), grin with bill held up (f1237-1284) (v002_f01200 (40.00 s), v002_f01260 (42.00 s)).
- [OBS] f1290-1300: match-dissolve — the milk bottle on the counter overlays a milk crate on a street
  (v002_f01296 (43.20 s)).

### 5. "How the system worked" journey — s22-s26, f1401-1582 (46.70-52.77 s)
- [OBS] f1401-1414: static wide of the finish (v002_f01406 (46.87 s)).
- [OBS] f1415-1427: crash-zoom/crane over the crowd heads into the judges' booth, motion peak 67 px/f at f1423, then
  12 -> 1 px/f by f1428 (hard ease-out) (v002_f01415, v002_f01421, v002_f01423, v002_f01426).
- [OBS] f1436-1440 sparkle glint; f1440-1446 dissolve to a golden-hour flight along telegraph wires (v002_f01446 (48.20 s)).
- [OBS] f1464: hard cut into a daylight fly-through of the hall window (motion ~50 px/f), past the "bets open" sign,
  along the odds board to a telegraph desk (v002_f01466, v002_f01472, v002_f01505).
- [OBS] f1495-1515 hold on the sounder (small spark at f1503); f1516-1535 pan right along the board; f1535 a new
  character enters right and the move settles on her (v002_f01538 (51.27 s)).
- [INT] Four locations, one apparent journey: dissolve, fly, cut-on-motion, pan — the viewer never feels a "cut".

### 6. Payoff run — s27-s31, f1583-1742 (52.77-58.07 s)
- [OBS] Sunset relight (#44238b top, #f56675 horizon) on the same hill; push from EWS (accomplice ~9% frame height,
  v002_f01595 (53.17 s)) to MCU at the telescope (v002_f01615 (53.83 s)) in 34 f.
- [OBS] f1621-1629: push through the telescope lens (motion peak 55 at f1626) — the lens image becomes the frame
  (v002_f01624 (54.13 s)).
- [OBS] f1636-1662: the white horse trots onto the track, rears (f1647-1651) with red scribble speed marks at the
  hooves, then bursts into a gallop inside a dust cloud (v002_f01650 (55.00 s)).
- [OBS] whips at f1660-1669 and f1680-1684 link a chase angle (v002_f01676 (55.87 s)) to a parallel tracking shot of the
  overtake (v002_f01700 (56.67 s)); foreground rail streaks sell speed.
