# Build a 3D VTuber with an AI assistant

[Home](../README.md) · [AI workflow](ai-workflow.md) · [Practical exercise](quickstart.md) · [Local inspector](../README.md#look-at-the-moving-model) · [Worked example](build.md)

**Start with the performance you want.** An expressive singer, a masked pilot, a talking fox and a static desk companion need different controls. A character you like may already work. First establish which parts to keep, which to build and which still need a test.

**New to 3D?** Try the [practice models](quickstart.md). They run locally, include a complete GLB-to-VRM exercise and need no files from the worked example. If you use an AI that can run code, give it the [agent instructions](../AGENTS.md) and your goal.

## Choose controls for this character

| Performance | First useful test | A sensible design decision |
| --- | --- | --- |
| Talking humanoid | Compare a soft syllable, a held vowel and a blink while turning. | Preserve working eye and lip shapes. Add only the missing movements the tracker can send. |
| Visor or animated display | Trigger one visible state and one voice response. | A material change or graphic shape can convey speech without a jaw, teeth or lips. Test whether the host supports the effect. |
| Fur, muzzle, long ears or wings | Compare a side view at rest and during the intended movement. | Measure muzzle depth or wing clearance. Keep ear and tail controls separate from facial speech. |
| Masked or deliberately silent avatar | Test head tracking, gaze, gesture or a deliberate cue. | An immobile mouth can be a design choice. Record that intent in the brief. |
| Quadruped or nonhuman skeleton | Verify that the intended app can drive the skeleton before building detail. | Choose a compatible custom rig or a deliberately designed humanoid proxy. Never assign random bones to satisfy an importer. |
| Removable item | Fit the pivot to a moving anchor and observe one turn and stop. | A rigid prop can be complete with no face or limb rig. Test item import in its actual host. |

Pick one **pass condition** and one **protected feature**. For example, “The wing tips stay clear of the backpack in a full flap, and the folded silhouette stays the same.” If the file already passes, record that and move on. If the behaviour is unknown, run the smallest test that can decide it. If it fails, keep a reproducible view and change one cause at a time.

## 1. Give your assistant a useful starting point

A coding assistant with file access can inspect geometry, run scripts and check exports. In a text-only chat, paste the measurements and ask for instructions you can carry out in a 3D editor. Either way, keep an untouched original. An earlier avatar that moves well can be useful even when it looks wrong.

**Copy this into a new chat.** Replace the brackets. Attach the relevant files privately if your assistant supports them. If it cannot read GitHub, attach this Markdown file or paste the applicable sections.

```text
Help me build or repair my own 3D VTuber. Use this guide
https://github.com/billyke2000s/Ai-vtube-model-tools-/blob/main/docs/master-guide.md

My target app, platform and version are [fill in].
I have [image, GLB, VRM, Blender project, optional older working rig].
Keep [face shape, makeup, hair, outfit, proportions or controls I like].
My first success condition is [what should happen during which action].

Read AGENTS.md. Inspect my actual files and run the relevant local checks
if available. Identify evidence for each goal, including custom mechanisms.
Separate proven behaviour, name-based guesses and untested features.
Suggest what to keep, build or test. Skip unrelated repairs.
Use my own landmarks. Keep the original intact and work on a new copy.

If you can edit, build a minimal working pass, reopen the export and
compare matching views. Iterate on failures. Check an unaffected feature too.
If you only have screenshots, tell me the smallest next test that will
distinguish the likely causes. Keep a short log for the next chat.
Separate actual test results from anything still needing my camera or app.
```

**Optional shortcut.** Open the [local inspector](../README.md#look-at-the-moving-model). Choose an intended use, inspect **Checks and next steps** and optionally click a surface. **AI brief** includes the workflow, target hints, binding categories, suggested tests and numeric pick. Add your goal, target app and protected details. Review the text before copying it. A brief gives the assistant evidence for a diagnosis. To edit the model it still needs access to the asset or an editor you control.

## 2. Decide what you have

| Your starting point | What to do first | Move on once you can show |
| --- | --- | --- |
| A description or reference art | Generate or model the character in 3D. Use a neutral expression and separate the arms from the torso in the reference. | Front, side and back views of a textured model |
| A mesh with no working skeleton | Fit and weight a humanoid rig in a 3D editor or try an auto-rigger on a copy. | One bent elbow and a turning head that move the intended surfaces |
| A rigged humanoid GLB with a working face | [Inspect and review the GLB mapping](quickstart.md#review-your-own-mapping) for a VRM 1 target, or use an appropriate exporter. | A reloaded humanoid whose controls move the right surfaces |
| An existing avatar with no known defect | Run a baseline, verify the intended performance and skip speculative changes. | Same revision performing the goal in the target app |
| A GLB that plays an animation | Inspect the rig and check the face separately. Identify which bones and targets exist. | An inventory distinguishing body animation, facial motion and VRM mapping |
| A working VRM with a specific defect | Reproduce that defect before rebuilding anything. Keep a copy that still tracks. | A failing view and one view that must remain unchanged |
| A good-looking mesh plus an older VRM | Align the two rest poses. List which visual and movement features to keep from each. | A side-by-side comparison with matching scale, camera and orientation |

**A second avatar is optional.** If you have only one model, fit the rig to that model and build the missing controls there. For FBX, OBJ or a Blender scene, keep your editable project and export a self-contained binary GLB for inspection. Check the maps and rig after conversion. The tools here read binary GLB and VRM files.

### If you only have a picture or description

Pick a front view where you can see the face, wrists and feet. A second view helps clarify the depth of the hair, ears and clothing. If your generator takes a text prompt, describe the character first and add practical pose and construction details. For example, adapt this request to your own design.

```text
Create a full-body 3D character based on [my character description].
Preserve [specific features]. Use a neutral expression with open eyes,
a relaxed closed mouth and a clear view of the face. Use a symmetrical
A-pose, hands clear of the hips and feet slightly apart. Keep hair
clear of the shoulders where possible. Use even light and no props
or scenery. I will be rigging this character for live tracking.
```

Orbit the result before paying for more detail or spending time on the rig. Look for fused fingers, arms joined to clothing, a hidden second face, holes behind the ears and hair merged into the shoulders. A prompt can suggest separation. Only inspection of the actual mesh confirms it. If the basic silhouette is wrong, fix it at this stage.

### Where Meshy fits

[Meshy](https://www.meshy.ai/) is one way to generate a 3D starting mesh or rig an existing one. If you use it, save the highest-quality textured model before reducing the mesh. Keep a neutral copy alongside any animated export. Follow Meshy’s [rigging instructions](https://help.meshy.ai/en/articles/16231707-how-to-create-3d-animation-with-auto-rigging) and [format guide](https://help.meshy.ai/en/articles/9991884-what-3d-file-formats-does-meshy-support-full-export-list). Another modelling tool can supply the same starting material.

![Same three-quarter view of Midnight Violet in the supplied textured GLB on the left and the final VRM on the right](figures/source.webp)

*Example only. Left is the Meshy-labelled GLB. Right is the finished VRM. The cameras match. Compare the jawline, bob and makeup before looking at the new moving features.*

In this build we took the character’s appearance, source textures, proportions and many joint positions from the animated GLB. Its 28 joints could play running and walking clips. Its mesh had **zero morph targets**. The older VRM helped with hands, humanoid mapping and existing controls. We built moving eyelids, a mouth with an interior, expression bindings and secondary movement in later passes. The [case study](build.md) shows exactly which parts came from which file. Your file may already have some of them.

## 3. Read the inventory before changing geometry

A **mesh** is a surface. A **skin** tells vertices how strongly to follow each joint. A **morph target** or **shape key** stores a shape change such as closing an eyelid. A **VRM expression** connects a named control to the changes it should drive. A **host** is the app that loads your avatar and controls it while you perform.

Run the [local audit](quickstart.md#2-read-the-results-before-editing), choose **AI brief** in the viewer or use the [Python inspector](../README.md#inspect-a-model). Inspect each source separately. If the purpose is unclear, leave it open. Distinguish a declared feature from a feature that moves the right surface.

| Feature | Evidence | Decision | Test to pass |
| --- | --- | --- | --- |
| Example body | Head and arm move separately in a reloaded file. | Keep the existing rig. | Repeat after any facial edit. |
| Example face | Two raw controls move fabric and a tail. | Check alternate face controls. Build speech only if requested and absent. | Open and close the muzzle on cue without moving the coat. |
| Example accessory | No accessory requested. | Skip this stage. | None needed. |

Replace these rows with your character’s requirements. Record both what works and what is still unknown.

### Interpret the evidence

| Observation | What it tells you | Next check |
| --- | --- | --- |
| A walking animation plays | The file contains a motion sequence. | Can the eyelids and lips move independently? |
| No skinned mesh nodes | The file declares no mesh node using a skin. | Check for rigid parts, morph animation or a missing armature export. |
| Zero primitives with morph targets | No vertex shape changes are listed. | Check for bone-driven eyelids or jaw and inspect the plain surface under the texture. |
| Shape keys exist but there are no VRM expressions | Deformations may be usable. | Move each relevant shape in the editor, then connect it to the desired control. |
| The viewer slider works but the camera does very little | The model responds to a direct input. | Test the app’s selected input, calibration and mapping before exaggerating the shape. |
| The character looks right only from the front | A hidden surface, pose or texture may be wrong. | Orbit under the chin, behind the ears and around the shoulders. |

Keep a [private worksheet](../examples/landmarks.md) with the units, bone names, rest pose and the specific surface you are changing. A triangle number from someone else’s file has no useful meaning on yours.

## 4. Establish the first working export

Choose the VRM version supported by your target app. Keep a working VRM 1.x project in that format when the host supports it. The switch, tuning and VCam packaging scripts here edit VRM 0.x. The viewer and inventory support both versions.

**Already rigged and skinned?** If you can verify the neutral T-pose, +Z forward, supported GLB layout and a VRM 1 host, try the [reviewed builder](quickstart.md#build-a-vrm-1-copy-from-a-suitable-glb). Otherwise use a VRM-aware editor. A host that needs VRM 0.x requires its own compatible export.

One route uses [Blender with the VRM Add-on](https://vrm-addon-for-blender.info/en-us/create-humanoid-vrm-from-scratch/). Other VRM-aware editors can do the same job.

1. Import the model and save an editable copy. Disable playback and check the neutral pose. Match the head height, shoulder width and feet to your references.
2. Open the armature. Fit missing bones and map the hips, spine, head and left and right limbs to the corresponding humanoid slots. Check the rest pose against the exporter’s requirements. On a static mesh, apply initial weights and correct them by posing the model.
3. Turn only the head. Raise only one arm. If the face pulls the collar or the hand moves the torso, inspect the weights before adding physics. Look underneath each joint.
4. Set the intended material, metadata and usage settings. In Blender choose **File → Export → VRM (.vrm)**. Resolve exporter errors. Save a new revision, reopen it and try loading it in the target app.

**Pass check.** The exported character is upright, faces the right way, keeps the intended scale and colours, and responds to an isolated head turn and arm movement. For alignment, weight transfer and the T-pose, see the [rigging walkthrough](porting.md) and [VRM format overview](https://vrm.dev/en/vrm/vrm_features/).

## 5. Give the face independent controls

First establish whether the character needs a moving face. In the inspector choose **Face checks** to match your design. A masked performance can use eyes alone. An animated screen can switch texture states. For speech without visible lips, test the intended cue directly. Skip this section for a design without face controls.

For a sculpted humanoid face, work on a copy with materials disabled briefly. An eye painted on the cheek still looks like an eye in a normal render. The untextured view shows whether there are actual lids and an opening behind them.

1. **Eyelids.** Move one blink target at a time. Where the face is fused, build or reshape upper and lower lid edges and put an eye surface behind them. Make the edges meet at both corners. Test partial closure, full closure and a downward camera angle.
2. **Lips.** Look for separate upper and lower edges. If missing, build a rim and recessed mouth interior. Keep upper teeth attached to the skull. Move lower teeth and tongue with the jaw. Test a small opening before a wide one.
3. **Expression bindings.** Connect the working shapes to the blink, vowel and emotion controls the app reads. In VRM 0.x, vowels often appear as A, I, U, E and O. A runtime may display aa, ih, ou, ee and oh. Confirm the mappings by moving each control.
4. **Combinations.** Try smiling while speaking, blinking during a head turn and closing the lips after a vowel. If there is a jaw-close combination, test it explicitly. Check that the mouth cavity follows the outer edge.

![The same mouth at 0, 10, 50 and 100 percent jaw opening, from closed lips to a wide open jaw](figures/jaw.webp)

*On the example model the first 10% already reveals the teeth. These are direct model inputs. They do not measure camera accuracy or set a universal target for your character.*

Ask the assistant to measure both corners and the centre at **0, 10, 25, 50, 75 and 100%**. If the export responds smoothly but a held syllable jumps in the app, test one tracking source at a time. See [speech, blinks and motion](motion.md).

If you can pick the relevant vertices on a VRM, use [two-point measurement](quickstart.md#measure-your-own-points) to compare the same pair under a control and a combination. For a display face, check the actual pixels or graphic states instead.

## 6. Fix a defect without losing the likeness

Skip this section if the goal passes. For any unfamiliar symptom, start with the [general isolation procedure](diagnostics.md#fault-isolation). Give the assistant one bad view and one protected view. Ask it to recreate both with the same lens, pose and light. Use this order when the cause is unclear.

| Test | If the defect changes | Investigate |
| --- | --- | --- |
| Remove the material temporarily | The patch disappears | UVs, texture borders or a shared atlas |
| Hide one mesh | A dark hole or second surface appears | Overlapping layers, missing geometry or an incomplete join |
| Reset to neutral | The defect disappears | Weights, joint transforms or active shape keys |
| Turn off physics | The defect stops after a quick turn | Spring roots, colliders, damping or the wrong attachment |
| Compare standard and mobile exports | Only the smaller export breaks | Texture reduction, lost edge loops or changed vertex order |

![A skin-coloured triangle on the inner edge of the hair in the first render, gone in the second](figures/hair.webp)

*The patch next to the lips sat on a surface named Facial contours. Choosing a mesh by its name alone would have missed it. [Follow the actual repair](diagnostics.md#worked-example-with-a-skin-coloured-lock-of-hair).*

When the fix passes, record what changed and keep a named export. If it fails, restore that last good copy before trying a different explanation.

## 7. Add motion and wardrobe controls

Skip optional additions unless they serve the performance. For an appendage, give the root a stable attachment and test its full range before adding secondary motion. Anchor hair or jewellery to the right joint. For a dangling piece, keep the stud fixed, weight a moving chain beneath it and add secondary motion. Turn quickly, stop and watch the tip settle. Check the same movement with physics off. For clothing, lift an arm and examine the armpit, sleeve and nearby fabric together.

Choose how the person will remove an accessory **before** packaging it.

| Desired control | Deliverable | What to verify |
| --- | --- | --- |
| Mesh toggle or expression hotkey in a compatible host | [Embedded VRM](switches.md) | Each item disappears independently and the surface beneath it remains intact. |
| A tile in VCam Camera’s Accessories tab | [VCam Pro pack](vcam.md) | Import the base, then each GLB. Test placement on the intended device. |
| A fitted piece that bends with the neck | Skinned geometry inside the VRM | Nod and rotate. A loose item follows the host attachment and may move differently. |

For both editions, compare the bare base against the complete avatar with all selected pieces hidden. Then restore each piece on its own. [Host instructions](apps.md) cover the differences between Warudo, VSeeFace and VCam Camera.

## 8. Test the exact file you will use

Open the exact deliverable. For an archive, extract it into an empty folder and open its contents. [Compare revisions](quickstart.md#compare-and-deliver) and check that a disappearing warning reflects the intended change. A successful editor preview can hide missing textures, missing expression bindings or an old model in the app cache.

- **File check.** Inspect the exported format, missing resources, triangle counts, expression names and springs. Check [validation results](diagnostics.md#release-checks).
- **Movement check.** Recreate the same views and poses on the exported bytes. Test the previous defect and a nearby area that should have stayed the same.
- **Device check.** Record a neutral face, soft syllable, held vowel, smile, two winks, slow turn, quick stop and overhead wave. Reopen the app and check what it remembered. Record the app and version actually tested.

For a mobile build, reduce static areas first. Check the original and reduced hair edges, lip seal and blink corners side by side. Measure responsiveness on the device. Preserve the full-resolution master.

## 9. Carry the result into the next chat

Save this next to the last good export. Fill in only what you know.

```text
Goal and target app
Files and roles of each
Last working revision and editable source
Features to preserve
Next desired behaviour or remaining issue, if any
Which pose, control value and camera angle show it
What changed last and what was measured
Checks passed on disk, in the viewer and on device
Untested behaviour and next smallest useful test
```

For your next message, use a [stage-specific prompt](ai-workflow.md). The [code and build history](build.md) are available when a specific step needs more detail.
