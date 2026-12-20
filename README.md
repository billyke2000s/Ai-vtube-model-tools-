# AI VTuber Model Tools

An AI-assisted workflow for turning a textured character into a VRM avatar you can speak, blink and move with. Developed through [billyke2000s](https://github.com/billyke2000s)'s **Midnight Violet** project.

The starting point was an animated GLB with a good likeness and a separate phone VRM with a usable humanoid rig. The hard part was preserving the face and hair while rebuilding the moving surfaces. This repository includes the working code, the measurements that drove each repair and a way to test a different avatar locally.

| What you have | Where to start |
| --- | --- |
| An Android avatar that needs individual **VCam Camera → Accessories** entries | [Build a VCam pack, import the items with Pro and test placement](docs/vcam.md) |
| A VRM with a hat, glasses or jewellery | [Add independent switches inside one file](docs/switches.md) |
| A GLB or VRM with a visual glitch | [Find the exact mesh, triangle and texture pixel](docs/diagnostics.md) |
| A character that barely opens its mouth or deforms at the shoulders | [Tune expression bindings and motion](docs/motion.md) |
| An AI-generated GLB, a rig, or an unrigged model | [Adapt the build to your own topology](docs/porting.md) |
| A VRM ready to stream | [Set up Warudo, VSeeFace or VCam Camera](docs/apps.md) |
| A coding assistant and your own assets | [Use the staged prompts and issue template](docs/ai-workflow.md) |
| An interest in how the original build works | [Read the v12–v18 case study](docs/build.md) and [source map](reference/README.md) |

## Which ZIP should I make?

| Edition | Contents | How to use it |
| --- | --- | --- |
| **VCam** | One base VRM, one GLB per custom accessory and a short guide | Extract first. Import the base through Avatar. With Pro, use **Accessories → Add → Files** once per GLB. [Setup and fit](docs/vcam.md). |
| **Embedded** | One VRM with the set already fitted and weighted | Wear it immediately. Use mesh visibility or binary expressions in a compatible host. [Windows controls](docs/apps.md). |

A VRM hide switch controls geometry inside an avatar. VCam creates custom accessory entries through its own import flow. Adding loose copies on top of the embedded set can hide the effect of the switches.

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

### Build the VCam edition from the same switched file

```sh
python tools/vcam_pack.py "../avatars/switched.vrm" "../avatars/VCam.zip" "../avatars/hat.json"
```

The example yields a base avatar with the hat removed and an independent `Hat.glb`. Include all desired items in the configuration. Review the [geometry requirements and installation checklist](docs/vcam.md) before exporting.

## What works on which files

| Feature | Input | What it does |
| --- | --- | --- |
| `inspect` | Binary glTF 2, VRM 0.x or 1.x | Lists data, including bindings and geometry counts. No edits. |
| Viewer | Self-contained GLB or VRM supported by the bundled loaders | Displays the surface, expressions and mesh switches. No camera capture or live face tracking. |
| `switches` | VRM 0.x with separate, unanimated accessory meshes | Adds one binary hide expression per named mesh. |
| `tune` | VRM 0.x with existing named targets or spring groups | Changes selected weights or spring parameters in a new file. |
| `pack` | Self-contained VRM 0.x or 1.x | Creates a one-avatar ZIP and verifies its contents. |
| `vcam_pack.py` | Switched VRM 0.x, one supported primitive per item | Removes the selected items from a copy of the avatar and exports a separate centred GLB per item. |
| `verify/item.mjs` | Loose GLBs produced by this exporter | Checks structure, loading and centring for each item. |
| `verify/check.mjs` | Embedded VRM with humanoid and expressions | Checks glTF data and runs the model in three-vrm. |
| [Reference build](reference/) | The original private input layouts | Shows how one specific character was rebuilt. Port the landmarks, joints and selection rules before using those steps elsewhere. |

The public tools never need the original avatar. The reference build assumes a pre-existing donor rig. There is no automatic way in these scripts to infer a complete humanoid, hidden anatomy or facial topology from a flat screenshot.

## Regression results for Midnight Violet 18

| Check | Full | Mobile |
| --- | ---: | ---: |
| Embedded triangles | 90,787 | 45,559 |
| VCam base triangles | 74,888 | 38,006 |
| Clip / cuff / choker triangles | 1,901 / 2,548 / 11,450 | 1,007 / 1,344 / 5,202 |
| Embedded meshes / VCam base meshes | 20 / 17 | 20 / 17 |
| Embedded expressions / VCam base expressions | 71 / 68 | 71 / 68 |
| Skin joints / runtime spring joints on both avatars | 94 / 43 | 94 / 43 |
| Embedded combinations exercised | 8 of 8 | 8 of 8 |
| Poses checked for fitted collar clearance | 7 | 7 |
| glTF validator errors / warnings per VRM | 0 / 1 | 0 / 1 |
| glTF validator errors / warnings per loose GLB | 0 / 0 | 0 / 0 |

The single VRM warning concerns the legacy `VRM` extension name. Each base matched the corresponding embedded avatar with all three items hidden from four angles. The collar test checks closure, shape and clearance while the head moves. The loose GLBs matched the respective fitted surfaces in the rest pose. Android placement and tracking are separate on-device checks. [Procedure, results and limits](docs/diagnostics.md#release-checks).

The public tree contains source, examples and documentation. The two private inputs, generated avatars, textures, personal screenshots, recordings and account information stay outside the repo. Use assets you have permission to adapt and preserve their attribution and usage settings.

### Run the portable tests

```sh
python -m unittest discover -s tests -v
```

These use generated data, so anyone can test the editor without downloading a character. See [the reference build](reference/README.md) for the separate native toolchain and motion render.
