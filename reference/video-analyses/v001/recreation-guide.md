# v001: Recreation guide for ClipFact (Blender, 2D cut-out characters in painted 3D sets)

This guide is about the *kind* of visual storytelling in v001, organised by sequence type. Use original stories, characters, sets and text. Do not rebuild any v001 shot. All points are **[REC]** unless marked otherwise. The observed basis for each technique is cited.

Code paths below are in `/home/claude/mromidev/claude-animated-shorts/.claude/skills/clipfact-animation-producer/scripts/blender/`:
- `cfb_core.py`: `camera`, `bake_camera(keys, frames, creep, kicks, dof, ease)`, `light_rig`, `LIGHTS`, `point_light`, `mat_emit`, `set_atmosphere`, `enable_freestyle`.
- `cfb_env.py`: `town_street`, `interior`, `prop(...)`.
- `cfb_char.py`: `Character` (billboarded card rig with eye/mouth atlases) and `Timeline` (`idle`, `walk(run=True)`, `gesture`, `expression`, `blinks`, `lipsync`, `bake`).
- `char_draw.py`: generates the part images.

## 0. Global targets taken from v001 (craft, not content)
| Parameter | v001 value | ClipFact target |
|---|---|---|
| Shot length | mean 2.78 s, median 2.15 s | Same. Each shot should also contain 2-4 camera *beats* (one visual change per 1-1.5 s). |
| Pivot ("You see…") | ~15% of runtime (9.0 s of 61 s) | Put the explanation pivot at 12-18% and start a new shot on the concept word. |
| Noun → picture lag | ≤0.5 s | Storyboard every concrete noun in the narration as a prop or insert. |
| Transitions | 16 cuts, 3 dissolves, 1 flash, 1 dust wipe | Mostly cuts, plus one motivated "big" transition per act. |
| Light | spotlight hook → warm practicals → emissive payoff | Plan a lighting arc. Make the payoff object the brightest emitter. |

`LIGHTS` has no underground or cave preset. Add a `"mine"`-style preset: very low `world_str` (~0.1), no sun, and warm `point_light`s at 2700-3200 K equivalent (#ffb066). The hook-to-payoff contrast depends on that darkness. Basis: background ≈ #241209 at v001_f00000.

## 1. Spotlit hook with a push-into-prop / snap-back (basis: s01, v001_f00000-00059)
- **Set:** one dark corridor or room, one `SPOT` light straight down (cone 25-30°, blend 0.3). Use volumetric scatter or a cone card with additive dust motes. Keep everything else under ~10% luma.
- **Character:** `Timeline.gesture` for the prop handling. Swap `expression(eyes="squint")` for a 4-frame wink before the action.
- **Camera:** in `bake_camera`, use keys like f0 FS → f30 ECU on the prop (ease-in), f43 hold, f57 MS (ease-out burst). Move 3× in scale within 12 f, then return within 8 f. Put a `kick` on the action frame.
- **Out:** a 2-frame emissive flash (`mat_emit` card, strength 20→0) on the last two frames, then hard cut.

## 2. Follow-the-object shot ending in impact + reaction pan (basis: s02, s18)
- Parent the camera to an empty that follows the flying object's path at object height, offset ~1.5 m behind. Keep the motion linear (no easing) to sell speed.
- Give the object `mat_emit` plus a point light so it paints the floor as it passes. This is the cheapest "VFX" in the toolkit.
- **Impact:** 10-15 frames of particle burst (sparks + dust sprites), a `kick` shake, then a decal or "scar" left on the wall.
- **Reaction:** pan or pull 15-20 f (smoother ease) to the watching character, then hold 2 s. Reuse the impact as a reaction gag later (second hit, `expression(eyes="wide")`).
- **Whip variant (s18):** rotate the camera 60-90° in 4 f with motion blur on (shutter 0.5-1.0), then pick up the tracked object.

## 3. Low-angle push-in to name the concept (basis: s03 v001_f00276-00320, s17)
- Put the camera at knee height, ~10° up, with leading lines (rails, road, corridor) converging behind the character. Push in 25-60% over the shot, ease-in-out.
- Use a static performance (`idle` + `lipsync`) so the camera move carries the energy.

## 4. Ground-level gag + rising dolly into a two-shot and prop reveal (basis: s04, v001_f00321-00482)
- Start with the camera 0.2-0.4 m above textured ground so the foreground occupies ~45% of the frame, with action mid-ground.
- After the gag, boom up and dolly forward 30-40 f (smoother) to chest height. The second character walks in from the frame edge (`walk`) holding an original prop card (newspaper, letter, phone) angled to camera.
- Build the set with `cfb_env.town_street(far_only=True)` or custom blocks plus `set_atmosphere` for depth.

## 5. Crane-onto-insert for stakes (basis: s05, v001_f00515-00565)
- From a character MS, crane down and push past the characters onto a tabletop prop in ~25 f, ease-out. End top-down ~45°, then hold 1 s on the insert.
- Use a key from directly above for a specular sweep on metal props.
- **Out:** dissolve (6-8 f) into the next location.

## 6. Arrival tracking shot (basis: s06)
- Hold a static wide while the vehicle or character enters (1.5 s). Then track alongside and push in to MS 15 f before the character's line.
- `LIGHTS["day"]` fits as is. Add a sky backdrop with distant peaks or trees as cards for parallax.

## 7. Slapstick entrance + pull-back reveal (basis: s07, v001_f00644-00735)
- Low camera at the doorway, character in MS. Bonk on a beam: 3-4 frames of hat squash, impact stars (`mat_emit` star cards scaled 0→1→0 over 6 f), stagger.
- Pull back and boom up 50 f to reveal the group entering. Order entrances one by one, 6-10 f apart.

## 8. Process → insert → macro via a round-prop fly-through (basis: s09-s12, v001_f00824-01039)
- Sequence: high-angle MS of the tool use, then a top-down insert with swirling particles, then the character raises a ring-shaped prop (lens, porthole, ring, pipe).
- Animate the camera along the ring's axis with ease-in so the ring passes the frame edges in ~4 f.
- Inside, switch to a macro set: 85-100 mm equivalent, DOF f/1.4-2 via the `dof` argument of `bake_camera`, a slow linear lateral slide, warm bokeh background.
- Dissolve 6 f to a texture macro (rock, fabric, paper) with a 4-frame sparkle star to mark the evidence. Dissolve back to the character.

## 9. Lateral truck instead of a reaction cut (basis: s14, v001_f01205-01228)
- In a dialogue beat, truck sideways ~1 frame-width in 20 f (smoother) from the speaker to the listeners. Keep the speaker's card in the foreground at the frame edge for parallax.
- This works well with billboarded cards because the lateral move keeps them face-on.

## 10. Locked-off group gag with fast exit (basis: s15) and run-past (basis: s16, s20)
- Locked camera, all characters in frame, props exchanged (`gesture`). Exit with `walk(run=True)` toward and past the lens.
- When a card passes within ~0.5 m of the lens, it becomes a natural body-wipe cut point (v001_f01639).
- Use a dutch tilt of ~10° (`roll` in a camera key) on the getaway.

## 11. Explosion → dust wipe → reveal payoff (basis: s21-s22, v001_f01642-01831)
- Locked wide, a fireball (emissive volume or flipbook sprite, 10 f), a `kick` shake, then a dust cloud of large soft volumetric or sprite planes animated toward the camera.
- Fully cover the lens for ≥4 f (flat colour ~#b98452) and switch scenes underneath. The change is invisible because the frame is opaque.
- **Payoff set:** almost no fill light. The hero object (vein, treasure, discovery) is `mat_emit` and is the key light for the character. Clear the dust over 15-20 f.
- Camera: push to MS on the key line, then pull back and tilt down to reveal a final informational graphic drawn in-world (chalk mark, label, sign) for the punchline. End on a ≥1 s hold.

## 12. Character design notes (apply to ClipFact's own designs)
- Give each character one dominant silhouette accessory (hat type) plus one torso colour block, so a 0.5 s glance identifies them.
- The eye atlas carries most of the acting. v001's states map to `EYES`: `open`, `squint` (smug), `wide` (shock, shown as perfect circles), `happy` (laugh).
- Give the payoff character a state change (soot or grey tint) to show what happened to them without words. Use a material tint on the card.

## Open questions / low-confidence findings
- Volumetric dust and spot cones are expensive in Cycles CPU. An additive card cone may be close enough at phone size. Test both.
- `cfb_env` has no underground kit yet. A tunnel kit (timber sets, rails, lamp hooks) would cover 60% of the shots in this style.
