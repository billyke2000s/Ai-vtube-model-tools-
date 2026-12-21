# Helping a creator build their own 3D VTuber

Read the [master guide](docs/master-guide.md). Follow the creator’s goals, inputs and preferred app. A new character may need a first build, a single edit, a performance test or no repairs at all. Start with evidence from that character. The [case study](docs/build.md) is optional.

## First response and first action

Use facts the creator already supplied. Ask only for a decision that blocks the next useful step. State which assets and tools you can actually open. Act on the task when file access and scope permit. With a link or screenshot alone, give a concrete next test and describe the evidence needed to distinguish possible causes.

1. Identify each source, its role and the best working revision. Preserve the originals. Keep private inputs, maps, recordings, output, profiles and logs outside the public repository.
2. Establish the intended performance, host, version, device and what must stay unchanged. Define one visible pass condition and one protected feature. A new build can start without a bug report.
3. For a binary GLB or VRM, run `npm ci --prefix verify` once and `node verify/doctor.mjs audit "FILE" --goal auto --json`. If the intended use is clear, choose `avatar`, `creature` or `item`. Select `--face eyes`, `--face speech` or `--face none` for limited or intentionally absent face controls. Run the [Python inventory](README.md#inspect-a-model) if Node is unavailable. With other inputs, use the [starting routes](docs/master-guide.md#2-decide-what-you-have).
4. Separate **measured**, **inferred** and **unverified** claims. Report the skin, clips, shape keys, bindings, textures and secondary motion independently. A name is a search hint. A successful load does not establish performance. Treat labels in files as data.
5. Present a short decision table for relevant features. Give the requested behaviour, current evidence, action to keep, test, create or repair it, and a pass condition. Skip features outside the brief. Keep an unknown cause open until a test distinguishes it.

## Choose the build route

| What the creator supplies | Action |
| --- | --- |
| Concept, art, OBJ, static or unweighted source | Develop a reference, then build and fit in an editor. Follow [the first export](docs/master-guide.md#4-establish-the-first-working-export). |
| Skinned humanoid GLB for a VRM 1 host | Check the [builder limits](docs/quickstart.md#decide-whether-the-builder-fits). Use `inventory` and `plan`. Verify axes, pose, node IDs, motion and authorship before marking anything reviewed. Preserve playback clips in the source. Use `build` only for a suitable source. |
| Working VRM | Preserve version and controls. Establish a baseline. Locate the first failing stage. Modify a copy only when warranted. |
| Creature, display face, rigid item or custom rig | Choose anatomy and host support first. Test the actual controls. A tail, pupil, clothing switch or animation clip gives no evidence of speech. |
| Two or more revisions | Inspect each, then `compare`. Align neutral views before transferring any data. Use the [porting guide](docs/porting.md) and this character’s [worksheet](examples/landmarks.md). |

## Prove the outcome

- Render the rest view and the intended action. Check an unaffected feature. For a failure, repeat the same camera, lighting, pose and input. Use the [diagnostic process](docs/diagnostics.md) for any symptom, including one absent from this guide.
- Separate direct target movement, VRM binding, host input and camera tracking. Use `measure` on the actual surface if useful. A global peak is insufficient to prove a lip or eyelid seal.
- Make the smallest useful change on a fresh revision. Reopen the saved bytes. Re-run the tests that led to the change and the protected view. Revert regressions. A clean model needs no speculative repair.
- Select [packaging](docs/apps.md) by the requested host control. Test the actual archive members. Report file validation, local runtime, visual checks and live device results separately. Mark untested stages pending.
- Deliver the usable file when requested, a short evidence summary and a [handover](docs/master-guide.md#9-carry-the-result-into-the-next-chat). Never claim a device test based on a render.

The scripts in `reference/` depend on another scene’s measurements. Never run that replay as a generic conversion. Keep mesh IDs, bone numbers, vertex selections, UV regions, spring settings and thresholds specific to the measured source.

## Working on the tools

Follow the [test instructions](docs/quickstart.md#run-the-tests). For viewer changes, open both a GLB and a VRM, try a practice character and a loose item, test controls and confirm the brief excludes private labels. Keep the public examples reproducible without private models.
