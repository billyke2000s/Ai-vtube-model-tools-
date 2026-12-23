![Midnight Violet beside the title AI VTuber Model Tools](docs/figures/banner.webp)

# Build your own 3D VTuber with AI

AI model generators can make a great-looking character, but the face is usually frozen. This repo helps you and your AI assistant turn that model into a **VRM avatar that blinks, talks, smiles and moves**.

**[Start here](#start-here)** · [Full guide](docs/master-guide.md) · [What good looks like](docs/quality.md) · [Fix a problem](docs/diagnostics.md#fault-isolation) · [AI assistants read this](AGENTS.md)

## Meet Midnight Violet

<img align="right" width="330" src="docs/figures/talking.webp" alt="Looping clip of Midnight Violet blinking, talking, smiling and winking">

She started as a model from [Meshy](https://www.meshy.ai/) with a painted-on face that could not move. Everything you see moving here was added afterwards:

- eyelids that close, one at a time or together
- lips that open, with teeth and a tongue behind them
- smiles, grins, pouts and speech shapes
- hair and an earring that swing
- a hair clip, ear cuff and choker you can switch off

These are pictures of the real avatar, not concept art. Her model files are private, but [how she was built](docs/build.md) is all here.

<br clear="right">

![Six faces: relaxed, wink, grin, laugh, pout and talking](docs/figures/expressions.webp)

![Full body from the front, three-quarter view, back and waving](docs/figures/turnaround.webp)

**Before and after.** The Meshy model is on the left and the finished avatar is on the right.

![Midnight Violet as supplied by Meshy, then finished, from the same angle](docs/figures/source.webp)

## Start here

1. **Get a 3D model.** Use a GLB or VRM you already have, or [make one from a picture](docs/master-guide.md#if-you-only-have-a-picture-or-description).
2. **Open an AI assistant that can work with files and run code.** Use the strongest one you have. This is hard work for an AI, and a chat that can only talk cannot edit a model.
3. **Attach your model, paste this and fill in the brackets.**

```text
Help me turn my 3D model into a VTuber avatar.
Use this repo: https://github.com/billyke2000s/Ai-vtube-model-tools-
Read AGENTS.md first and follow it, then docs/quality.md.

My files: [what you are attaching]
My VTuber app and device: [for example VCam Camera on Android]
Keep these exactly as they are: [face, hair, outfit]
Fix or add this first: [one thing]

Use my model. Never replace it with a new character made of simple shapes.
Work on a copy. After each change, run the strict check, take the photo
sheet, look at it yourself and show it to me. Tell me what still looks wrong.
```

**Expect to go back and forth.** Midnight Violet took many versions. Fix one thing at a time and keep every version that works.

## Find what you need

| I want to | Go to |
| --- | --- |
| Build an avatar from start to finish | [Full guide](docs/master-guide.md) |
| Know if my model is any good | [What good looks like](docs/quality.md) |
| Fix something that looks wrong | [Troubleshooting](docs/diagnostics.md#fault-isolation) |
| Improve blinking, speech or hair movement | [Motion](docs/motion.md) |
| Give my AI a prompt for one job | [Prompts](docs/ai-workflow.md) |
| Turn accessories on and off | [Switches](docs/switches.md) |
| Use separate accessories in VCam Camera on Android | [VCam](docs/vcam.md) |
| Set up Warudo, VSeeFace or VCam | [Apps](docs/apps.md) |
| Combine a good-looking model with a better rig | [Porting](docs/porting.md) |

## The tools

Choose **Code → Download ZIP**, extract it and run these from the folder containing this README. Keep your models in a separate private folder. The examples use one called `avatars` next to this folder. Your files stay on your computer, and the original model is never changed.

You need [Python](https://www.python.org/) 3.10 or later. On Windows you can type `py -3` instead of `python`. The `node` commands also need [Node.js](https://nodejs.org/), with `npm ci --prefix verify` run once.

### Check it is a real avatar

```sh
python tools/strict_check.py "../avatars/avatar.vrm"
```

This fails a VRM that is built from stretched balls, bends nowhere, or has a missing or fake blink or mouth. Add `--mask` if the face is not meant to move. It cannot judge looks, so a clean result only means the file is ready for someone to look at.

### Take the photo sheet

```sh
node verify/photos.mjs "../avatars/avatar.vrm" "../avatars/sheet.png"
```

One picture with 16 views: every side, a raised arm, a bent knee, eyes shut, a wink and an open mouth. It uses the Chrome or Edge you already have. Add `--face` for the face only.

### Look at the moving model

```sh
node verify/preview.mjs
```

Open [the local viewer](http://127.0.0.1:4317/) and choose **Open model**. Turn the model, click a problem or move an expression slider. **AI brief** writes a description you can paste into a chat, without file, author or object names. Press Ctrl+C to stop.

### Inspect a model

```sh
python tools/vrm_tools.py inspect "../avatars/model.glb"
```

This lists what is inside a GLB or VRM. Add `--json` for the full report, which includes names, so check it before sharing.

### What works on which files

| Tool | GLB | VRM 0.x | VRM 1.x |
| --- | --- | --- | --- |
| Viewer and `inspect` | Yes | Yes | Yes |
| Strict check and photo sheet | No | Yes | Yes |
| One-model ZIP (`pack`) | No | Yes | Yes |
| [Switches](docs/switches.md) and [tuning](docs/motion.md) | No | Yes | No |
| [VCam accessory pack](docs/vcam.md) | No | Yes | No |

**These tools check and adjust avatars. They do not make one by themselves.** Your AI, or you in a 3D editor, still builds the eyelids, mouth and rig. The scripts in [reference](reference/README.md) are the ones used on Midnight Violet. They are there to learn from and will not run on a different model.
