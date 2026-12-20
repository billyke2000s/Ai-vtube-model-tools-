# Using the avatar on Windows and Android

[Overview](../README.md) · [Switch design](switches.md) · [Tracking and physics](motion.md)

For this project, try **Warudo on Windows** if individual wardrobe shortcuts matter most. **VSeeFace** is a second route using VRM expressions. The Android target is **VCam Camera**. The three routes are based on the linked host documentation. The project tests run in three-vrm and the local browser viewer. A successful runtime test does not certify a particular host version or camera.

Choose **one** avatar to import. Full retains the denser mesh and larger body and hair maps. Mobile trims the static geometry and texture sizes. Both contain the clip, cuff, choker and original cross. Unzip once if the host needs a `.vrm`.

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

1. In the avatar picker, import the new VRM via **Files**. The [VCam guide](https://docs.vcamapp.com/en/vcamcamera/avatar/) also describes ZIP import. If a ZIP is rejected, extract the single VRM and choose it.
2. Select the new avatar entry. Confirm that all three pieces are present by default. In **Expression**, look for the custom hide clips or their thumbnails. Hold an available entry to preview it and tap it to keep it active. Check persistence and combinations on that particular app version.
3. The **Accessories** tab is a separate feature. VCam documents its own accessory list and importing additional objects, including GLB on Android. Its guide does not promise that a named mesh embedded inside a VRM will automatically appear there. Custom VRM clip exposure on Android is unconfirmed.
4. If the clips are missing, compare with the local viewer. If all three work locally, record the app version and exposed expression list. Keep the one-file avatar intact. There is no need to import another copy of the jewellery. An app that ignores custom clips will show the default set.

## Device check before going live

- Use even lighting. Start in a neutral pose with the lips relaxed. Calibrate using the host's own controls if supported.
- Record a few seconds of closed lips, a small opening, a broad A, a rounded O, a smile, both winks, a slow head turn, a quick stop and a wave.
- Compare at the same zoom. Check the hair by the cheek, silhouette below the jaw, earring pivot, teeth and fabric at the armpit.
- Test a single tracking source before combining camera, microphone or network-driven inputs. Note which input controls the mouth. Camera tracking, audio visemes and expression hotkeys can compete.
- Log the app version, model version, input mode and frame rate when reporting a difference. Crop out the room, usernames and notifications before posting a clip.
