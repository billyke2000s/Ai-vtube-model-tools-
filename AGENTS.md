# Using this repository with a creator’s avatar

Read [the master guide](docs/master-guide.md) and choose the path that matches the supplied files. The goal is a working version of the creator’s own character. Midnight Violet is a worked example. The images illustrate the checks to perform.

## Rules for changing this repository

- Midnight Violet is the only character shown here. Keep her pictures at the top of the README.
- Never add demo, sample, practice or placeholder characters, or pictures of them.
- Ask the owner before replacing, moving or removing any picture of her.
- Pull the latest `main` before you start. Never restore the characters removed in `d7ed1c2`.

## First pass

- Establish the requested app, platform, output format, one testable goal and the features to preserve. Use the information already supplied.
- Inspect the original and best previous export separately. For a GLB or VRM use `python tools/vrm_tools.py inspect "path/to/file" --json`. Record the skin, clips, morph targets, VRM expressions and springs independently. An animation clip alone gives no evidence of a working facial control.
- If only screenshots or a brief are available, describe what is visible and choose the next diagnostic check. State which files and utilities you can actually access.
- Keep the originals intact. Use a private work directory, new output names and a brief change log. Check which assets the creator wants to publish before including any in a public change.

## Working on the character

- Use the [worksheet](examples/landmarks.md) for this file’s axes, landmarks, affected surfaces and control names. The scripts in `reference/` contain hard-coded indices for a different scene. Port the algorithm only after measuring the new input. Avoid running the reference replay on an unrelated avatar.
- Isolate the fault in a reproducible pose or camera angle. Compare a neutral pose, the failing pose and a nearby feature that must stay unchanged. Inspect direct expressions before changing tracking or physics.
- Match the package to the requested control. See [individual app controls](docs/apps.md) and [VCam’s separate import flow](docs/vcam.md). Avoid adding loose duplicates to an already dressed avatar.
- Reopen the exported bytes. Compare before and after and test the actual ZIP members. Record file checks, runtime checks and real device results separately. If no camera or target host was available, mark that test pending.
- Run `python tools/strict_check.py "path/to/avatar.vrm"` on the exported VRM before calling it done. If it fails, say so plainly. Use `--mask` only when the creator wants a face that does not move.
- A clean check is not proof of quality. Render the front, side and back, eyes shut, mouth open and an arm raised. Look at those pictures yourself, show them to the creator and say what looks wrong.
- Leave enough detail for another session to repeat the failing view and resume from the last good revision. Use the [handover template](docs/master-guide.md#9-carry-the-result-into-the-next-chat).

## Working on these tools

The portable test commands are `python -m unittest discover -s tests -v` and `node --test verify/brief.test.mjs`. For the optional local viewer run `npm ci --prefix verify` and `node verify/preview.mjs`. Check both a GLB and a VRM when changing inventory logic. Keep the public examples usable without private model files.
