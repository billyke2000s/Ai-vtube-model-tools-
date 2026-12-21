# Try a complete build on your computer

[Home](../README.md) · [Start from art or an unrigged mesh](master-guide.md) · [Use this with an AI](ai-workflow.md) · [Get help with a failure](diagnostics.md)

The exercise produces a working file, a report and a short brief. It works without the case-study assets. You can stop after the first section and use the viewer alone.

## 1. Get a first result

Download and extract the repository. Open a terminal in the folder containing `README.md`. On Windows, open that folder in Explorer, click the address bar, type `powershell` and press Enter. Install [Node.js with npm](https://nodejs.org/) if needed. The tested version is Node 24. Installing the pinned dependencies uses the internet. The supplied viewer, demo and checks then run locally.

```sh
node --version
npm ci --prefix verify
node verify/doctor.mjs demo practice
node verify/preview.mjs
```

If PowerShell blocks the npm script, use `npm.cmd ci --prefix verify`. If `practice` already exists, keep it and choose a new folder name. The server prints a local address. Open [127.0.0.1:4317](http://127.0.0.1:4317/) in a WebGL2 browser. Leave that terminal running. Use another terminal in the same folder for subsequent commands.

Select **Try an example** or open a generated file under `practice`. Click **Full body**, **Face**, then choose a pose from the menu. Drag to orbit and scroll to zoom. Expand **Checks and next steps**. Read the result for each character.

| Example | Try this | What the result means |
| --- | --- | --- |
| `orbit.glb` then `orbit.vrm` | Move `aa` and each blink. Compare **Raw targets** with **Expressions**. | Both files have the shapes. Only the VRM in this pair maps them to runtime expressions. |
| `fern.vrm` | Move `coatFlare` and `tailCurl`. Turn the head. | Body and clothing motion work. The face has no speech or blink shapes. Add them only if the performance needs them. |
| `indigo.vrm` | Set a smile, turn the head and lift one arm at a time. | The same controls can work on different proportions. Check the actual surface each one moves. |
| `pin.glb` | Select **Item**. Then change to **Humanoid** for comparison. | The item needs a useful pivot and scale. A missing humanoid rig matters only in the second workflow. |

**Save views** downloads six PNG panels in one image. The first row shows the front, profile and back. With a VRM, the second row tests a head turn, available blink controls and a speech control or arm lift. A plain GLB gets extra viewing angles. The viewer resets controls for the capture and restores your settings afterwards. Hidden meshes stay hidden. Auto-framing depends on the current bounds. For precise overlays, lock a camera in an editor.

**AI brief** creates editable text based on the selected purpose, target categories, findings, visual tests and most recent surface pick. The text never sends itself. The images, geometry and arbitrary file labels stay local. Review any details you add. Use Ctrl+C to stop the server.

## 2. Read the results before editing

```sh
node verify/doctor.mjs audit practice/fern.glb --goal avatar --brief
node verify/doctor.mjs audit practice/fern.vrm --face none
node verify/doctor.mjs audit practice/indigo.vrm --json
node verify/doctor.mjs audit practice/pin.glb --goal item
node verify/doctor.mjs audit practice/orbit.vrm --max-triangles 20000
```

The last command deliberately gives Orbit a budget below its 25,060 stored triangles so you can see a warning. Use a budget from your actual performance goal, or leave it unset. Totals count stored primitives once, including inactive meshes. Instances, outlines, shaders, maps, overdraw and device limits affect render cost.

| Label | How to use it |
| --- | --- |
| `error` | File or workflow blocker. Fix the named reference or export problem first. The command returns a nonzero exit status. |
| `check` | Inspect a possible issue, such as a collapsed triangle used to hide an object. Intentional behaviour can stay. |
| `step` | A suggested task for the selected purpose. Ignore it if another control already meets the goal. |
| `visual` | An observation still needed from a person, an editor, a render or the target app. |

`auto` treats VRMs as avatars and uses joint names to recognise possible humanoids in GLBs. An unfamiliar skeleton stays undecided. Override the route with `--goal avatar`, `--goal creature` or `--goal item`. File integrity checks still run on every route. A creature may use a humanoid proxy. An item may be rigid. Choose what you want to test.

Choose **Face checks** in the viewer or use `--face full`, `--face eyes`, `--face speech` or `--face none`. Automatic checks expect a conventional face on recognised humanoids. For a deliberately silent, masked Fern, `--face none` skips blink and speech suggestions. For a talking creature, use `--goal creature --face speech`. Face choices change the recommendations and sampled controls. They leave the asset intact. The contact sheet substitutes arm poses for excluded face tests on humanoids.

The Node audit combines the Khronos glTF validator, local checks of VRM references, decoded triangles and joint data, and a three-vrm load. It skips loading after blocking structural errors. The browser checks metadata and decoded geometry. Use the command line for the validator and numeric pose tests.

- **Names** are hints. A target called `jawOpen` can move the wrong surface. Unnamed or multilingual targets may work. Test them one at a time.
- **Bindings** count recognised expressions with nonzero morph weights and valid target references. Material effects, bone animation and custom tracking need separate checks.
- **Geometry** flags exact coincident rest triangles within one primitive, zero-area triangles and suspicious attributes. Duplicate detection skips primitives above 1,200,000 indices or nonindexed vertices to limit memory. An overlapping UV seam, intentional two-sided face or collapsed switch can be valid.
- **Motion** samples up to 1,800 vertices per loaded mesh for each tested rotation or control. Peak displacement can come from anywhere. A static sample can miss small details or a material-only effect. The Node image stub cannot check texture quality, transparency, lip seal, collisions or camera tracking.
- **Privacy** matters. `inventory` prints original node and target names. `--brief` uses categories and numeric evidence. Review any output before sharing. Keep your project and working files outside the repository.

## Build a VRM 1 copy from a suitable GLB

First try the supplied, reviewed Orbit profile. Pick a new output name each time.

```sh
node verify/doctor.mjs build practice/orbit.glb practice/orbit.profile.json practice/rebuilt.vrm
node verify/doctor.mjs compare practice/orbit.glb practice/rebuilt.vrm
node verify/check.mjs practice/rebuilt.vrm
```

Open `rebuilt.vrm`. Verify two independent blinks, five vowel shapes and a smile. This is a completed conversion of an already rigged practice character. To learn the review step, generate a new plan from `practice/orbit.glb` and compare it with `practice/orbit.profile.json`.

### Decide whether the builder fits

Use this importer for a **single-scene, already skinned humanoid GLB in a neutral T-pose, facing +Z with +Y up, in metres**, when the host accepts VRM 1. Check the front, feet, thumb orientation and arm span yourself. You need an embedded binary buffer, triangle meshes with normals, at most four skin influences per vertex, and embedded PNG or JPEG maps if present. Export without cameras, required glTF extensions or compression. Keep source projects intact.

For a static mesh, A-pose, missing or incorrect weights, unsupported compression, a custom skeleton, VRM 0.x output or a complex production rig, take the [editor route](porting.md). For an existing VRM, use `audit` and a compatible editor. Avoid flattening a working avatar through a plain GLB.

### Review your own mapping

Replace these paths with your own. Create the private output directory first.

```sh
node verify/doctor.mjs audit "../avatars/hero.glb" --goal avatar
node verify/doctor.mjs inventory "../avatars/hero.glb"
node verify/doctor.mjs plan "../avatars/hero.glb" "../avatars/hero.profile.json"
```

1. Open the profile in a text editor. The source digest locks it to these GLB bytes. If the source changes, generate a fresh plan. Keep your earlier decisions to compare by position and purpose.
2. Confirm that you can use and export the model. Set `meta.name` and `meta.authors`. Review [VRM 1 metadata and usage terms](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/meta.md) and the [VRM licence](https://vrm.dev/licenses/1.0/). Keep the required licence URL. Use a VRM editor to configure more complex permissions and attribution.
3. Compare `bones` with the **node indices** in `inventory`. Fill every required `null`. Match the character’s own left and right. Check that hips lead to the spine and both legs, and each upper arm reaches its own hand. Confirm the mapping visually in your editor. Common and Mixamo-style names are only proposals. Ambiguous matches stay unassigned.
4. Move raw targets individually. Each expression entry uses a mesh-bearing **node**, a zero-based **target index** on that mesh and a weight greater than zero up to 1. For Orbit alone, `"aa": [{"node": 18, "index": 2, "weight": 1}]` opens the mouth. Delete wrong suggestions. Keep several binds only when the pieces should move together. A general jaw opening is never assigned to all five vowels automatically.
5. If you need playback clips, keep them in the source or separately. Set `dropClips` to `true` only when you accept omitting the animation entries from the copy. The builder removes tangent references and retains the binary payload, so unused bytes can remain in the output.
6. Once you have checked the pose, axes, metadata, mapping and intended controls, set `reviewed` to `true`. Leave it false if any of those decisions remain unresolved.

```sh
node verify/doctor.mjs build "../avatars/hero.glb" "../avatars/hero.profile.json" "../avatars/hero-r1.vrm"
node verify/doctor.mjs audit "../avatars/hero-r1.vrm"
node verify/doctor.mjs compare "../avatars/hero.glb" "../avatars/hero-r1.vrm"
```

The builder adds VRM 1 humanoid mapping and selected preset morph expressions. It tests the generated bytes before writing, then checks that the new file matches. It cannot invent skin weights, fingers, facial geometry, MToon materials, look-at settings, springs or host-specific switches. Finishing those features requires an editor. A clean glTF report and a successful local load are useful checks. Confirm the [VRM specification](https://github.com/vrm-c/vrm-specification/tree/master/specification/VRMC_vrm-1.0) and import into the actual host before delivering.

## Measure your own points

Use the viewer to pick one vertex on either side of a seam, lip or eyelid. Zoom in, click the first point and copy its **Point ID**. Repeat for the second. The ID is `mesh/primitive/vertex`. The picker chooses the corner with the largest barycentric weight on the hit triangle. Check that both points refer to the intended surfaces. The numeric probe printed alongside it describes the exact click.

```sh
node verify/doctor.mjs measure practice/orbit.vrm 1/0/630 1/0/924 aa
node verify/doctor.mjs measure practice/orbit.vrm 1/0/630 1/0/924 aa happy
node verify/doctor.mjs measure practice/orbit.vrm 1/0/630 1/0/924 "@head"
```

On Orbit these vertices are the top and bottom of the mouth display. The first command gives **16 mm** vertical separation at rest, **21.6 mm** at 10% and **72 mm** at full input. Those numbers describe this cartoon display alone. Select your own points for every new topology.

Each command sweeps the listed controls together through 0, 10, 25, 50, 75 and 100%. Use the exact runtime expression names or `@head`, `@nod`, `@left` and `@right` for rotations. Try each control alone before combining. `verticalMm` is world Y of A minus B. `distanceMm` is their straight-line distance. `travelAmm` and `travelBmm` measure movement from rest. Head rotation can change the vertical projection without changing the true separation. Repeated instances are rejected if the point is ambiguous.

## Compare and deliver

`compare` shows changed counts, finding codes, lost binding categories, dropped runtime controls and sampled responses. A disappearing code may also mean the affected mesh was deleted. Verify intended changes against the actual model. Record one protected feature, one stress pose, the target app and the result. Check the final extracted files using the [release checklist](diagnostics.md#release-checks).

## Run the tests

```sh
python -m unittest discover -s tests -v
node --test verify/brief.test.mjs verify/workflow.test.mjs
```

These tests generate their own inputs. They include unrelated characters, matching counts with different controls, broken rig references, texture and weight failures, empty targets, a GLB-to-VRM round trip and a two-point measurement. The private case study is optional.
