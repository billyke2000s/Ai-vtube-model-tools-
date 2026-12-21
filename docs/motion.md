# Mouth, eyes, shoulders and secondary motion

[Overview](../README.md) · [Build history](build.md) · [Device tests](apps.md#device-check-before-going-live)

## Decide what should move

Choose the requested input and the expected result on your own character. For a hinged beak, measure rotation and contact. For a graphic display, inspect the visible state and return to idle. For a wing or cable, compare a fixed root and moving tip. If two surface points matter, use [point measurements](quickstart.md#measure-your-own-points) on your own export. Keep a working jaw or eye rig when the only failure is the host mapping.

For a voice-driven avatar, test a sustained sound and silence. For a camera-driven avatar, test silent movement as well as speech. For manually triggered expressions, test the hotkey independently. Check the live signal separately from the model. The steps below assume a morph-driven face. Substitute your actual controls and skip absent features that the design does not require.

## Find which part of the system is limiting speech

The host measures the face or audio. It maps that measurement to an expression. The VRM group binds one or more mesh targets. Each target adds a vertex displacement. A stronger jaw shape can help a weak response, but it cannot recreate motion the camera never sent.

1. Use the viewer on an unpacked VRM. Reset expressions, then move the opening control, for example `jawOpen`, through 0, 10, 25, 50, 75 and 100. Watch lips, chin, teeth and tongue from the front and side.
2. Repeat separately with vowels. The runtime names in three-vrm can be `aa`, `ih`, `ou`, `ee` and `oh`. The original VRM 0.x groups here are `A`, `I`, `U`, `E` and `O`.
3. If the rig supports a separate lip seal, hold the jaw open and raise `mouthClose` by the same amount. The lips should meet while the chin remains down. Test a smile and a wink over speech.
4. Repeat in the host with one input source. If the slider responds to 10% but live input remains zero, check the tracker calibration, dead zone and mouth input selection. If the avatar reaches its maximum early, check for two sources controlling the same opening. A flat or delayed live signal needs attention upstream.
5. Record at the intended frame rate. Compare a soft syllable, held A, rounded O, closed M and wide smile. Change one setting between takes.

## Measured jaw response

![Lips responding to direct jaw inputs of 0%, 10%, 50% and 100%](figures/jaw.webp)

*The finished example with direct inputs of 0%, 10%, 50% and 100%. Compare the first two frames to see the response to quiet speech.*

The figures below are **signed vertical centre-lip separation in millimetres** in the reference avatar, measured from two matching lip vertices. The v17 measurements were reproduced on both v18 exports. A negative value denotes overlap. This test measures the geometry. Camera response and latency require a separate live test.

| Input | 0% | 10% | 25% | 50% | 75% | 100% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| jawOpen | −0.11 | 2.54 | 6.51 | 13.12 | 19.74 | 26.36 |
| A | −0.11 | 2.11 | 5.43 | 10.97 | 16.52 | 22.06 |
| I | −0.11 | 0.33 | 0.98 | 2.07 | 3.17 | 4.26 |
| U | −0.11 | 0.27 | 0.85 | 1.81 | 2.77 | 3.73 |
| E | −0.11 | 0.65 | 1.79 | 3.69 | 5.58 | 7.48 |
| O | −0.11 | 1.38 | 3.61 | 7.33 | 11.05 | 14.77 |

With `jawOpen` and `mouthClose` both at 100%, the centre returned to −0.11 mm. [Measurement script](../reference/measure.py). For another character pick your own centre pair and sample a second pair near each corner.

## How the mouth was built

- **v12** cut out the painted mouth. A ring of 76 points formed paired lip edges. A second mesh began with identical positions for the opening and continued into the cavity. The upper arch stays on the skull. The lower arch and tongue move with the jaw. See [face.py](../reference/face.py) and [express.py](../reference/express.py).
- **v13** replaced the flat tooth strip with eight shaped teeth per arch. The upper central teeth are wider than the lateral teeth. Crown width falls away toward the sides, the edges meet at the shoulders and the surfaces carry an enamel gradient. Dark gaps at every join made the first version look like a picket fence. [mouth13.py](../reference/mouth13.py) also adds smile, grin, laugh, smirk, pout and sad groups. A smile needs lip corners, cheeks and subtle eye narrowing. A grin adds upper lip lift and jaw opening.
- **v15** scaled the actual `jawOpen` position deltas by 1.30 across facial contours, the expression surface, oral lining, lower teeth and tongue. The previous non-vowel poses had their jaw weights divided by that gain. This kept the existing smiles from unintentionally opening wider. The lower lip was paired back to the upper lip with up to 0.11 mm overlap at rest. [violet15.py](../reference/violet15.py) and [close15.py](../reference/close15.py) also coordinate the lip seal, mouth rolls and lining.

For a different model, measure the gap first. Multiply a target only if that target is the limiting factor. Preserve the mouth's complete set of moving surfaces. Changing just the outer lip can leave the old mouth visible behind it. Recheck interpolation between rest and full activation.

### Existing group bindings

The following are VRM 0.x bind weights on a 0–100 scale. Apply bilateral entries to both sides when both targets exist. This table describes the model after the jaw adjustment.

| Group | Jaw | Other contributing targets |
| --- | ---: | --- |
| A | 82 | Stretch 10, upper lip up 9 |
| I | 16.5 | Smile 20, stretch 60 |
| U | 15.5 | Pucker 88 |
| E | 24 | Smile 38, stretch 55, upper lip up 24 |
| O | 49 | Funnel 76 |
| Smile | 0 | Smile 98, cheek squint 56, eye squint 19 |
| Grin | 20 | Smile 100, upper lip up 48, cheek squint 68, eye squint 36 |
| Laugh | 50.77 | Smile 99, upper lip up 47, cheek squint 85, eye squint 76, outer brow up 42 |

## Tune an existing VRM 0.x

Start with `inspect --json`. Find the exact `bindings[].name` and follow each `mesh` and `index` to `meshes[mesh].targets[index]`. A target and expression with the same name may still be different objects. To change only one vowel, save a minimal `speech.json` similar to this example.

```json
{"bindings": [{"expression": "A", "target": "jawOpen", "weight": 70}]}
```

```sh
python tools/vrm_tools.py tune "../avatars/original.vrm" "../avatars/speech.vrm" "../avatars/speech.json"
node verify/check.mjs "../avatars/speech.vrm"
```

The tool edits **all matching existing binds within the named group** so the jaw can move together across meshes. It preserves the binary payload. It cannot add missing geometry, multiply an already maximal target past 100, create a spring chain or change a host's tracker. It rejects binary groups, missing matches, ambiguous targets and unsupported settings. Copy only relevant rows from [tuning.json](../examples/tuning.json). Those example values assume the previously adjusted geometry. Applying the file alone does not reproduce the v15 deformation.

## Close both eyes independently

A white sliver could be a visible eyeball, a gap between lid vertices, or a pale mark baked into the face. Hide the globe in the viewer to distinguish them. Test left, right and simultaneous blinks from below and above. Anatomical left can appear on screen right.

For this character, each eyelid has 33 samples including the shared corners. Move upper and lower edges to a common curved line at full blink. Keep them ahead of the eye sphere through intermediate poses. Copy the upper displacement onto its lower partner with the rest-position difference added and a 0.09 mm interior overlap. Drive the liner with the same deformation. The remaining mark in this case persisted after hiding the sphere, so a narrow region on the makeup atlas received a dark liner repair in [skin14.cpp](../reference/skin14.cpp). A texture repair cannot close an actual geometry gap.

## Arms, garment and neck

Test arms lowered, out to the side and above the head. Compare the displacement of the outer garment against the forearm. Mask the upper torso using the arms-lowered pose and transfer unwanted upper arm, forearm and shoulder influence toward the upper chest. Blend the boundary along the sleeve, keep the actual sleeve free and normalise the strongest four weights. The original case moved only the affected region. See [violet13.py](../reference/violet13.py).

For neckline smearing, freeze the pose. A blurry stripe at rest calls for checking texture resolution, the UV Jacobian and mip padding. A straight stripe that bends only with the arm calls for checking weights. The case's trim and hem are reconstructed from continuous curves on the clothed torso in the arms-lowered pose using [surface13.cpp](../reference/surface13.cpp) and [cloth13.py](../reference/cloth13.py).

A visible neck break can be geometry, weights, normals or baked shading. Group true UV duplicates by their coincident rest positions and test equal trajectories as the head rotates. In this build the central throat blends from upper chest to neck to head. The front transitions earlier under the jaw. Three smoothing passes distribute the change without giving hair joints influence over the throat. The same rest correction is scattered to all seam partners. [neck14.py](../reference/neck14.py) records the exact falloffs. Never merge unrelated surfaces just because they meet in one pose.

## Secondary motion

The following values describe the final VRM 0.x groups. The serialized key **`stiffiness`** uses the legacy spelling. Distances here are metres. Keep the original units and test the actual host integration.

| Group | Stiffness | Drag | Gravity power | Hit radius | Attachment |
| --- | ---: | ---: | ---: | ---: | --- |
| hair00–hair11 | 1.32 | 0.52 | 0.045 | 0.007 | Hair roots and five collider groups |
| BustLeft / BustRight | 0.59 | 0.147 | 0 | 0.009 | Separate upper-chest branches, no collider group |
| Earring | 0.14 | 0.29 | 0.205 | 0.0032 | Charm link and cross, dedicated head colliders |

For the chest branches, the end markers sit 119 mm forward of their parents in the reference rest pose. The maximum transferred local weight is 0.855. The affected skin and fabric move together. A gradual centre blend prevents a sharp divide. Exclude the armpit and upper shoulder before increasing movement.

For the earring, fix both studs to the head. Parent the link pivot at the first stud, then the cross pivot at the end of the link. Add a terminal child at the tip to establish length. Weight the two rigid parts to different joints. Place three small head-relative collision spheres to protect the jaw. The cuff is a different mesh and stays fixed on the upper ear.

To adjust only an existing spring, put `{"springs":[{"comment":"Earring","dragForce":0.32}]}` in a fresh JSON file and use `tune`. Group comments must be present and unique. Change one parameter, then compare a quick turn, abrupt stop and settling time at the same frame rate. Check parentage, weights, collider overlap and whether the host simulates secondary animation if movement is missing. [UniVRM SpringBone guide](https://vrm.dev/en/univrm/springbone/univrm_secondary/).
