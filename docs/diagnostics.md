# Find the first stage that fails

[Overview](../README.md) · [Porting guide](porting.md) · [Host checks](apps.md)

## Fault isolation

Start from the first behaviour that differs from the goal. A finished model with no known failure can go straight to [release checks](#release-checks). If you are starting from scratch, use the [build guide](master-guide.md).

1. Record a short expectation, a reproducible input and the last stage where it worked. Keep one nearby feature as a control.
2. Run the [file audit](quickstart.md#2-read-the-results-before-editing) on the original and the exported revision. Resolve structural errors before diagnosing motion. Record warnings separately.
3. Hold the model, pose, camera and light constant. Change a single factor in the table. Repeat the same test in the editor, viewer and host where possible.
4. State what changed, what stayed the same and what would disprove the leading explanation. If the evidence still fits two causes, run a distinguishing test before editing.
5. Make one change on a fresh revision. Reopen it and repeat the original and protected tests. Revert a regression. Keep evidence for an issue the guide has never seen.

| First failing stage | Distinguishing test | Next action if confirmed |
| --- | --- | --- |
| File fails to open | Verify glTF errors, resources, file type and extension support on the exact saved bytes. | Relink and embed assets or re-export to a supported layout. A renamed extension changes no data. |
| Model invisible or wrong size | Frame the full model, inspect the active scene, bounds, opacity, culling and global scale. | Correct the affected transform or material. Preserve the bind pose. |
| Mirrored, sideways or below the floor | Check the rest pose with tracker and camera mirroring disabled. Compare left and right joints and feet in world space. | Fix the export orientation or the host mirror setting at the first stage that diverges. |
| Surface wrong at rest | Replace one material with a flat opaque test material. Hide one layer. Rotate the camera. | Follow the [surface probe](#pick-a-triangle) for UV, transparency or overlap. Inspect normals and winding if view-dependent. |
| Distortion only when posed | Turn off secondary motion. Rotate one joint while other controls are neutral. | Check its pivot, inverse bind and local weight distribution. Test at two intermediate angles. |
| A control moves nothing | Preview raw targets or bones, then the bound VRM expression, then live input. | Repair the first broken link. Keep working shapes when the issue is a mapping. |
| Two working actions break together | Compare each control alone and their combination. Test half weights. | Inspect shared deltas, override rules, corrective shapes and duplicate input drivers. |
| Delayed or unstable motion | Hold a direct input. Turn physics off. Re-enable one chain or input at a time. | Check smoothing, parent movement, timestep, anchor and collision settings. |
| Slow or overheating on device | Use the same scene, lighting and resolution. Compare fewer visible layers, smaller maps and then lower geometry cost separately. | Optimise the measured bottleneck. Recheck silhouette and control response. |
| Only the host or delivery differs | Extract to an empty directory, confirm the exact revision, disable other input sources and compare import settings. | Isolate the package, app version, format, preset mapping, cache or tracking setup. |
| No row fits | Find the smallest visible part, shortest input sequence or earliest revision that still reproduces it. | Keep the cause open. Record a minimal example and two candidate explanations with different predicted outcomes. |

## Pick a test by purpose

A static part can have a valid zero-motion result. A moving appendage can need clearance, a servo can need a hard stop and a texture expression can need an image comparison. Choose a test that measures the requested effect. For a VRM surface pair, see [point measurements](quickstart.md#measure-your-own-points). Use a fixed camera for pixel tests.

## Pick a triangle

![Local inspector showing the selected triangle, rest position and texture pixel beside the avatar](figures/inspector.jpg)

Run `npm ci --prefix verify` once, then `node verify/preview.mjs`. Open [the local viewer](http://127.0.0.1:4317/). Choose a single embedded VRM or GLB. The viewer needs WebGL2. Turn the model, zoom in and click the suspicious surface. Right-drag to pan with a mouse.

| Readout | Meaning |
| --- | --- |
| Mesh / primitive / triangle | Zero-based identifiers within this export. The face number is relative to the loaded primitive. |
| Point ID | Mesh, primitive and vertex for the triangle corner with the largest barycentric weight. Pick again after topology changes. |
| World m | Hit position in the posed viewer scene. VRM 0.x may be rotated to face the camera. |
| Rest local | Same barycentric point on the mesh's original position attribute, before morphs, skinning and scene transforms. |
| UV0 | Raw interpolated first UV set. It can differ from the texture transform. |
| Base pixel | Estimated base texture pixel where a supported UV0 map is present. The displayed dimensions are the loaded image dimensions. |

After a click, select **AI brief** to copy the model counts and numeric surface readout into a new request. Record the camera angle and active expressions separately. The brief excludes the filename, author, mesh names, model data and textures. You can edit the text before sharing.

Pick two nearby points and one on the neighbouring good surface. Turn off the suspect object under **Mesh visibility** and look behind it. The picker intersects geometry. Transparent cards, outlines or an extra shell may catch the ray before the surface you intended. Hide that mesh and repeat. This is a geometric probe, not a GPU readback. Filtering, texture compression, shader lighting and mipmaps can change the final displayed colour.

## Worked example with a skin-coloured lock of hair

![Skin-coloured sliver beside the mouth on the left and the same view after the repair on the right](figures/hair.webp)

*The 32° view before and after. Check the dark lock just left of the lips and the unchanged cheek beside it.*

A patch appeared on the inner hair beside the lips on screen left. It was hard to see in a frontal view. The same colour on the cheek would be correct, so a global colour replacement would damage the face.

1. Reproduce the view. The first grid used yaw 0°, 18°, 32°, 47° and 64° at elevations 0°, −16° and +14°. The 32° view isolated the fault. [hair17.py](../reference/hair17.py) renders this comparison grid.
2. Read the actual visible triangles. The case renderer stores depth, RGB, normals, mesh ID and face ID per pixel. [draw.cpp](../reference/draw.cpp) computes barycentric weights and bilinear UV sampling. The bright streak was on mesh 2, **Facial contours**, even though it looked like a hair mesh. Meshes 1 and 2 share the same portrait texture.
3. Compare projected and rest positions. In the original failing view the upper part crossed roughly (−71, 1475, 48) mm in display space. Part of the rear wall appeared near (−97, 1464, −67) mm. Several affected vertices had only head influence. Testing for hair joint names alone missed them.
4. Inspect the colour source. [bake.cpp](../reference/bake.cpp) performs local colour corrections near the cheek. An area of the fused scan fell within those spatial bounds. Inspect cross-sections at multiple heights to find a transition that follows the lock. Keep the cheek side untouched.
5. Rasterise the UV triangles from **both** primitives sharing the atlas. For each covered texel interpolate position and normal. The new shader combines a 3D mask, a warm-colour test and local fibre shading. It keeps existing dark strands and repairs the deeper surface separately. The mask eases out toward the temple. A first hard cutoff had created an obvious step below the eye.
6. Inspect the smaller map independently. At 18° a mobile triangle near (−69.46, 1469.45, 25.89) mm still flashed pink. Its UV area was so small that no pixel centre sampled its interior. The [repair shader](../reference/hair17.cpp) seeds the bilinear footprint of tiny affected triangles in **unoccupied** gutter texels, then extends the changed chart borders. Covered neighbours are protected.
7. Repeat the same angle sweep at both resolutions. Turn the model toward the opposite side to check that the face edge, ear, lids and eyebrow remain intact. Reopen the actual packed avatar before signing off.

The final case check scans the first warm transition in a fixed cheek region for separated bright slivers. Thresholds, view centre and mesh IDs are character-specific. On a new avatar, define a positive example of the defect and a nearby protected patch before designing your test.

### Reconstruct a UV sample

For a hit with barycentric weights `a`, `b` and `c`, add the three UVs weighted by those values. With a conventional top-left image, untransformed UV0 and no wrapping, the approximate location is `floor(u × width), floor(v × height)` clamped to image bounds. For bilinear filtering, the continuous sample lies at `u × width − 0.5, v × height − 0.5`. Inspect all four texels and the surrounding gutter. Check texture transforms, UV set, wrap mode and vertical origin first. A chart can appear correct at 100% and still bleed when reduced.

## More examples from Midnight Violet

Use these only if they match the observed symptom. The general procedure above applies to other characters.

| Symptom | Quick discriminator | Next action |
| --- | --- | --- |
| Skin appears on hair | Does the wrong colour stay attached to one triangle while orbiting? | Probe both surfaces, compare UVs, texture and skin weights. Repair only the affected chart or fix the intersecting mesh. |
| White speck in a wink | Temporarily hide the eyeball | If it disappears, inspect the lid seal and sphere. If it remains, inspect liner or makeup pixels. |
| Floating neck | Turn off shading and tilt the head | Compare duplicate positions in rest and motion. A fixed colour line calls for checking normals and baked shading. |
| Teeth look like a flat bar | Look from below during a broad vowel | Fit the arches, depth and contact shadows. Keep the upper teeth fixed. |
| Lip corners tear | Combine a smile with a small jaw opening | Match outer and cavity rim deltas in each contributing target. |
| Upper trim stretches while waving | Compare rest, arms down and one arm raised | Check torso vertices for unwanted shoulder and upper-arm influence. |
| Cross rotates rigidly with head | Compare the pendant tip to a head-fixed point after stopping | Confirm the link and cross have their own weighted joints, a terminal point and an active spring. |
| Accessory sticks halfway | Set its named clip directly to zero and one | Use a binary clip, disable long transitions or toggle the mesh. |
| Accessory still casts a fragment | Compare the morph with true mesh removal | Check mixed weights, outline pass and anchor placement. |
| Correct locally, wrong on phone | Compare the same model revision in the viewer and the host | Check for importer caching, reduced textures, host-specific expression lists or tracking settings. |

## Release checks

### Any self-contained avatar

Replace the paths with your own files. Run `npm ci --prefix verify` once. Use a second file for comparison when you have a baseline.

```sh
node verify/doctor.mjs audit "../avatars/final.vrm"
node verify/doctor.mjs compare "../avatars/previous.vrm" "../avatars/final.vrm"
node verify/check.mjs "../avatars/final.vrm"
python tools/vrm_tools.py pack "../avatars/final.vrm" "../avatars/ready.zip"
```

Extract the archive to a new folder. Open and audit its exact contents. Check the requested action, a protected action and the intended host. Write down the app version, device, tracking source and frame rate. Mark a test pending if no device was available. For a loose prop use `audit FILE --goal item` and verify the pivot in its host. For VRM 0.x switch builds, use the optional test below.

### Optional switch checks

```sh
python tools/vrm_tools.py inspect "../avatars/switched.vrm" --json > ../avatars/report.json
node verify/check.mjs "../avatars/switched.vrm" "../avatars/hat.json"
python tools/vrm_tools.py pack "../avatars/switched.vrm" "../avatars/ready.zip"
```

Omit the JSON argument to `check.mjs` for a basic load with no configured switches. With a switch configuration the checker validates glTF, loads three-vrm, selects each possible combination and tests endpoints 0/1 and fractional values 0.24/0.76. It checks binary flags, morph influences, finite transforms and corresponding primitives while updating the head and expressions. Use batches of at most eight switches to bound the combination count. For three items there are eight possible sets.

The Node check uses a texture stub. It can exercise the skeleton, spring simulation and expression weights without a GPU. It cannot verify colours, transparency, texture decoding or the actual image. Use the browser viewer and the target app for those. A zero-error glTF report does not guarantee VRM behaviour. On the case files the validator gave one warning, `INVALID_EXTENSION_NAME_FORMAT` at `/extensionsUsed/0` for the historical `VRM` extension, plus informational messages including lack of extension validation. Investigate different warnings on your own file.

### Original case checks

[quality17.py](../reference/quality17.py) requires the case layout. It decodes the textures, checks geometry indices, weights, joints and target bindings, then performs the following regressions on both full and mobile builds.

| Test | Pass condition |
| --- | --- |
| 71 expression groups, applied individually | Finite tested surfaces and a matched 76-point mouth and lining rim within 0.000001 m |
| Central neck in the selected torso region | No open or non-manifold edges in the region, and duplicate trajectories match within 0.0001 mm in six poses |
| Left and right blinks | No bright eye-mesh pixels in the monitored crop at seven view angles per eye, plus a sampled eyeliner texture check |
| Arm lift and garment | Report median, 95th percentile and maximum displacement at the outer garment and a separate arm displacement. Review these values visually. |
| Earring | The rigid studs, link and cross use the intended joint slots |
| Accessories | Render eight combinations at four camera angles each. Hidden parts must contribute no visible samples. Compare colour and depth with the selected meshes excluded. |
| Hair | Check the previously failing inner edge at 18°, 32° and 47° on both texture sizes |

[measure.py](../reference/measure.py) prints the signed lip response and checks monotonic opening and the open-jaw seal. The [motion exercise](../verify/perform17.mjs) drives a 60 Hz simulation, with a two-second warm-up and 14 seconds of recorded movement. The accompanying [renderer](../reference/show17.py) produces 420 frames at 30 fps in v17 mode. The v18 preview adds a 180-frame inspection of the band. The motion is scripted. It does not measure real webcam accuracy.

### Choker and package checks

[quality18.py](../reference/quality18.py) reads both exported VRMs and both ZIP formats for each density. It verifies the earlier expressions, rig, images and unchanged geometry against v17. Its indices, thresholds and body selection belong to this avatar. Adapt those before using the geometric tests on a different model.

| Check | Failure it catches |
| --- | --- |
| Isolate the velvet shell. Check edge incidence, winding, section neighbours and both wrap seams. | A gap at the back, open rim or inverted panel hiding behind the clasp |
| Check the full azimuth spacing, less than 8 mm centreline rise, less than 0.65 mm between neighbours and less than 0.10 mm second difference. | A closed band with steep shelves or pointed sides like the old design |
| Sample three outer rows, each vertex and each circumferential edge midpoint. Compare radial distance with the first neck hit in seven poses. Require 0.25–5.5 mm. | Skin breaking through the visible band, a missing neck ray or excessive stand-off at the sampled locations |
| Compare the single embedded ZIP member with the source VRM byte for byte. Inspect the separate base and GLBs inside the other ZIP. | Mixing editions, duplicate geometry, wrong member names or damaged archives |
| Render the base versus the embedded model with all three objects excluded at 0°, 38°, −50° and 145°. Compare colour, depth and mesh IDs. | The original earring, hair or another surface disappearing with an item |
| Undo the GLB centring and compare positions, normals, triangle order, UVs and texture with the master surface. | Mirroring, stale geometry, missing texture or an item shifted during export |

The case samples 768 points per pose on Full and 480 on Mobile. The range measures distance to the **outer** fabric surface. It includes the fabric thickness. Sampling cannot rule out every collision between samples or under more extreme motion. Check the silhouette in the host as well.

For a VCam release, follow the [on-device test](vcam.md#install-the-vcam-edition) on a newly selected base avatar. Record the number of new entries, all on/off combinations, whether the fitted positions survive reopening and the response to turning and nodding. Keep file validation, runtime expression tests and confirmed app behaviour as three distinct results.

### Before distributing a copy

Check the archive against the [chosen edition](vcam.md#pick-the-edition-before-importing), extract it into a fresh folder, reopen it, test cold launch in the host, then close and reopen the scene. Compare the original file and the extracted file byte-for-byte. Keep the original and the last known good version. Inspect metadata, author fields, embedded thumbnails and usage settings before sharing anything externally.
