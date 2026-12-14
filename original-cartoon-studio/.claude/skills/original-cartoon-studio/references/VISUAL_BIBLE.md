# Visual Bible — Original Cartoon Studio

## Overall look

The target is **realistic-looking, high-quality 3D with a clear cartoon identity**. The world should feel believable and dimensional, like a carefully art-directed animated film, while remaining unmistakably stylized.

Avoid:
- Flat 2D-looking environments.
- Toy-like, overly simple geometry.
- Photorealism that clashes with the characters.
- Default Blender primitives or unedited asset-store scenes.
- Generic AI-looking compositions, random details and incoherent materials.
- Empty backgrounds or scenes with no depth.

## 1. Character identity

### Fixed design language
- Round, simple, stickman-inspired head shape.
- Human-proportioned 3D body: torso, shoulders, arms, elbows, wrists, hands, hips, legs, knees and feet.
- Realistic-looking clothing construction, folds, seams, layers and footwear.
- Simple, readable eyes and facial design.
- A visible mouth is mandatory on every character, in every shot where the face is visible.
- Facial expressions must be actively animated and match the emotion, line delivery and body language. Never leave a character blank-faced during expressive dialogue or reactions.
- Keep proportions and modelling style consistent across the cast.

### Variations
Characters share one master design language and, where technically practical, a common base mesh and rig. Differentiate characters through:
- Skin tone.
- Hair style, shape and colour.
- Clothing type, fit, colour and pattern.
- Shoes.
- Accessories.
- Eyebrow shape and expression posing, without breaking the common identity.

### Rig and facial animation
Build a reusable rig with body controls and facial controls. At minimum plan for:
- Root, pelvis, spine, chest, neck and head.
- Shoulder, upper arm, forearm, hand and finger controls.
- Thigh, shin, foot and toe controls.
- IK/FK or practical IK controls for hands and feet.
- Eye direction/blinks.
- Brows or equivalent expressive controls.
- Mouth shapes for rest, open, wide, narrow, smile, frown, surprise and speech.
- Optional visemes or mouth-shape timing for dialogue.

Mouth visibility is not enough: animate mouth shape during speech and emotional changes. Avoid a permanently fixed smile. Expressions should transition naturally rather than pop randomly.

### Character acting
Use readable poses, anticipation, weight shifts, eye-lines, gestures, hand contact and follow-through. Characters should look at the person/object they are reacting to. Feet should make contact with the ground; hands should convincingly hold or touch props.

## 2. Environment design

Build believable, detailed, stylized 3D locations. Treat each environment as a designed set, not a few objects placed around a character.

### Architecture and geometry
Specify:
- Building footprint, height, roof silhouette, facade depth and architectural style.
- Window recesses, frames, glass, doors, handles, trim, gutters and roof details.
- Bevels and edge treatment to catch light.
- Variation in silhouette and scale.
- Roads, curbs, sidewalks, drains, markings, cracks and transitions.
- Interior wall thickness, floor/ceiling details, door frames, baseboards and believable furniture scale.

Use controlled exaggeration in proportions and silhouettes while keeping the space understandable and physically coherent.

### Set dressing
Add location-appropriate details with purpose:
- Street signs, streetlights, bins, benches, poles, fences, parked vehicles, plants and shop details.
- Interior lamps, shelves, books, appliances, wall art, curtains, rugs and everyday clutter.
- Background people or moving vehicles only when useful and not distracting.
- Small details such as decals, labels, bolts, seams and surface variation where the camera can see them.

Do not add random clutter. Every visible detail should support location, story, scale, depth or atmosphere.

### Depth and composition
Every important environment should have:
- Foreground elements for depth when appropriate.
- A readable middle ground containing the action.
- A designed background with believable continuation.
- Layered lighting and atmospheric separation.
- Clear subject/background contrast.

## 3. Materials and textures

Use deliberate physically based materials with stylized art direction:
- Base colour chosen from a controlled palette.
- Roughness varied by material type.
- Specular/reflection controlled and not uniformly glossy.
- Subtle bump/normal detail only where visible at final camera distance.
- Glass, metal, fabric, skin, wood, concrete, asphalt and foliage should read differently.
- Use bevels and edge highlights to make forms catch light.
- Avoid noisy procedural textures and excessive surface detail.
- Ensure materials look coherent under the chosen lighting.

The scene must be judged through the final camera, not only in the viewport.

## 4. Lighting

Lighting is a designed system, not a default world light.

For each shot specify:
- Main/key light: source, direction, size, colour temperature and intensity.
- Fill: how much shadow detail to retain.
- Rim/back light: subject separation where needed.
- Practical lights: lamps, windows, signs, headlights and other visible sources.
- Ambient/world contribution.
- Contact shadows and ambient occlusion, used carefully.
- Atmospheric effects only when they improve depth and mood.

Match lighting to time of day, weather, location and emotional tone. Keep faces readable. Separate character values from the background. Shadows should ground characters and props. Reflections must be plausible for the materials.

Example moods:
- Day exterior: directional sun, soft sky fill, clear contact shadows.
- Golden hour: warm key, long soft shadows, controlled highlights.
- Night street: cool ambient fill, motivated warm pools from windows and streetlights.
- Interior: motivated practical lights plus soft key/fill; avoid flat, uniformly lit rooms.
- Suspense: controlled contrast and motivated pools of light while retaining readable faces.

Do not use extreme bloom, blown highlights, crushed shadows or random coloured lights to fake cinematic quality.

## 5. Camera and cinematography

Think like an animated-film cinematographer. Plan every shot for 9:16.

For every shot define:
- Shot size: establishing, wide, medium, close-up, extreme close-up or insert.
- Camera height and angle.
- Lens/focal-length choice and perspective.
- Subject placement and headroom.
- Foreground/midground/background.
- Camera movement and its motivation.
- Focus target and depth of field.
- Screen direction and continuity.
- Safe margins for face, hands, props and subtitles.

Use motivated camera language:
- Wide shots establish geography.
- Medium shots show body acting and interactions.
- Close-ups emphasize expressions and key information.
- Inserts show objects or clues.
- Over-the-shoulder shots support conversations.
- Tracking/follow shots support movement.
- Push-ins emphasize discovery or tension.
- Pull-outs reveal context or consequence.
- Low/high angles change perceived power or scale.

Do not repeat the same framing for every shot. Avoid random camera movement, excessive handheld shake, unnecessary zooms and depth of field so strong that important action becomes blurry.

## 6. Vertical composition

- Build camera and set layouts for 9:16 from the start.
- Keep faces and key props inside safe areas.
- Leave room for simple subtitles without covering mouths or important action.
- Keep the main subject large enough to read on a phone.
- Do not place essential information at the extreme edges.
- Check every composition at actual phone-size preview.

## 7. Ink and graphic accents

Selective ink lines may be used as a supporting visual technique, not as a copied signature style. Develop a studio-specific treatment. Test Freestyle, inverted-hull geometry or shader-based edge accents. Keep line width stable at final resolution. Prevent flickering, doubled edges and outlines crossing faces or transparent surfaces incorrectly.

## 8. Look-development approval

Before a full production using a new location or major look:
1. Render a representative environment frame.
2. Render a character close-up in the intended lighting.
3. Render a character/environment wide shot.
4. Review materials, shadows, reflections, silhouette, vertical framing and facial readability.
5. Fix the look before animating every shot.
