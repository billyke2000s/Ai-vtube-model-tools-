# Use this workflow on another character

[Overview](../README.md) · [Reference stages](build.md) · [Source map](../reference/README.md)

For a new chat, start with the [master guide](master-guide.md). For rigging and geometry work, the first decision is what you can keep. A bad jaw does not require a new skeleton. A flat painted smile needs more than a new expression name.

```mermaid
flowchart TD
    goal[Define one performance goal] --> type{What must move?}
    type -->|Humanoid| rig{Usable body rig?}
    type -->|Custom character| custom[Confirm host and control layout]
    type -->|One prop| item[Fit anchor and pivot]
    rig -->|No| fit[Fit skeleton and paint weights]
    rig -->|Yes| baseline[Test the actual controls]
    fit --> baseline
    custom --> baseline
    item --> baseline
    baseline --> pass{Performance passes?}
    pass -->|Yes| keep[Keep working features]
    pass -->|Unknown| isolate[Run one distinguishing test]
    pass -->|No| edit[Build or repair the missing part]
    isolate --> baseline
    edit --> baseline
    keep --> export[Reopen the deliverable]
    export --> host{Works in the host?}
    host -->|Yes| log[Record the tested result]
    host -->|No| debug[Compare host input and exported data]
    debug --> baseline
```

Choose the route for this source before opening any replay script. Use the [reviewed importer](quickstart.md#build-a-vrm-1-copy-from-a-suitable-glb) only for compatible, already rigged humanoids. A speech display can be a material effect. A mechanical arm can be rigid pieces. An item can need just a pivot. Apply the sections below only to features the creator wants.

## 1. Collect a baseline

Make a private folder with `source`, `work`, `renders` and `out` subfolders. Copy the highest quality model available. Keep a previous exported VRM if it has useful hands, springs, expressions or a working importer configuration. Save a neutral front, each profile, a three-quarter view from each side, the back and a view under the chin. Match camera angle, projection, focal length and lighting between revisions.

Run `inspect --json` separately on the source and the working avatar. A skinned GLB may have joints, animations and weight data without a VRM humanoid or facial expressions. A VRM has an extension describing its humanoid and other behaviours. A static mesh needs an appropriate rig if the goal includes skeletal motion.

| Starting point | Minimal useful path |
| --- | --- |
| Working VRM 0.x with separate jewellery | [Switch editor](switches.md). Skip remeshing. |
| Working VRM 0.x with weak speech | Measure the lip gap at six inputs, then try [binding changes](motion.md). |
| Working VRM 1.x | Inspect it and edit in a VRM 1-aware tool. Keep the original format unless your host needs a separate 0.x export. |
| Rigged GLB | Map the skeleton, correct rest pose, author missing face targets and export VRM. |
| Unrigged mesh | Build or fit a humanoid first. Paint weights and validate neutral deformation before attempting expressions. |
| Images only | Model the side and hidden surfaces first. A reference image cannot supply bind matrices, hidden teeth or a topology map. |

## 2. Build a map before moving vertices

Open your own model in Blender or another 3D editor. The [VRM Add-on for Blender](https://vrm-addon-for-blender.info/en-us/) provides import and export. A useful route for a new rig is to add a humanoid armature in the chosen editor, fit the bones in Edit Mode to the character and bind the mesh with an armature modifier. Use automatic weights as a first pass, then isolate and paint troublesome areas. Map the humanoid slots in the VRM editor and check [export validation](https://vrm-addon-for-blender.info/en-us/ui/export_scene.vrm/).

Save a file-specific worksheet. The [blank worksheet](../examples/landmarks.md) gives the measurements used here. Record units, axis directions, handedness and the object's rest transforms. Verify left and right by rotating **one** arm. A mirrored camera can swap the apparent sides.

| Semantic role | Example source names in this build | VRM slot or purpose |
| --- | --- | --- |
| Pelvis and torso | Hips, Spine, Spine1, Spine2 | hips, spine, chest, upperChest |
| Head chain | Neck, Head | neck, head |
| Arms | LeftShoulder, LeftArm, LeftForeArm, LeftHand | leftShoulder, leftUpperArm, leftLowerArm, leftHand |
| Legs | RightUpLeg, RightLeg, RightFoot, RightToeBase | rightUpperLeg, rightLowerLeg, rightFoot, rightToes |
| Eye aim | Fitted centres | leftEye and rightEye |
| Hair and costume | Extra joints | Secondary motion outside the humanoid mapping |

Mirror these assignments on the other side. Resolve each vertex joint slot through `skins[skin].joints[slot]` before reading a node. In a VRM 0.x expression bind, `mesh` identifies a glTF mesh and `index` identifies a target within the mesh. A node index, material slot and joint slot often have different values.

## 3. Repair the rest pose

Work on a fresh copy. In a known neutral pose, check hips, straight legs, elbow centres, wrist positions and palms. Fit the shoulders before the fingers. Rotate the upper arm about the shoulder and the forearm about the elbow. Adjust the rest transforms and bind matrices together. Scrub between T-pose, relaxed arms, a 90° elbow bend and a wave.

If you transfer skin, align scale and axes first. Prefer the closest point on a corresponding source triangle and interpolate its three weights barycentrically. Restrict searches to the correct body region. Four nearby vertices on the other side of a folded sleeve can all be wrong. Keep the strongest supported influences, renormalise, then test every joint at an extreme pose. Inspect duplicated seam points together. Preserve independent surfaces such as a cuff resting against skin.

If your original armature works, keep it. To reuse another permitted rig, derive joint centres, finger segment lengths and bind transforms from your own aligned scene. Do not replace it with the literal joint list in the case study.

## 4. Rebuild only the areas that need topology

A generated scan may connect hair to a shoulder or seal both lips into a single surface. Turn off materials and inspect the silhouette and edge loops. Use face selection to split the intended surfaces and fill the hidden body underneath. Check normals and remove duplicate interior shells. Weld only verified seam partners. Blindly welding near neighbours can seal eyelids or the mouth again.

For a missing mouth, make an outer lip contour, inner rim and recessed cavity. Keep the upper and lower edge samples paired. Give the upper teeth a fixed skull attachment, the lower teeth and tongue a jaw-following deformation. Close the lips without collapsing the jaw. For an eye, fit a globe behind the aperture and a lid rim with matching upper and lower samples. Set each blink independently before combining them. [Detailed facial setup](motion.md).

If editing a mesh that already has shape keys, keep the vertex count and order stable. A topology change requires rebuilding or reprojecting every affected target, normal, UV, index and skin weight. Keep a separate donor copy for transfer. A decimator cannot guess this mapping.

## 5. Keep materials and body regions separate

Unwrap after topology stabilises. Split face, hair and clothing by region even if they share an atlas. Save a map from each duplicated UV vertex back to its rest point. Bake from the original rest surface using barycentric UV sampling. Support the intended texture wrap, colour space, normal map convention and atlas dimensions. Inspect gutters at full resolution and downsampled resolution. [See the lock repair](diagnostics.md#worked-example-with-a-skin-coloured-lock-of-hair).

For a fitted item, sample both the garment and its underlying skin in a neutral pose and a stress pose. Bind a moving surface to the region it actually touches. A loose pendant needs an anchor, a free end and clearance. A painted stripe that deforms when the arm lifts is usually a weight problem once the neutral texture looks correct.

## 6. Export in layers

Export the smallest useful rig and materials first. Reopen it. Add and test one requested feature per revision. For a talking humanoid this can mean facial controls followed by optional secondary motion. Preserve a working export at each stage. Inspect the **exported** mesh names and target order before editing JSON or adding switches. Preserve the model's metadata and attribution. Keep camera renders and test settings alongside your private work log.

For a mobile variant, reduce static areas first. Keep vertex order in the moving face and the important seam borders. Downsample one atlas at a time and use the same camera crops to decide what was lost. Verify import size, frame rate, temperature and tracking on the actual phone. File size alone says little about memory usage.

## 7. Porting the Python and C++ reference

Treat [the case build](../reference/) as a collection of algorithms. Begin with the portable viewer, inventory and file editor. The native case build checks its expected layouts in `layout.py` and will stop on a different character. Never resolve that by deleting the checks. Make a new profile in a separate branch and replace each assumption with a measurement and a matching assertion.

| Reference assumption | Replacement for another input | First test |
| --- | --- | --- |
| One tightly packed source primitive and specific joint order | Read all primitives, strides, node transforms, sparse values and skin maps with a glTF-aware importer | Reconstruct the original pose without a visible change |
| Display coordinates in millimetres | Derive the axis transform from the mesh and bind pose | Head centre and both wrists coincide |
| Hair split by height, depth and component order | Label the boundary and seed known hair and skin triangles separately | Rotate the head without pulling the collar |
| Left and right eye, mouth and ear locations in source code | Fit contours from landmarks and depth in your own scene | Eyelids and lips meet at full closure |
| Specific hand donor, root node and ring offsets | Map by names, connectivity, paired edges and rest-space distance | Move each finger and inspect the mouth seam |
| 2048 × 2048 source sampler and fixed texture roles | Pass measured dimensions, channels and colour spaces into the sampler | Neutral colours match in front and side views |
| A fitted circular neck profile | Raycast your actual neck surface, excluding hair and collar | No clipping on nod, tilt or turn |
| Fixed mesh indices and expression names | Resolve by semantics, fail on missing or duplicate names | Subject-specific validation runs on the saved file |

The reference's array reader and native operations assume trusted input and specific array layouts. For a new port, validate index bounds, memory layout, dtypes and dimensions before any native call. Use a clean build directory so cached atlas indices cannot outlive a topology change.
