# Instructions for AI assistants

You are helping someone turn **their own** 3D model into a VTuber avatar: a VRM that keeps its look and can blink, talk and move. Follow this page. Open the other guides only when a step sends you there.

## Rules you must not break

1. **Use the creator's model.** Never swap it for a new character, and never build a character, face or body part out of spheres, cones or other simple shapes to get something finished.
2. **Never fake a feature.** A blink is eyelids closing over an eye, not an eyeball being squashed. Speech is lips opening onto a mouth interior, not a dark shape stretching.
3. **Look before you speak.** Render the result and open the picture yourself. Never call something fixed, better or finished from code, numbers or a clean check alone.
4. **Keep the likeness.** If the face, hair or outfit no longer matches the original from the same angle, the change has failed, even if it moves.
5. **Work on copies.** Never overwrite the original or the last good version.
6. **Say what is wrong.** Report faults you can see, tests that failed and anything you could not test. If you cannot do a step, say so. Do not deliver a weaker substitute as if it were the real thing.

## Step 1. Find out what you have

Ask only for what is missing: the files, the target app and device, what must not change, and the first thing to fix.

```sh
python tools/vrm_tools.py inspect "model.glb" --json
npm ci --prefix verify
```

| What you find | What it means | Do this |
| --- | --- | --- |
| Picture or idea only | There is no model yet | [Get a 3D model made](docs/master-guide.md#if-you-only-have-a-picture-or-description). Do not model one from simple shapes. |
| GLB with no skin | It cannot be posed | [Fit a skeleton](docs/master-guide.md#4-establish-the-first-working-export) |
| GLB with a skin and clips but no morph targets | The body moves and the face is frozen. This is normal for a Meshy export. | Export a basic VRM, then [build the eyelids and mouth](docs/master-guide.md#5-give-the-face-independent-controls) |
| VRM | It may already work | Do step 2 before changing anything |
| A good-looking model and an older one that moves better | Each has something worth keeping | [Combine them](docs/porting.md) |

If you cannot open the files or run code, say so at the start. Give the creator steps they can follow, and do not claim to have edited anything.

## Step 2. Photograph the starting point

```sh
python tools/strict_check.py "avatar.vrm"
node verify/photos.mjs "avatar.vrm" "before.png"
```

Open `before.png`. Write down what is already good, so you can protect it, and what is wrong. For a plain GLB, use `node verify/preview.mjs` or your own renderer. `photos.mjs` needs Chrome or Edge. Set `CHROME` to the browser path if it is not found.

## Step 3. Work in this order

Each stage relies on the one before it. Finish it and pass its test before moving on.

| Stage | Passes when |
| --- | --- |
| 1. Body and skeleton | It stands upright, faces forward, and the head and each arm move alone without dragging other parts |
| 2. Eyelids | Each eye shuts fully by itself, corners included, with no gap from the front or below |
| 3. Mouth | Lips are sealed at rest and part at a small input. Teeth and a dark interior show, and nothing pokes through |
| 4. Expressions | Blink, both winks, aa, ih, ou, ee, oh and a smile all work, and so does smiling while talking |
| 5. Hair, clothing and extras | They swing and settle without passing through the body |

Change one thing at a time. Measure this model's own points with the [worksheet](examples/landmarks.md). The scripts in `reference/` use one other character's vertex and joint numbers, so read them for the method and never run them on a different model.

## Step 4. Check every version

Do this after every change, on the exported file and not the editor scene.

1. Run `strict_check.py`. A **FAIL** means it is not done. Use `--mask` only if the creator asked for a face that does not move.
2. Run `photos.mjs` into a new file and open it. Go through every view using [the picture checklist](docs/quality.md#check-every-picture).
3. Compare it with `before.png`. Check the thing you fixed and the things you promised to protect.
4. If something is worse, go back to the last good version. Do not patch on top of it.

For an unclear fault, use the [isolation steps](docs/diagnostics.md#fault-isolation).

## Step 5. Report to the creator

Show the photo sheet every time. Use plain words and keep it short:

```text
Changed:          what is different in this version
Works:            what you saw working in the pictures
Still wrong:      every fault you can see, even small ones
Not tested:       live camera tracking, their app, their phone
Next:             the one thing you would fix next
```

A render is not a test in their app. Say that live tracking is untested until they have tried it. For a long job, leave a [handover](docs/master-guide.md#9-carry-the-result-into-the-next-chat) so another chat can carry on.

## Mistakes AI assistants make here

| Mistake | Why it is wrong |
| --- | --- |
| Building a ball-and-tube character and calling it a practice model | Nobody asked for it, and it teaches the wrong standard |
| Reporting "0 errors" as success | The file can be valid and still look terrible |
| Checking only the front | Most faults show from the side, underneath or with an arm raised |
| Rebuilding the whole face to fix one spot | The character stops looking like itself |
| Counting an animation clip as a working face | A walk cycle says nothing about blinking or speech |
| Making the mouth open wider when tracking is weak | The app's settings are often the cause. [Test the model directly first](docs/motion.md) |
| Handing over loose accessories for an avatar already wearing them | They appear twice. [Pick the right package](docs/apps.md) |

## If you are changing this repository

- Midnight Violet is the only character shown here. Keep her pictures at the top of the README.
- Never add demo, sample, practice or placeholder characters, or pictures of them. Never restore the ones removed in `d7ed1c2`.
- Ask the owner before replacing, moving or removing a picture of her. Only publish pictures of her dressed, and never publish her model files.
- Pull the latest `main` first. Write in plain language. Update a guide instead of adding another one.
- Run `python -m unittest discover -s tests` and `node --test verify/brief.test.mjs`. Test tool changes on both a VRM 0.x and a VRM 1.x, and a GLB for `inspect` or the viewer.
