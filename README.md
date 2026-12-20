# AI VTuber Model Tools

An AI-assisted workflow for turning a textured character into a VRM avatar you can speak, blink and move with. Developed through [billyke2000s](https://github.com/billyke2000s)'s **Midnight Violet** project.

The starting point was an animated GLB with a good likeness and a separate phone VRM with a usable humanoid rig. The hard part was preserving the face and hair while rebuilding the moving surfaces. This repository includes the working code, the measurements that drove each repair and a way to test a different avatar locally.

| What you have | Where to start |
| --- | --- |
| A VRM with a hat, glasses or jewellery | [Add independent switches inside one file](docs/switches.md) |
| A GLB or VRM with a visual glitch | [Find the exact mesh, triangle and texture pixel](docs/diagnostics.md) |
| A character that barely opens its mouth or deforms at the shoulders | [Tune expression bindings and motion](docs/motion.md) |
| An AI-generated GLB, a rig, or an unrigged model | [Adapt the build to your own topology](docs/porting.md) |
| A VRM ready to stream | [Set up Warudo, VSeeFace or VCam Camera](docs/apps.md) |
| A coding assistant and your own assets | [Use the staged prompts and issue template](docs/ai-workflow.md) |
| An interest in how the original build works | [Read the v12–v17 case study](docs/build.md) and [source map](reference/README.md) |

## Try your file in five minutes

Download the repository with **Code → Download ZIP** and extract it. Open a terminal in the folder containing this README. Keep your models in a separate, private directory. The examples below use a sibling folder called `avatars`. Replace the sample paths with your own.

### Inspect a model

Python 3.10 or later is enough for the [file tools](tools/vrm_tools.py). On Windows, substitute `py -3` for `python` if needed.

```sh
python tools/vrm_tools.py inspect "../avatars/my-model.vrm"
python tools/vrm_tools.py inspect "../avatars/my-model.vrm" --json > ../avatars/report.json
```

Read the format first, then the mesh names, joint names, target names, expression bindings and spring groups. The JSON report may contain your own identifiers. Keep it local until you have checked it.

### Look at the moving model

With Node.js and npm installed, run these two commands. The tested version was Node 24.

```sh
npm ci --prefix verify
node verify/preview.mjs
```

Open [the local viewer](http://127.0.0.1:4317/), choose **Open model**, and select an unpacked, self-contained VRM or GLB. Drag to orbit, zoom to the problem area and click it. Try the expression sliders, binary switches and **Mesh visibility** list. The viewer loads the file in your browser. Its server listens on the loopback address and serves a fixed list of viewer files. Press Ctrl+C in the terminal to stop it.

### Make a switch

If the inspector shows a separate rigid mesh called `Hat`, create a JSON file using [this recipe](docs/switches.md#make-a-configuration). Pick a point **inside your model's head** in the hat's rest coordinates. Then run the following commands.

```sh
python tools/vrm_tools.py switches "../avatars/my-model.vrm" "../avatars/switched.vrm" "../avatars/hat.json"
node verify/check.mjs "../avatars/switched.vrm" "../avatars/hat.json"
python tools/vrm_tools.py pack "../avatars/switched.vrm" "../avatars/switched.zip"
```

Reopen `switched.vrm` in the viewer. Check `HideHat` and watch just the hat disappear. The ZIP contains the avatar at its root. You can give that one file to the host. Configurations stay on your editing machine.

## What works on which files

| Feature | Input | What it does |
| --- | --- | --- |
| `inspect` | Binary glTF 2, VRM 0.x or 1.x | Lists data, including bindings and geometry counts. No edits. |
| Viewer | Self-contained GLB or VRM supported by the bundled loaders | Displays the surface, expressions and mesh switches. No camera capture or live face tracking. |
| `switches` | VRM 0.x with separate, unanimated accessory meshes | Adds one binary hide expression per named mesh. |
| `tune` | VRM 0.x with existing named targets or spring groups | Changes selected weights or spring parameters in a new file. |
| `pack` | Self-contained VRM 0.x or 1.x | Creates a one-avatar ZIP and verifies its contents. |
| `verify/check.mjs` | Embedded VRM with humanoid and expressions | Checks glTF data and runs the model in three-vrm. |
| [Reference build](reference/) | The original private input layouts | Shows how one specific character was rebuilt. Port the landmarks, joints and selection rules before using those steps elsewhere. |

The public tools never need the original avatar. The reference build assumes a pre-existing donor rig. There is no automatic way in these scripts to infer a complete humanoid, hidden anatomy or facial topology from a flat screenshot.

## Regression results for Midnight Violet 17

| Check | Full | Mobile |
| --- | ---: | ---: |
| Triangles | 88,274 | 44,314 |
| Meshes / embedded images | 20 / 8 | 20 / 8 |
| Skin joints / runtime spring joints | 94 / 43 | 94 / 43 |
| Expression groups | 71 | 71 |
| Accessory combinations exercised | 8 of 8 | 8 of 8 |
| glTF validator errors / warnings | 0 / 1 | 0 / 1 |

The warning concerns the legacy `VRM` extension name. The glTF validator cannot validate the contents of that extension. We also loaded both avatars in three-vrm, compared switch results against true mesh hiding, tested the neck under rotation, checked both eyes during blinks and checked the mouth seam under every expression. [Test procedure, limits and expected results](docs/diagnostics.md#release-checks).

The public tree contains source, examples and documentation. The two private inputs, generated avatars, textures, personal screenshots, recordings and account information stay outside the repo. Use assets you have permission to adapt and preserve their attribution and usage settings.

### Run the portable tests

```sh
python -m unittest discover -s tests -v
```

These use generated data, so anyone can test the editor without downloading a character. See [the reference build](reference/README.md) for the separate native toolchain and motion render.
