# Using the avatar on Windows and Android

[Overview](../README.md) · [Switch design](switches.md) · [Tracking and physics](motion.md)

Start with the application you intend to use. Record its version and supported VRM format, how it drives the face, how it exposes custom controls, and whether it can attach loose items. Try a minimal import before building the rest. An existing, tested rig in the required version is valuable. The [reviewed GLB builder](quickstart.md#build-a-vrm-1-copy-from-a-suitable-glb) writes VRM 1 only. Use a compatible exporter for a VRM 0.x host.

1. Import a copy with the essential geometry and bindings. Disable other trackers and optional effects.
2. Confirm scale, neutral pose and direct movement. If a direct control works but the camera does not drive it, compare input names, orientation, tracking source and calibration.
3. Test the required actions, then combinations. For an avatar with no removable items, skip all wardrobe instructions.
4. Reload the scene, check persistence and record a short test on the actual device. Keep a separate status for each app.

## Worked example with optional accessories

The following names, three-item outfit, shortcut choices and packages belong to Midnight Violet. Substitute the actual controls of your avatar. For this project, try **Warudo on Windows** if individual wardrobe shortcuts matter most. **VSeeFace** is a second route using VRM expressions. The Android target is **VCam Camera**. The three routes are based on the linked host documentation. The project tests run in three-vrm and the local browser viewer. A successful runtime test does not certify a particular host version or camera.

**Choose the package by the control you want.** For individual entries in the Android Accessories tab, follow the [VCam Pro import guide](vcam.md). For Warudo or VSeeFace, choose the Embedded edition and extract its single VRM. Full keeps the denser mesh and larger body and hair maps. Mobile reduces static geometry and texture sizes.

## Warudo

1. Add the VRM as a character and make it active. Allow the character to finish loading. Confirm the outfit and face are visible.
2. Create a blueprint. Add **On Keystroke Pressed** and connect its execution output to **Toggle Character Meshes**. Select the character.
3. Add an entry to **Meshes**, then select the clip by name. Duplicate the pair for the other two pieces. Bind three unused shortcuts. The following are suggestions and are not stored in the VRM.

| Shortcut | Select in the mesh list | Matching expression if using a different host |
| --- | --- | --- |
| Ctrl+Shift+1 | Crescent Star Clip | `HideClip` |
| Ctrl+Shift+2 | Silver Helix Cuff | `HideCuff` |
| Ctrl+Shift+3 | Violet Velvet Choker | `HideChoker` |

4. Start with all visible. Press 1, 2, 3 using those modifiers. Bring them back in reverse order. Repeat while smiling and rotating the head. The cross should continue to swing even with the cuff hidden.
5. Save the scene. If the mesh list has only one combined body, check the imported file and any mesh merging on the export path. If visibility seems inverted, clear active hide expressions.

[Warudo's illustrated mesh toggle tutorial](https://docs.warudo.app/docs/blueprints/tutorials/toggle-meshes) · [Character settings](https://docs.warudo.app/docs/assets/character).

## VSeeFace

Import the VRM 0.x avatar. Open **Expression settings**, locate the three custom clips and assign hotkeys. Use persistent activation if the installed version offers it. Keep any fade time short enough to avoid seeing a piece shrink. Test whether the active expression mode permits several clips together. The file holds three separate controls, but the host can decide which ones stay active together.

When a hotkey does nothing, check for a running VMC receiver applying incoming blend shapes. Test locally with that input disabled before diagnosing the file. Try a standard expression to confirm the hotkey system is receiving input.

[VSeeFace documentation](https://www.vseeface.icu/) · See the FAQ about additional VRM blend shape clips, expression settings and received blend shapes.

## VCam Camera on Android

For the **Accessories** tab, extract the VCam pack. In **Avatar → Add → Files** select its base VRM. At the end of **Accessories**, use **Add → Files** separately for the clip, cuff and choker. Custom imports require Pro. Long-press an item for **Adjust Position**. See the [step-by-step guide, dimensions and troubleshooting](vcam.md) and [VCam's Android instructions](https://docs.vcamapp.com/en/vcamcamera/avatar/).

For a pre-fitted set, choose Embedded and import its VRM under Avatar. The clip, cuff and choker start visible. VCam’s guide does not document automatic catalogue entries from custom VRM expressions. Exposure of these expressions on Android remains unverified.

## Device check before going live

- Use even lighting. Start in a neutral pose with the lips relaxed. Calibrate using the host's own controls if supported.
- Record a few seconds of closed lips, a small opening, a broad A, a rounded O, a smile, both winks, a slow head turn, a quick stop and a wave.
- Compare at the same zoom. Check the hair by the cheek, silhouette below the jaw, earring pivot, teeth and fabric at the armpit.
- Test a single tracking source before combining camera, microphone or network-driven inputs. Note which input controls the mouth. Camera tracking, audio visemes and expression hotkeys can compete.
- Log the app version, model version, input mode and frame rate when reporting a difference. Crop out the room, usernames and notifications before posting a clip.
