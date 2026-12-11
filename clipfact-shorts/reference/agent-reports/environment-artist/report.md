# Environment artist report: 3D sets in v001-v005

Method: one montage frame per shot (3 per shot over 40 frames) for all 142 detected shots, then 40 full frames at 360x640,
2x crops for edge/outline checks, 4 per-shot sheets for in-shot set changes, colour medians from 25 patches and
`metadata/frames/*.csv`. All frame numbers are 0-based at 30 fps. Montages and crops were made in /tmp and not committed.

## Summary
- **[OBS]** There are 6-9 distinct story sets per video (including 1-4 macro "insert" sets). Every video has one **home set** that it returns to 3-6 times: the timbered mine (v001), the betting hall (v002), the canyon railway (v003), the store and security office (v004), the roadside oak tree (v005).
- **[OBS] The five videos do NOT share one environment render style.** This corrects the STYLE_BIBLE claim of "thin black ink outlines on 3D geometry" everywhere:
  - **Ink-toon look (v002, v004):** dark edge lines on the 3D furniture, with flat painted fields. Examples: the table edges at v002_f00000 (0.00 s) and the desk/security plate at v004_f01646 (54.87 s).
  - **Painted, no ink (v001, v003):** soft PBR-like shading, baked-looking AO and noise textures, and no lines on the geometry. Examples: the counter at v001_f00507 (16.90 s) and the rock at v001_f00298 (9.93 s). v003 adds hyper-saturated hand-painted strata, as at v003_f00029 (0.97 s).
  - **Near-photoreal game-engine look (v005):** leafy trees, asphalt, cars and rain, with no ink (v005_f00069, v005_f01399). It has the lowest median saturation: 0.276, against 0.40-0.56 for the other four.
- **[OBS]** The one constant is the characters. They are always flat 2D with black outlines, they cast soft ground shadows, and they are lit to match the set (v001_f00863, v004_f01897).
- **[INT]** The craft that transfers is set *logic*: a home set, a literal set for every sentence, signage that carries the joke, light pools, and an atmosphere event at the climax. Which surface style to use is a per-video choice.

## Location catalogue
| video | location | frames | notes |
|---|---|---|---|
| v001 | Mine tunnel (rails, rock tube, hanging lanterns) | 0-24, 50-57, 276-320, 736-823, 948-1007, 1536-1590, 1613-1639 | home corridor, warm #7b421f rock |
| v001 | Rock side-chamber with table, coffee pot | 58-275 | spotlit table, insert dolly into rock 75-94 |
| v001 | Desert mining camp exterior (cliff, ore cart "ELLIE", flag shack) | 321-482 | sky only at top 10 % |
| v001 | Assay office (tin ceiling, plank floor, counter, stove, price board) | 483-569 | 532-569 macro on counter |
| v001 | Mountain road (pines, snow peaks, vintage car) | 570-643 | only cool palette in v001 |
| v001 | "SURE THING MINE" portal facade with bunting | 644-735, 1360-1386, 1640-1670 | signage carries the con |
| v001 | Timbered mine room (plank walls, barrel, calendar, lanterns) | 824-903, 1070-1359, 1387-1535 | home set |
| v001 | Macro inserts: rifle, gold pan, ore pile, dynamite | 25-49, 904-947, 1008-1069, 1591-1612 | set = one surface + prop |
| v001 | Blast dust-out → gold-vein wall | 1671-1831 | dust fills frame 1671-1690 |
| v002 | Track rail with auction table | 0-104 | painterly sky #4685f6 |
| v002 | Betting hall (odds board, window, bench) | 105-400, 663-821, 1054-1116, 1538-1582, 1741-1921 | home set; window opens to street |
| v002 | Town main street (seen through window, push-in) | ~395-445 | one shot crosses two sets |
| v002 | Hilltop meadow, gilt mirror on easel, telegraph pole | 462-546, 570-591, 607-662, 1583-1664 | day, then pink dusk |
| v002 | Telescope vignette of grandstand | 547-569, 592-606 | circular mask |
| v002 | Grandstand "HILLSIDE DOWNS" + red dirt track | 822-1053, 1401-1420, 1611-1740 | crowd as repeated sprites |
| v002 | Red-wall bookie counter | 1117-1296 | cash stacks, milk bottle |
| v002 | Finish-line street with milk cart | 1297-1400 | densest exterior |
| v002 | Judge's booth; empty dusk street; telegraph room | 1421-1441, 1442-1463, 1464-1526 | short bridges |
| v003 | Canyon cut railway (crimson strata, rails) | 0-109, 409-650, 1099-1437, 1637-1782 | home set #691a32 walls |
| v003 | Gap / trestle over blue water + crane | 110-271, 650-788 | water #2239a0 |
| v003 | Desert flats track | 272-309 | |
| v003 | Poster hall; speed-line bench | 310-352, 353-408 | abstract BG |
| v003 | Parlor car exterior and interior | 789-872 | red velvet, bulb lamps |
| v003 | Coach crossing canyon bridge | 856-938 | |
| v003 | Grand station (glass vault, checker floor) | 873-1084 | densest interior |
| v003 | Calendar/thermometer wall | 1085-1098 | fact-carrier |
| v003 | Long track to horizon, umbrella chair; hot-rail macros | 1438-1636 | violet ground |
| v003 | Sunset bridge, train with smoke column; explosion | 1783-1954 | climax atmosphere |
| v004 | Security office (green wall, desk lamp, phone) | 0-155, 412-511, 1449-1538 | home set A |
| v004 | Scratchcard / number macros | 100-199, 331-411, 512-568, 956-1278 | graphic inserts |
| v004 | Store exterior at night (number-window) | 200-230 | |
| v004 | Convenience store (fluorescent grid, shelves, lottery till) | 231-330, 681-894, 1754-1897 | home set B, cool grey #a09599 floor |
| v004 | Printing factory | 569-680 | yellow/teal machine kit |
| v004 | Apartment carpeted with cards (night blue) | 860-955, 1279-1348 | prop-array joke |
| v004 | State road map | 1349-1448 | 2D insert |
| v004 | Lottery HQ desk (white/blue, window) | 1539-1753 | |
| v005 | Roadside oak tree, fields, fence | 0-109, 283-336, 366-515, 815-974, 1206-1305 | home set |
| v005 | Straight road aerial over fields | 110-282 | crop-stripe fields |
| v005 | Sheriff office sign; town main street (brick, smoke stack) | 658-686, 687-814 | |
| v005 | Tornado eye, god rays | 975-1068 | |
| v005 | Garage (wrecked cruiser on stands) | 1069-1121 | |
| v005 | Road chase (day) | 1122-1205 | |
| v005 | Car interior POV, night storm road | 1306-1551, 1638-1782 | rain + headlights |
| v005 | Cruiser cab close | 1552-1637 | |

**[OBS] Counts.** These are the distinct story sets, plus macro/graphic inserts: v001 7+4, v002 9+1, v003 10+1, v004 6+2, v005 8+0.

## Architecture & shape language
- **[OBS]** Buildings are period kit-bash boxes with false fronts: brick and painted-clapboard shopfronts with awnings and painted signs (v002_f01348, 44.93 s; v005_f00709, 23.63 s). Roofs are rarely shown, because the 9:16 frame crops at the cornice.
- **[OBS]** Interiors are 3-wall boxes framed from the open side. Ceilings show only when they help (tin tiles at v001_f00507; fluorescent grid at v004_f00296, 9.87 s; glass vault at v003_f01011, 33.70 s).
- **[OBS]** Natural forms are rounded and big: mine tubes, canyon walls with horizontal strata (v003_f00409), lollipop and cypress trees on dome hills (v002_f01637, 54.57 s).
- **[INT]** Vertical sets dominate: tunnels, canyon walls, shop shelves and tree trunks fill the sides of the 9:16 frame, so the depth line runs down the centre.

## Set dressing & prop density
- **[OBS]** Medium shots average about 6-10 props per frame.
  - v001_f01214 (40.47 s): barrel, two lanterns, crate, calendar, hanging lamp, rail. About 7.
  - v002_f01348: cart, crate with bottle, banner, bunting, about 15 crowd figures, signage. About 10 plus the crowd.
  - v005_f00406 (13.53 s): sign, tree, ladder, post. About 4. This is the sparsest video.
- **[OBS]** Repeated-array fields give the counts their impact: about 400 cards tiling the floor at v004_f01313 (43.77 s), product shelves at v004_f00296, grandstand crowd sprites at v002_f00558.
- **[OBS]** Floors carry small litter that reads as texture, not as objects: betting slips at v002_f00162 (5.40 s), pebbles and ballast at v003_f00029.
- **[INT]** Clutter sits at the frame edges and behind the waist line. The area behind the head is kept a single tone so the white face reads (v001_f00863).

## Depth & layering
- **[OBS]** There are 3 layers in most shots: a frame-edge foreground object (rail, counter edge, wheel, tree trunk), the character in the midground, and a background that is lit or blurred.
- **[OBS]** One-point perspective on a strong vanishing line is common: rails (v003_f01477, 49.23 s), roads (v005_f00196, 6.53 s), and the tunnel (v001_f00298).
- **[OBS]** Background DOF is visible in close-ups (v002_f01053; v001_f00012).
- **[OBS]** Foreground blur shows on near props (v001_f00606 car).
- **[REC]** Build every kit with a named FG slot, a character mark and a BG "vista" card.

## Texture & surface style
- **[OBS]** v001: noisy, sculpted-looking rock with dark crevices, and wood grain on planks (#8d511d).
- **[OBS]** v003: posterised, hand-painted strata in crimson, orange and violet, and violet ballast (#3f2837).
- **[OBS]** v002/v004: flat colour fields with painted board gaps and dark edge ink.
- **[OBS]** v005: photographic-scale detail (bark, grass blades, road markings) at low saturation.
- **[INT]** None of the sets use photo-textured buildings in the uncanny sense. Detail is always kept below the character's contrast.

## Sky & atmosphere
- **[OBS]** Skies:
  - v002 paints 3-tone stylised cumulus on #4685f6. At dusk (v002_f01458, 48.60 s) the clouds turn golden on #5a6ca4.
  - v002_f01596 uses a pink-violet sunset gradient.
  - v005 uses soft realistic clouds (sky #bbc0d5).
  - Interiors show no sky; light comes from practical lamps.
- **[OBS]** Atmosphere is saved for story peaks:
  - dust filling the frame (v001_f01671-01690)
  - the gold-vein glow with motes (v001_f01761)
  - smoke columns (v005_f00709; v003_f01836, 61.20 s)
  - god rays through the tornado eye (v005_f00975-01068)
  - rain, fog and headlights (v005_f01399, 46.63 s)
  - lamp cones on the floor (v001_f00012)

## Scale relationships
- **[OBS]** Characters are oversized compared with the furniture. At v004_f01897 a figure stands about 2.5x the counter height; at v001_f00863 the barrel reaches about knee to thigh.
- **[OBS]** In wide shots a character drops to 1/8-1/12 of frame height and the set takes over (v004_f00864; v003_f00242).
- **[INT]** Set scale is cheated so that the head reaches counter, shelf or window height. Doors and portals are about 1.2x the character height (v001_f00689, 22.97 s).

## Environmental storytelling
- **[OBS]** Signage states the joke or the fact:
  - "SURE THING MINE" (v001_f00689)
  - "MILLIONAIRE DUE TO MORROW" newspaper (v001_f00482)
  - odds board "MILK RUN 100-1" (v002_f00162)
  - "DAYS SINCE LAST CRASH 7 → 0" (v005_f00291, f00351)
  - "HIT THIS TREE" marquee arrow (v005_f00406)
  - "FIRST LINE IN GETS IT ALL" (v003_f00341)
  - "DESK STUFF" box (v004_f01646)
- **[OBS]** Sets change state to tell time. The oak tree goes from intact to broken to stump (v005_f00069 → f01206). The card floor grows over time (v004_f00864 → f01313). The meadow moves from day to dusk (v002_f00461 → f01611).
- **[REC]** Every kit needs a `hero_sign(text)` slot and a `state` parameter (intact/damaged/aftermath).

## Recreation in Blender (cfb_env.py changes) and where Three.js suits
Current state: 2 kits (`town_street`, `interior`). Every box gets inverted-hull ink by default (`C.box(..., ink=True)`). There are 14 primitive props, signs are blank (`sign_board`), and atmosphere is distance fog only.

1. **[REC] Make ink a kit style switch.** Add `style="ink_toon"|"painted"|"soft_real"`. `painted` turns off `add_ink` and raises AO/bevel. `soft_real` sets saturation to about 0.6x. Evidence: v001 and v005 have no ink.
2. **[REC] Add new kits**, each returning marks plus FG/BG slots:
   - `mine_tunnel`: curve-swept rock tube, timber sets every 2-3 m, rails, lantern lights.
   - `canyon_cut`: displaced walls with a banded strata ramp.
   - `rail_track`: instanced sleepers, rails and ballast, endless along X.
   - `country_road`: asphalt with dashed and double-yellow lines, verge grass, fence, striped fields.
   - `shop_interior`: fluorescent grid, shelf arrays.
   - `office`, `grandstand_track`, `vehicle_pov` (a dashboard rig parented to the camera).
3. **[REC] Rock material.** Replace box walls with subdivided meshes plus Voronoi/noise displacement, with crevice darkening from a pointiness or AO node (v001_f00298).
4. **[REC] Text signage.** Add `sign(text, style)` using a font object or texture on the board, plus a marquee-bulb variant with emissive bulbs and an arrow.
5. **[REC] Array dressing.** Use geometry-nodes or instanced `scatter(kind, area, count, jitter)` for cards, products, crowd billboards, litter and ballast. Raise prop density to 6-10 per MS frustum, using a camera-aware placement pass that leaves a clear zone behind the head.
6. **[REC] Foliage.** The 4-icosphere tree is too blobby for v005 and too plain for v002. Add a leaf-clump tree (about 30 small ico clusters with alpha leaf cards), a cypress, verge grass via hair particles, and a field-stripe material.
7. **[REC] Atmosphere module.** Add `dust_burst(t0, dur)` (volume cube with animated density plus particle motes), `smoke_column`, `rain(intensity)`, `god_rays` (volumetric spot or sun with gobo), and `light_pool(mark)` (spot cone on the floor). Fog alone covers none of the climax beats.
8. **[REC] Sky.** Add layered cloud cards (3 tones), a sunset gradient preset (pink to violet), and a dusk preset with golden cloud rims.
9. **[REC] Palettes.** Add saturated families per set (mine ochre, canyon crimson/violet, store cool grey, night-apartment blue #0d156b). Today `storybook` is the only palette.
10. **[REC] State variants and camera marks.** Add `state=` and camera marks (`rail_low`, `window_portal`, `aerial_road`).

**Three.js:** use it for fast layout previews and for endless-scroll sets (track, road, tunnel) where instancing and a live camera help blocking. Also use it for flat graphic inserts (maps, number boards, scratchcards: v004_f01349-01448). Final renders of volumetric or DOF-heavy sets (dust, tornado, rain) stay in Blender.

## Rejection criteria for environments
Reject an environment if any of these hold:
1. Ink style is mixed inside one video: some sets inked, others not.
2. There are fewer than 3 depth layers in a medium shot, or no vanishing line in a travel shot.
3. Clutter or a high-contrast pattern sits behind the character's head.
4. A medium shot has fewer than 4 props, or a "count" joke shows a field with fewer than about 100 items.
5. Signage is blank or unreadable at phone size (text under about 4 % of frame width).
6. The set saturation or luma takes over from the character: the face is not the brightest large shape.
7. A sky is empty with no clouds, hills or roofline. An exterior has no horizon detail.
8. A climax beat has no atmosphere event.
9. Characters float, with no contact shadow on the set floor.
10. A home set is not reused, so a new set is built for every line.

## Open questions / low-confidence findings
- The style split is based on 5 videos. The 20 earlier videos may mostly be ink-toon; the owner should choose a default.
- Scale ratios are eyeballed from single frames (±20 %).
- Shot boundaries come from automatic detection. Some location ranges inside long shots (v002 162-461, v003 409-722) are approximate to about ±15 frames.
- Whether v005's look is a different pipeline or only a different grade is not decidable from frames ([INT] only).
