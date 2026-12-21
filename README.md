# Build your own 3D VTuber with AI

Bring a drawing, a generated 3D model, an existing VRM or just an idea. Start by deciding what **your character** should do on camera. Find out what the file already supports, build the missing parts and test the result in your app. A working model can pass through this process with no edits.

**[Master guide](docs/master-guide.md)** · [Run the examples](docs/quickstart.md) · [Instructions for an AI assistant](AGENTS.md) · [Diagnose an unfamiliar problem](docs/diagnostics.md)

| Orbit · robot | Fern · fox pilot | Indigo · human |
| --- | --- | --- |
| ![Orbit smiling in the 3D viewer](docs/figures/orbit.jpg) | ![Fern in the viewer with upright ears and an orange muzzle](docs/figures/fern.jpg) | ![Indigo in the viewer with purple hair and a coral collar](docs/figures/indigo.jpg) |
| Test blinks, speech and a smile. | Move the coat and tail. Check what the face can do. | Check a different head shape and limb lengths. |

These are small practice models generated locally from [source code](verify/samples.mjs). A fourth example, a star pin, exercises the item workflow. You can try all four without sharing a file, creating an account or paying for a generator.

## Give this to your AI

Paste this into a new chat. Add the information you know. Attach a private copy of your files if the assistant can work with them and you have permission to share them.

```text
Use https://github.com/billyke2000s/Ai-vtube-model-tools-
Read AGENTS.md and docs/master-guide.md. Help me build my own 3D VTuber.

I have [files or concept]. My target is [app, platform and device].
I want [what the character should do]. Preserve [features I like].

Inspect my inputs. List what already works, what is missing for my goal,
and what needs a visual or device test. Choose a route for this character.
If a feature works, preserve it. If there is no defect, skip repairs.
Use my measurements. Keep originals intact. Build the smallest working
version you can, then test, improve and reopen the exact files I will use.
Show evidence and say which tests are still pending.
```

If the assistant cannot open GitHub, paste the [guide](docs/master-guide.md) and your results. Text and screenshots can guide a diagnosis. Editing a rig requires the files and suitable tools.

## Start with what you have

| Starting material or goal | First useful action |
| --- | --- |
| A sketch, prompt or reference art | [Create and inspect a 3D source](docs/master-guide.md#if-you-only-have-a-picture-or-description) |
| Static mesh, OBJ, FBX or Blender project | [Fit the skeleton and test one joint](docs/master-guide.md#4-establish-the-first-working-export) |
| Skinned GLB with or without motion clips | [Audit the source, inspect the proposed mapping and choose an export route](docs/quickstart.md#build-a-vrm-1-copy-from-a-suitable-glb) |
| Existing VRM or two revisions | [Measure movement and compare coverage](docs/quickstart.md#measure-your-own-points) |
| Creature, mask, mechanical face or separate prop | [Choose controls for this anatomy](docs/master-guide.md#choose-controls-for-this-character) |
| Two different models you want to combine | [Align and evaluate each source](docs/porting.md) |
| An unexpected result or an app-only issue | [Narrow down the first failing stage](docs/diagnostics.md) |
| A good result you want to continue in another chat | [Save a handover](docs/master-guide.md#9-carry-the-result-into-the-next-chat) |

## Look at the moving model

Download the repository with **Code → Download ZIP**, extract it and open a terminal in the folder containing this README. With [Node.js](https://nodejs.org/) and npm installed, run the following commands. We tested Node 24.

```sh
npm ci --prefix verify
node verify/preview.mjs
```

1. Open [the local viewer](http://127.0.0.1:4317/) in a WebGL2 browser. Use **Try an example** or **Open model** for a self-contained GLB or VRM.
2. Choose **Intended use** and **Face checks** to match your design. Expand **Checks and next steps**. The triangle budget is optional.
3. Turn the camera, test available controls and click a surface. **Save views** downloads a six-view PNG. **AI brief** gives you editable text with the evidence for this file.
4. Review the text before sharing. The generated brief omits the filename, author, raw object names and textures. The inspector processes the file locally. Stop the server with Ctrl+C.

![Local viewer showing Fern’s body, coat and tail hints, and the checks suggested for the face](docs/figures/practice.jpg)

## Inspect a model

Use the Node tooling above for file validation, geometry checks and sampled VRM motion. From the same folder, try the following in a second terminal. The demo needs a new folder.

```sh
node verify/doctor.mjs demo practice
node verify/doctor.mjs audit practice/orbit.vrm
node verify/doctor.mjs audit practice/fern.glb --goal avatar --brief
node verify/doctor.mjs compare practice/orbit.glb practice/orbit.vrm
```

[Follow the complete exercise](docs/quickstart.md) to build and test a VRM 1 copy of a compatible skinned GLB. The builder needs a reviewed map. For a static object, rigging or new facial geometry, follow the [editor route](docs/porting.md).

**Python-only route.** Python 3.10 or newer can list the structure of a GLB, VRM 0.x or VRM 1.x without installing npm packages. On Windows, `py -3` can replace `python`. Substitute your private folder in these examples. The detailed inventory can contain names.

```sh
python tools/vrm_tools.py inspect "../avatars/model.glb"
python tools/vrm_tools.py inspect "../avatars/avatar.vrm" --json
```

## Choose the delivery format

Check the [host and version](docs/apps.md) before committing to an exporter. The VRM 1 builder and the VRM 0.x editing tools serve different workflows.

| Desired result | Route |
| --- | --- |
| One ready avatar | Test and distribute the chosen VRM. [Pack one VRM](docs/diagnostics.md#release-checks) if an archive is useful. |
| Changes to existing VRM 0.x control weights or springs | [Tuning and motion tests](docs/motion.md) |
| Fitted pieces switched in a compatible app | [Embedded mesh and expression switches for VRM 0.x](docs/switches.md) |
| Separate tiles in VCam Camera’s Android Accessories tab | [VCam Pro pack](docs/vcam.md) with a base VRM and a separate GLB import per item |

## Worked example · Midnight Violet

![The finished character at rest, smiling and winking, then turned to show the ear and hair](docs/figures/portrait.webp)

The Meshy-labelled GLB supplied the textured character, proportions, body rig and three animation clips. It had no facial morph targets. An earlier VRM provided useful rig data. The moving eyelids, mouth, expressions and secondary movement took additional work. This is one build history. A different source can skip entire stages.

[Compare source and result](docs/master-guide.md#where-meshy-fits) · [Read the build history](docs/build.md) · [Browse the case-specific scripts](reference/README.md)

## More help

[Prompts for each stage](docs/ai-workflow.md) · [Private worksheet](examples/landmarks.md) · [Visual tests](docs/diagnostics.md#fault-isolation) · [Portable checks](docs/quickstart.md#run-the-tests)

The public repository contains code, guides, original procedural examples and selected reference renders. Keep your editable models, texture maps, profiles and camera recordings private unless you decide to publish them.
