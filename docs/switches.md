# Independent accessories in one VRM

[Start here](../README.md) · [Application setup](apps.md) · [Testing](diagnostics.md)

**Want items in VCam Camera’s Accessories tab?** Follow the [separate VCam packaging and import steps](vcam.md) after adding switches. This page covers the embedded version.

There are two ways to take off a hat in the embedded version. A host can stop drawing its mesh. Alternatively, a VRM expression can hide the geometry. This workflow supports both paths in one avatar. The host decides which controls it exposes.

![All three optional accessories off, the clip and cuff only, and all three on](figures/switches.webp)

*Example of three states in the embedded file. The existing dangling cross moves independently and stays visible when the ear cuff is hidden.*

## First check the geometry

1. Open the original file in the [local viewer](../README.md#look-at-the-moving-model). Expand **Mesh visibility** and hide the item. Check the hair, ear, neck and body from the back and underneath.
2. If the wrong geometry disappears too, separate the accessory first. For a fused object in Blender, work on a copy, enter Edit Mode, select only the accessory faces, then use **P → Selection**. A separate material slot alone can still belong to the same mesh. Recheck UVs, normals, vertex groups, armature modifier, shape keys and expression references after separation. Rebuild any covered surface the accessory had replaced.
3. A painted necklace needs a clean neck surface plus new necklace geometry. No visibility switch can recover pixels that were never drawn.
4. For a rigid clip or cuff, assign its vertices fully to the head joint. For a choker, sample the nearest actual neck triangles, interpolate their joint weights and leave enough clearance for upward and downward nods. Match the number of inverse bind matrices to the joint count. Keep a dangling pendant on its own spring chain.
5. Give the mesh and its object a clear, unique name. Disable any export step that rejoins all accessories. Inspect the exported file again using `python tools/vrm_tools.py inspect avatar.vrm --json`.

## Make a configuration

Create `hat.json` in your private work folder. This illustrative position assumes a centred head near 1.55 metres high in the hat's own coordinates.

```json
[
  {"mesh": "Hat", "expression": "HideHat", "anchor": [0, 1.55, 0]}
]
```

| Field | How to choose it |
| --- | --- |
| `mesh` | Exact glTF mesh name from `inspect`. Mesh names and node names may differ. |
| `expression` | A unique custom name using letters, digits and underscores, starting with a letter. Avoid names assigned to tracking or presets. |
| `anchor` | A finite three-component point inside an opaque volume, in the accessory's **mesh-local rest coordinates**, in metres for this project. |

**How to find an anchor.** A rigid hat attached to a head usually has a simple solution. With the head and accessory sharing a bind space, sample opposite sides of the head at ear height in the viewer and average their **Rest local** positions. Verify that the result is inside the skull. With separate transforms, convert the interior point to the accessory's bind space first. For an unskinned node this is the inverse of the object's rest world matrix applied to the world point. For skinned exports, check the bind matrices in the source scene. The coordinate displayed as **World m** can include a VRM 0.x rotation, pose and parent transforms.

Use the centre of the throat for a short collar. Avoid the world origin unless the relevant volume actually contains it. A point above the head risks a bright speck when the host blends between states. The viewer's **Rest local** reading is on the surface, so one click by itself is not an interior point.

## Build and test

Run from the repository root, adjusting all paths. File-writing commands expect fresh output names.

```sh
python tools/vrm_tools.py switches "../avatars/avatar.vrm" "../avatars/hat-switch.vrm" "../avatars/hat.json"
node verify/check.mjs "../avatars/hat-switch.vrm" "../avatars/hat.json"
python tools/vrm_tools.py inspect "../avatars/hat-switch.vrm" --json > ../avatars/after.json
python tools/vrm_tools.py pack "../avatars/hat-switch.vrm" "../avatars/hat-switch.zip"
```

For three pieces, put three objects in the same array and run the command once. The [actual Silver Crescent configuration](../examples/silver.json) was used to create the v17 and v18 full and mobile files. Those landmarks belong to this avatar.

| Mesh in this build | Binary expression | What stays in place |
| --- | --- | --- |
| Crescent Star Clip | `HideClip` | Hair and head |
| Silver Helix Cuff | `HideCuff` | Sculpted ear, both studs and swinging cross |
| Violet Velvet Choker | `HideChoker` | Neck, shoulders and clothing |

Every piece starts visible. A value of one activates the named hide expression. A value of zero restores the piece. The file needs no external textures or accessory downloads.

## What the editor writes

For each primitive of the selected mesh, the tool reads the original `POSITION` accessor, including its stride and offsets, and appends a float32 `VEC3` delta accessor. It also writes min/max metadata and a zero initial mesh weight. In the VRM 0.x blend shape master it appends a custom group with `presetName = unknown`, `isBinary = true` and a single bind to target index 0 with weight 100.

```text
delta[i] = anchor - rest[i]
morphed[i] = rest[i] + weight * delta[i]
```

The expression collapses the piece at full weight. [glTF applies the morph before skinning](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#morph-targets). Different bone weights can spread the vertices out again during a turn. That is why the anchor goes inside the body, and why the test compares the actual posed image with the version where the mesh is excluded. Rigid items can collapse to a single point. A flexible piece may leave internal triangles. Some renderers still run vertex processing, outlines or shadow passes. Prefer host mesh visibility where available.

[Binary VRM clips](https://vrm.dev/en/univrm/blendshape/blendshape_setup/) help avoid intermediate states. If the host ignores that flag, use an immediate 0/1 transition or mesh visibility. Applying a mesh hide and an expression hide simultaneously can make the item seem stuck off. Restore one mechanism before troubleshooting the other.

## Editor limits and recovery

- Switch creation requires an embedded VRM 0.x file, triangle primitives and dense float32 positions. Multi-primitive meshes work if every primitive is part of the same accessory. The tool rejects compressed geometry, duplicate or instanced target meshes, conflicting names, and pre-existing morph targets or weight animation on a selected mesh. Other meshes may have existing expressions.
- Keep the original input. Rerun from it with an updated configuration if a switch needs moving or renaming. Existing switch targets are deliberately protected from a second edit.
- For a VRM 1.x project use the editor's native VRM 1.x expression workflow. VRM 1 uses different extension structures. Renaming fields or changing a filename extension cannot convert it.
- For a shared facial mesh with shape keys, author separate visibility geometry in the DCC scene. Preserve the original vertex order for existing morphs. Rerun expression tests after re-export.
- For an app with its own accessory catalogue, check its custom item import format. VCam Camera on Android supports [individual GLBs with Pro](vcam.md). [Host behaviour varies](apps.md).

Further reading · [Blender Separate](https://docs.blender.org/manual/en/3.5/modeling/meshes/editing/mesh/separate.html) · [VRM export](https://vrm-addon-for-blender.info/en-us/ui/export_scene.vrm/).
