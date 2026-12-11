# v001 How Mine Salting Worked: overview

> Private style study of a third-party Short (`class: third_party_copyrighted`). ClipFact copies the craft only: pacing, camera grammar and lighting logic. It does not copy the story, characters, compositions, signage or text.
> Labels: **[OBS]** observed in frames, **[INT]** interpretation, **[REC]** recreation suggestion.

## Metadata (sources/source-metadata/v001.json)
| Field | Value |
|---|---|
| ID / title | v001 / How Mine Salting Worked |
| Duration | 61.12 s (1832 frames) |
| Resolution / fps | 360×640 (9:16 analysis copy) / 30 |
| Codec | h264 + AAC 48 kHz stereo, −14.0 LUFS integrated |
| Size / sha256 | 5,322,840 B / acc5e1e4…adf2 |
| Usage | Private style study only |

## Narration transcript (read from the burned-in captions, shot IDs inline)
[s01] He loaded the shotgun with gold and fired it [s02] into the walls of the mine. His buddy just watches the gold vanish into the rock. So we're shooting gold into a gold mine? You see, [s03] it's called salting. He's [s04] dug this mine for ten years and found nothing but rock. And tomorrow, a rich guy is coming to buy it. [s05] So he spent his last hundred bucks on gold dust instead. Next [s06] morning, the rich guy rolls up in a white suit and [s07] bangs his head on the first beam. But he's brought an expert. And [s08] the expert isn't stupid. He smashes a chunk of wall, [s09] swirls it in a pan and [s10] gold flakes spin to the bottom. But under his [s11] magnifying glass, every flake is flat. Somebody [s12] shot this gold [s13] into the wall, but [s14] the rich guy just laughs. Why would anyone shoot gold into a wall? That's insane. And his buddy nods. Completely insane. So [s15] the rich guy pays up. And while those two "bottles" (very likely spoken "bolt with"), [s16] the money, [s17] he stays behind and pulls a stick of dynamite out of his suit. He's "never mind" (very likely "never mined") a day in his life, [s18] so he just lights it, tosses it down the tunnel [s19] like a firecracker [s20] and runs. [s21] When the dust clears, [s22] there's a vein of real gold as thick as your arm. Ten feet past where the last guy gave up.

- [OBS] Captions show 1-3 words at a time, white with a dark outline, at ~70% of frame height (e.g. v001_f00135).
- [INT] Two caption words look like auto-transcription errors ("bottles" at v001_f01356, "never mind" at v001_f01480).
- [OBS] About 170 words in 61 s, roughly 2.8 words/s.

## Structure
| Beat | Time | Shots | What happens |
|---|---|---|---|
| Hook | 0.0-6.4 s | s01-s02 | Absurd action with no context: a man shoots gold into his own mine wall while his buddy watches (v001_f00052, v001_f00095). |
| Question / 'You see' pivot | 6.4-9.4 s | s02 end-s03 | The buddy voices the audience's question at v001_f00200-00269. "You see," lands at 9.0 s (v001_f00270) and the named concept ("salting") follows on a fresh shot at 9.2 s (v001_f00276). The pivot comes early, at ~15% of runtime. |
| Setting / stakes | 10.7-21.5 s | s04-s06 | Ten fruitless years, buyer arriving tomorrow, last $100 spent on gold dust, buyer arrives. |
| Escalation | 21.5-45.3 s | s07-s15 | Bonk gag, expert tests, magnifier proves the flakes are flat (fraud exposed, v001_f00990). Buyer laughs it off and pays. |
| Twist / payoff | 45.3-61.1 s | s16-s22 | Sellers flee, buyer blasts the tunnel, finds a real vein 10 ft past where the seller stopped (v001_f01805). Ends on an ironic hold. |

## Locations
1. Spotlit dark tunnel (s01). The overhead cone is stagey, not realistic.
2. Warm sandstone gallery with crate table (s02).
3. Long rail tunnel with hanging lamps (s03, s18, s19, s20).
4. Exterior desert camp, cliff, rails, shacks (s04).
5. Assay/bank interior with counter (s05).
6. Mountain road with snow peaks and pines (s06).
7. Mine-entrance facade with sign (s07, s16) and cliff-face adit (s21).
8. Rough-rock gallery (s08, s13).
9. Plank-lined room with barrel and pan (s09-s11), plank office (s14, s15, s17).
10. Macro worlds: blade and rock face (s11-s12).
11. Glowing vein chamber (s22).

## Characters
All share one design system [OBS]: a round white head with thick dark outline, dot/line eyes swapped per expression, stick limbs, a simple torso shape, and one strong hat silhouette for instant ID.
- **Cowboy seller:** brown campaign hat with badge, red striped vest (v001_f00300).
- **Buddy:** yellow beanie, teal sweater. Wide-circle eyes for shock (v001_f00238).
- **Rich buyer:** tall white top hat, moustache, white suit, red rose (v001_f01100). Turns grey after the blast (v001_f01760).
- **Expert:** bowler hat, round glasses, maroon suit (v001_f00740).
- **Clerk** (green visor, v001_f00500) and **car companions** (v001_f00600) are background only.

## Pacing statistics (verified list)
- Shots: **22** (automatic detection: 31).
- Mean shot length: **2.78 s**. Median: **2.15 s**. Shortest: **0.67 s** (s19, 20 f). Longest: **7.50 s** (s14, 225 f).
- [OBS] Many "shots" contain 3-6 camera beats (see `beats` in shots.json). Counting beats, the visual change rate is roughly one every 1.0-1.5 s.
- Transitions:
  - 16 hard cuts
  - 3 dissolves (f566-572, f1003-1010, f1037-1042)
  - 1 muzzle-flash cut (f58-60)
  - 1 dust fly-through wipe (f1660-1676)
  - 1 body wipe inside s20 (f1639-1640)

## What makes this video work visually
1. **Long takes that behave like edits.** [OBS] One camera move covers several "cuts' worth" of framing: push into a prop, snap back, follow a projectile, crane onto an insert (s01, s02, s05, s18). [INT] This keeps energy high without visual resets.
2. **Every narrated noun gets a picture.** [OBS] Shells, wall, newspaper, $100 + gold dust plate, pan, flakes, magnifier, dynamite and vein each appear on screen within ~0.5 s of the word (e.g. "dust" v001_f00540, "magnifying glass" v001_f00950).
3. **Light is the storyteller.** [OBS] A spotlight cone isolates the hook. Warm practical pools (#b6773d walls) hold the middle. The finale is lit by the gold vein itself (#daae3e), the brightest, warmest thing in the film (v001_f01760).
4. **Scale-changing transitions.** [OBS] The magnifier fly-through and dust wipe hide location changes inside a round shape or an opaque cloud (v001_f00959, v001_f01672). [INT] These make the cuts feel motivated.
5. **Flat expressive characters versus rich 3D sets.** [OBS] Faces change with simple eye/mouth swaps (wink v001_f00052, shock v001_f00238, laugh v001_f01100) and read instantly against detailed, textured, depth-of-field environments.

## Open questions / low-confidence findings
- Source software is unknown. [INT] The sets look like 3D environments with 2D character cards, but there is no evidence of the tool.
- Caption errors ("bottles", "never mind") were inferred from context only. There was no audio transcription.
- Hex colours are box-averaged samples from compressed 360p frames (±10 per channel).
