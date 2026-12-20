# VCam Camera on Android · put items in Accessories

[Overview](../README.md) · [Windows setup](apps.md) · [One-file wardrobe](switches.md) · [Fit checks](diagnostics.md#choker-and-package-checks)

## Pick the edition before importing

| Goal | Choose | What you will see |
| --- | --- | --- |
| Tap independent items in VCam Camera’s **Accessories** tab | **VCam** ZIP and VCam Pro | The avatar starts without the three new items. Import each GLB once to create its own entry. |
| Wear the set immediately, with the collar following the skin | **Embedded** ZIP | A single VRM starts fully dressed. Hosts that expose the switches can hide the pieces. The file by itself creates no VCam accessory entries. |

Full and Mobile are alternative detail levels of each edition. Choose one quality level. Mixing the two VCam packs can leave duplicate entries with the same item names. Keep the last working avatar until you have checked the new one.

VCam documents [custom imports and placement](https://docs.vcamapp.com/en/vcamcamera/avatar/) and [Pro features](https://docs.vcamapp.com/en/vcamcamera/pro/). The instructions here follow that guide. The automated tests run on the exported files. Testing on a particular Android build, including its attachment types, is a separate step.

## Install the VCam edition

1. **Extract the ZIP** to one folder on your phone. You should see one file ending in `_VCam_Base.vrm`, one `.glb` for each item and `START_HERE.txt`. Importing the entire distribution ZIP as an avatar skips the separate item imports.
2. In **Avatar → Add → Files**, select the base VRM. Select the new entry. The two studs and swinging cross should remain. The crescent, cuff and violet band should all be absent. If the jewellery is already there, check for an old or embedded avatar and any items VCam has remembered.
3. Open **Accessories** and scroll to the **end of the list**. Tap **Add → Files**, select the first GLB, then repeat for the other two. Custom accessory import requires Pro. Android accepts GLB. Use the three individual files.
4. Tap each new entry to wear it. Tap again to remove it. To fit one, touch and hold its entry and choose **Adjust Position**. Use **Type**, position, size and rotation as available. Check the front, profile and back before judging the scale. Placement and selection are saved per avatar.
5. Turn off all three. Enable the clip by itself, the cuff by itself, then the choker by itself. Try the three possible pairs, then all three together. Close and reopen the app, select this same avatar, and check the saved placement.

### Position guide for Midnight Violet 18

![Reference showing the original studs and cross, then the new clip and ear cuff, then the complete set](figures/switches.webp)

*Placement reference from the fitted model. The left view shows which pieces remain on the base. Use the middle and right views to judge alignment in the app.*

| File | Where to place it when facing her | Full size in mm, width × height × depth |
| --- | --- | --- |
| `Crescent_Star_Clip.glb` | Swept fringe above the eyebrow on the viewer’s left. Keep the bright face of the crescent outside the hair. | 35.1 × 46.7 × 30.8 |
| `Silver_Helix_Cuff.glb` | Outer rim of the visible ear on the viewer’s right, above the black studs. Leave the swinging link clear. | 17.7 × 11.5 × 16.4 |
| `Violet_Velvet_Choker.glb` | Large violet stone below the chin and small clasp at the back. Check that the silver edges sit outside the neck on both sides. | 90.9 × 30.4 × 113.7 |

These measurements describe the geometry. VCam’s sliders have their own units. A mirrored preview reverses the apparent sides. Use the exposed ear as your landmark. Mobile measurements are in its own `START_HERE.txt`.

![Comparison of original low collar, revised fitted shape and an unobstructed view of the rear clasp](figures/collar.webp)

*Aim for the middle view. The small clasp in the last view belongs at the back of the neck.*

A loose GLB is a rigid object. Its size and pivot are stored in the file. VCam controls where it follows the avatar. The guide does not specify a neck attachment for every app version. If the band follows the chin or cuts through the throat when you nod, try another available **Type** and refit it. If no setting follows closely enough, the **Embedded** edition carries the original weighted collar. Clear active loose accessories before switching to that avatar.

## Build the two packages for your own model

You need an embedded VRM 0.x with separate named objects, plus the [switch configuration for your own geometry](switches.md#make-a-configuration). Use your own interior anchors. If you already have the switched VRM, skip the first command. Use new output names on every run.

```sh
python tools/vrm_tools.py switches "../avatars/model.vrm" "../avatars/switched.vrm" "../avatars/items.json"
python tools/vrm_tools.py pack "../avatars/switched.vrm" "../avatars/Embedded.zip"
python tools/vcam_pack.py "../avatars/switched.vrm" "../avatars/VCam.zip" "../avatars/items.json"
```

The first ZIP contains exactly `switched.vrm`. The second contains `switched_VCam_Base.vrm`, one GLB for each row in `items.json` and one short guide. For a single `Hat` entry, the loose file is `Hat.glb`. Only items listed in that configuration move out of the avatar. Include **every** item meant for the Accessories tab. The [three-entry example](../examples/silver.json) gives the names used here.

### Input contract

- Work from a valid, self-contained VRM 0.x with no glTF animations or other declared extensions. Keep original assets and attribution. Check permission to redistribute individual objects or textures before sharing a pack.
- Use the [switch editor](../tools/vrm_tools.py) to add each binary hide target exactly once. Each item needs one indexed triangle primitive, dense float32 positions, unit normals and UV0, with a simple PBR material. An embedded PNG or JPEG base colour is supported. Remove other maps, extra UV sets and vertex colours by baking the appearance first.
- Each item must occur once as a scene root with no children or node transforms. Bake object transforms and confirm the rest vertices already represent the fitted item. The exporter assumes the rest coordinates used by this VRM 0.x workflow. It does not evaluate a live armature, simulate cloth or bake deformed poses. Skinning and expressions stay in the embedded edition.
- Give each item a unique short ASCII name with letters, numbers, spaces, hyphens or underscores. Start with a letter or digit. Spaces become underscores. Rename colliding filenames before export. The output ZIP must be new.
- If a mesh also contains the ear, face, clothing or hair, separate the geometry first. If a remaining expression, joint, collider or child still references the removed item, investigate the dependency. Keep a spring-driven earring attached to the base when splitting off a neighbouring cuff.

### What the exporter changes

[vcam_pack.py](../tools/vcam_pack.py) writes independent glTF 2.0 objects. It turns the reference vertices and normals 180° about Y, recentres each bounding box and retains the original triangle order, UVs, PBR factors and base-colour image. Textures can be shared atlases. Inspect them before giving any GLB to someone else. A loose GLB can include pixels used elsewhere on the model.

For the base, the tool removes the chosen objects and their matching hide groups. It rebuilds indices for scene roots, child nodes, mesh entries, skins, humanoid bones, first-person settings, spring centres, colliders and remaining expression bindings. It repacks the retained binary views and reopens the ZIP to verify each file. The file editor leaves the original input untouched.

## Verify before sharing

Install the [viewer dependencies](../README.md#look-at-the-moving-model). The following example assumes a switch called `HideHat` on a mesh called `Hat`. Supply the actual GLB names for your configuration.

```sh
python -m unittest discover -s tests -v
python -m zipfile -e "../avatars/VCam.zip" "../avatars/check-vcam"
node verify/check.mjs "../avatars/switched.vrm" "../avatars/items.json"
node verify/check.mjs "../avatars/check-vcam/switched_VCam_Base.vrm"
node verify/item.mjs "../avatars/check-vcam/Hat.glb"
```

Use a fresh extraction folder. Inspect each GLB in the viewer for correct colour and orientation. The item checker uses a texture stub. It checks structure, centring and loading. Compare the base to the embedded version with all configured items hidden. Match the face, hair, skin, clothing, rig and retained jewellery. Then perform the Android steps above. Record host version, Pro availability, chosen Type, movement and persistence separately from the file checks.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| All three pieces visible but no new tiles | The Embedded edition is active. Use the base and import the three GLBs individually under Accessories. |
| Picking an avatar did not add tiles | Only the avatar import ran. Open Accessories and use Add for each GLB. |
| No Add button | Scroll to the far end. Check app version and Pro access. Confirm the active avatar is 3D. |
| A tap appears to do nothing | Turn off all loose items. Check for a second copy built into the selected avatar. |
| One tile removes everything | A combined accessory object was imported. Keep one GLB per switch. |
| The pendant floats near the face | Check side view, size and attachment Type. A rigid item depends on the host. |
| A closed band looks cut in front | Hide hair temporarily, examine the height around the ring, then check the nearest skin and the shoulder separately. See the [v18 rebuild](build.md#v18--rebuild-the-band-and-split-the-packages). |
