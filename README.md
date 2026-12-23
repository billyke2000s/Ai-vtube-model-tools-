# Build your own 3D VTuber with AI

Use your character, your files and the AI assistant you prefer. This guide takes you from a picture, an AI-generated 3D model or an existing avatar to a **VRM that can blink, speak and move**. It also shows how to fix one problem without losing the parts you like.

**[Read the master guide](docs/master-guide.md)** · [Copy the starter prompt](docs/master-guide.md#1-give-your-assistant-a-useful-starting-point) · [Fix a specific problem](docs/diagnostics.md#fault-isolation) · [Open the local inspector](#look-at-the-moving-model)

![Three views of the example avatar with a relaxed expression, a wink and smile, and a turn showing the ear and hair](docs/figures/portrait.webp)

*Midnight Violet is the worked example. These are renders of the actual avatar. You can follow the guide without her files or an existing rig.*

## Start with what you have

| I have… | My first step |
| --- | --- |
| A picture or character idea | [Make a 3D starting model with Meshy or another tool](docs/master-guide.md#where-meshy-fits) |
| A GLB that walks but cannot talk | [Check the body rig and face separately](docs/master-guide.md#3-read-the-inventory-before-changing-geometry) |
| A mesh with no working rig | [Fit a humanoid and test the first export](docs/master-guide.md#4-establish-the-first-working-export) |
| A VRM that looks wrong or tracks badly | [Test the eyes, mouth, clothing and physics](docs/motion.md) |
| A good-looking model and an older avatar that moves better | [Decide what to keep from each](docs/porting.md) |
| A previous chat that lost track of the changes | [Give the next assistant the last good version and test results](docs/master-guide.md#9-carry-the-result-into-the-next-chat) |

## Give this to your AI

Paste this into ChatGPT, Claude or another assistant. Fill in the brackets and attach your model privately if the assistant can work with files. For a detailed version, use the [full prompt](docs/master-guide.md#1-give-your-assistant-a-useful-starting-point). If your assistant cannot open links, paste the relevant section into the chat.

```text
Help me build my own 3D VTuber using this guide
https://github.com/billyke2000s/Ai-vtube-model-tools-/blob/main/docs/master-guide.md

My target is [app and device]. I have [files]. Keep [details I like].
First fix [one problem and when it happens].

Inspect my files before editing. Tell me what is already rigged, what
drives the eyes and mouth, and what is missing. Use my own measurements.
Work on a copy. Show a matched before and after, reopen the export and
tell me which tests ran and which still need my device.
```

A screenshot can show the symptom. An assistant with access to the model can inspect the cause. The optional viewer below creates a more specific prompt from your file, even if you only want to share text.

## What Meshy contributed in the example

We used an animated **Meshy-labelled GLB** as the visual starting point for Midnight Violet. It supplied the textured character, proportions and body rig. It had three movement clips and zero facial shape keys. An earlier VRM supplied useful humanoid and hand data. Later passes built moving eyelids, lips, teeth, expression controls, hair motion and jewellery.

[Compare the source and result](docs/master-guide.md#where-meshy-fits) · [Read the build history](docs/build.md) · [Browse the case-specific scripts](reference/README.md)

## Optional local tools

Choose **Code → Download ZIP** on GitHub and extract it. Run the commands from the folder containing this README. Keep character files in a separate private folder. The examples use a sibling directory called `avatars`.

### Look at the moving model

With Node.js and npm installed, run the following commands. The tested version was Node 24.

```sh
npm ci --prefix verify
node verify/preview.mjs
```

1. Open [the local viewer](http://127.0.0.1:4317/) in a WebGL2 browser. Select **Open model** and choose a self-contained GLB or VRM.
2. Drag to turn, zoom, and click the problem area. Try **Mesh visibility** or move an expression slider if available.
3. Choose **AI brief**. Add the target app, the first problem and what should stay the same. Review it, then choose **Copy brief** or **Save .txt**.

The viewer reads the model locally. It includes structural counts and an optional surface location in the brief. The filename, author and custom object names stay out of that text. You decide what to share. Stop the server with Ctrl+C.

<details>
<summary>See the inspector with a face selected</summary>

![Avatar inspector showing the face, a clicked triangle and UV, expression switches and the AI brief button](docs/figures/inspector.jpg)

</details>

### Inspect a model

Python 3.10 or later is enough for this route. On Windows you can use `py -3` in place of `python`. Replace the example paths with your own.

```sh
python tools/vrm_tools.py inspect "../avatars/model.glb"
python tools/vrm_tools.py inspect "../avatars/avatar.vrm" --json > "../avatars/report.json"
```

The detailed report includes names and bindings. Check it before sharing. Use the [inventory guide](docs/master-guide.md#3-read-the-inventory-before-changing-geometry) to interpret the results.

### Check it is a real avatar

```sh
python tools/strict_check.py "../avatars/avatar.vrm"
```

This fails a VRM that is built from stretched balls, bends nowhere, or has a missing or fake blink or mouth. Add `--mask` if the face is not meant to move. It cannot judge looks, so a clean result only means the file is ready for someone to look at.

### Make a switch

For a VRM 0.x with a separate mesh named `Hat`, create [a configuration using your own measurements](docs/switches.md#make-a-configuration). Then run the following commands.

```sh
python tools/vrm_tools.py switches "../avatars/avatar.vrm" "../avatars/switched.vrm" "../avatars/hat.json"
node verify/check.mjs "../avatars/switched.vrm" "../avatars/hat.json"
python tools/vrm_tools.py pack "../avatars/switched.vrm" "../avatars/Embedded.zip"
```

### Which ZIP should I make?

| Desired result | Package |
| --- | --- |
| A single fitted avatar with switchable parts | [Embedded](docs/switches.md) contains one VRM. Use a compatible app’s mesh or expression controls. |
| Separate items in VCam Camera’s Android Accessories tab | [VCam](docs/vcam.md) contains a base VRM and one GLB per item. Extract the ZIP, select the base and import each GLB through **Accessories → Add → Files** with Pro. |

For the second route run `python tools/vcam_pack.py "../avatars/switched.vrm" "../avatars/VCam.zip" "../avatars/hat.json"` after checking the [input requirements](docs/vcam.md#input-contract).

## What works on which files

- **GLB and VRM 0.x or 1.x** support inventory and local inspection. The viewer requires embedded assets. Its expression controls depend on the loaded VRM.
- **VRM 0.x** supports [binding and spring adjustments](docs/motion.md), [embedded switches](docs/switches.md) and [separate VCam export](docs/vcam.md) on supported layouts. The single-VRM ZIP command also accepts VRM 1.x.
- **New geometry and rigging** require a suitable editor or a file-capable assistant. The viewer helps diagnose problems. The scripts under `reference/` use one character’s measurements. [Adapt the method](docs/porting.md) before attempting another build.

## More help

[Step-by-step AI prompts](docs/ai-workflow.md) · [Instructions for coding agents](AGENTS.md) · [Private worksheet](examples/landmarks.md) · [Windows and Android setup](docs/apps.md) · [Validation](docs/diagnostics.md#release-checks) · [Example results](docs/build.md#measured-results)

Run `python -m unittest discover -s tests -v` and `node --test verify/brief.test.mjs` to test the portable tools without downloading a character. The public examples include static renders and a viewer screenshot. The model files, original texture maps and personal camera captures stay private.
