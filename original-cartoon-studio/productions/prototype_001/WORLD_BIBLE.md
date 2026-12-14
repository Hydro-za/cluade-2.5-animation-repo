# World Bible: Original Cartoon Studio (prototype_001)

## Global visual identity
Believable, art-directed 3D town with a clear cartoon identity: real proportions, real
construction details (recessed windows, sills, cornices, kerbs), soft stylized PBR materials
from one warm palette, cinematic key/fill/rim lighting. Characters are the stylized element:
round heads on human bodies.

## Character system (cartoon_studio/characters)
- Head design: a smooth sphere, radius 0.165 m (diameter 0.33 m), skin-coloured, no ears or
  nose. The studio's signature is a big round "stick-figure" head on a real body.
- Body proportions: 1.86 m to the top of the head, about 5.6 heads tall; shoulders 0.46 m;
  real limb lengths (upper arm 0.29, forearm 0.255, thigh 0.43, shin 0.41 m).
- Face and mouth: glossy dark oval eyes with a painted catch-light that slide over the sphere
  to look around; short rounded brows; a mouth that is ALWAYS visible. At rest it is a soft
  line; it opens to a dark interior with upper teeth and a tongue. Shape keys: open, wide,
  narrow, smile, frown, o.
- Rig: root, pelvis, spine, chest, neck, head; clavicles; FK arms with IK targets and elbow
  poles, used for all gestures and contact; 2-segment fingers and thumb; IK legs with knee
  poles and planted feet; face controls as rig properties (mouth_*, smile, frown, blink_L/R,
  brow_raise_L/R, brow_angry, look_x/y).
- Skin variants: per-character hex colour, soft subsurface (skin()).
- Hair library: crop, curly, bun, long, bald.
- Clothing library: tops tshirt / longsleeve / hoodie / collared; bottoms trousers / jeans /
  shorts with belt; sneakers or shoes with sole, toe cap and laces; accessories glasses, watch.
- Expression library: neutral, happy, curious, surprised, shocked, worried, angry, sad,
  determined, skeptical.

## Environment (street_corner)
- Architecture: 3-5 storey early-1900s town blocks. Brick or stucco walls 0.35 m thick,
  windows recessed 0.17 m, stone sills and lintels, string course, dentil cornice, parapet.
  Ground floors: a bakery shopfront (pilasters, fascia sign, stallriser panels, recessed door,
  striped awning, lit interior) or a residential door and windows.
- Road/sidewalk scale: sidewalks 3.4 m wide, 0.15 m kerb; Maple Ave 8 m wide, Harbor St 7.5 m.
- Set dressing density: purposeful only. Lamps, a corner sign, a hydrant, a bin, a bench,
  planters, a cafe set, trees, drains and manholes, and the story props.
- Foreground/midground/background: kerb and street furniture / sidewalk action / shopfront,
  with the side street and roofline opening for depth.

## Materials
- Palette: cream, sand, terracotta, brick, sage, teal, mustard, slate, navy, charcoal.
- Roughness: cloth 0.8, stucco 0.88, brick 0.85, paint 0.4-0.55, metal 0.3-0.5, glass 0.02-0.04.
- Surface detail: subtle large-scale tone variation; fine bump only where the camera can
  resolve it (weave, mortar, slab joints, asphalt aggregate).
- Edge treatment: bevel modifiers on all architecture and furniture so edges catch light.

## Lighting (cartoon_studio/environments/lighting.py)
- Key: a sun aimed relative to the camera (3/4 from camera-left by default), so faces are
  modelled the same way in every shot.
- Fill: physical sky with no sun disc, plus a large soft card opposite the key.
- Rim: an area light behind the subject, opposite the camera.
- Practicals: the shop interior and pendants, wall sconces, and lit lamps at night.
- Ambient: sky only.
- Mood presets: golden_hour_exterior, overcast_day_exterior, night_street.

## Camera (cartoon_studio/camera/vertical.py)
- 9:16 safe areas: x 8-92%, nothing essential above 6% from the top, captions in the
  70-86% band. Faces must stay above it, and every build checks this automatically.
- Lens conventions: vertical sensor 36 mm. Establishing 18, wide 24, medium-wide 32, medium 40,
  medium close 50, close-up 65, ECU/insert 85.
- Shot size conventions: the shot size sets how many metres of the subject the frame covers.
  The eye line sits 36% from the top. The default view is 3/4, 25 degrees off the facing direction.
- Movement rules: motivated and eased in and out. Slow push-ins for discovery, push-in for
  emphasis, pull-out for consequence, orbits for reactions, no handheld shake.
- Depth of field: the subject is always sharp. f/8-11 wide, f/4 medium, f/2.8 close.

## Continuity
The bakery is screen-right of the door in shot_001. The friend stands east (screen-right) of
the hero in two-shots. The box is on the sidewalk toward the corner.
