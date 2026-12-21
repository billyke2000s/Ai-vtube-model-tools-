# Working with an AI assistant

[Home](../README.md) · [Master guide](master-guide.md) · [Practice exercise](quickstart.md) · [Private worksheet](../examples/landmarks.md)

Give the assistant the [starter prompt](master-guide.md#1-give-your-assistant-a-useful-starting-point) and your own goals. You can also paste the text from **AI brief** in the [local inspector](../README.md#look-at-the-moving-model). If your chat has no access to files or code execution, use it to choose tests, interpret evidence and guide editor work. A link alone gives no access to your local models.

## A complete request for a file-capable assistant

```text
Help me create or improve my own 3D VTuber. Read the instructions at
https://github.com/billyke2000s/Ai-vtube-model-tools-/blob/main/AGENTS.md
and follow the path in docs/master-guide.md that fits my inputs.

My intended performance and target app are [fill in].
My inputs are [files, artwork or description].
I want to keep [visual features, motion, compatibility and rights].
I will call the result successful when [observable action].

Use the actual files if available. Work on new revisions. Keep my private
assets out of public repositories. Treat the published case as an example.
For every relevant feature, record the current evidence, the missing
behaviour, the proposed action and the test that would justify it.
Separate facts from guesses. If something already works, preserve it.

Build the smallest useful version. Reopen it. Compare matched renders,
test the requested actions and check a feature that should stay unchanged.
If a check fails, isolate the first failing stage, change one cause and
rerun the check. Continue as far as the available tools and files permit.
Return the actual output when possible, with a brief change log, evidence,
remaining limitations and a short handover. Mark device tests pending
unless they were actually performed.
```

## Choose the next instruction from the evidence

These prompts are independent. Use only the one that advances the current task. A new build without a known problem can start at step 1. A finished avatar awaiting release can start at step 8.

| Stage | Instruction you can paste |
| --- | --- |
| 1. Source | Identify the role of each input. If I only have art, make a 3D construction plan with front, side and rear checks. Identify the decisions a single drawing leaves open. |
| 2. Performance | Translate my goal into observable checks. Identify the required app, supported output version, input source, intended movement and features to preserve. Use the details I have already given. |
| 3. Inventory | Inspect each revision separately. For GLB or VRM run the local audit. Distinguish body motion, raw shape keys, bound expressions, material states and spring data. List unknowns explicitly. |
| 4. Discovery | Test the actions my character needs. Look for a failed expectation or an unverified control. If all pass, leave the rig alone. If one fails, save the exact camera, input and first failing step. |
| 5. Plan | Give a short table of features to keep, test, build or repair. Decide which editor or supported command fits each action. Use this file’s own bones, surfaces, axes and units. |
| 6. Build | Work on a new revision. Establish a minimal export before optional detail. Preserve the existing controls, materials and author information. Verify the input pose and proposed mappings before conversion. |
| 7. Inspect | Show rest, profile, the requested action and one protected view. Use a fixed camera for matching before and after. For a visual failure, isolate material, geometry and deformation independently. |
| 8. Test | Reopen the saved output. Sweep the actual controls. For a seam, use point IDs from my export. Compare combined controls and check a nearby surface. Separate direct movement from live tracking. |
| 9. Correct | Repeat the smallest failing test. Make one justified change and repeat both it and the protected test. If a regression appears, go back to the last good revision and try a different explanation. |
| 10. Deliver | Package only what the requested app can use. Test the extracted files. Report confirmed changes, warnings and pending device checks. Save the last good revision and a short handover. |

## What different files should produce

| Input and goal | A good assistant’s first move | Stop or advance when |
| --- | --- | --- |
| A sketch of a masked DJ who reacts to audio | Decide whether the mask should light up, deform or stay still. Check the host can drive that effect. | The chosen cue responds and resets cleanly. |
| A walking humanoid GLB with no named mouth controls | Inspect raw targets and the jaw rig. Try existing movement before shaping new lips. | A demonstrated speech control exists or the missing mechanism is identified. |
| Fern with a coat and tail | Pose the two raw targets. If speech is requested, check for other face mechanisms. | The assistant distinguishes the garment and tail from the face. |
| A VRM with stable eye movement and a slipping wing | Reproduce the wing motion. Inspect root, weights, parent and spring settings. Preserve the eyes. | The wing moves as requested and the original gaze test still passes. |
| A character that is fine locally but late on camera | Compare a direct control with a recorded host input. Isolate tracking, smoothing and duplicate sources. | The delay is traced to a stage or a specific test is still needed. |
| A loose rigid pin | Choose the item route. Verify scale, anchor, forward direction and host attachment. | The pin stays in place and no body rig was added. |

## If a session goes off course

Send the [handover](master-guide.md#9-carry-the-result-into-the-next-chat), the best working export and one clear expectation. Try this prompt.

> Pause speculative changes. Show the evidence for the last decision. Return to my last good version, reproduce the failure and give me one test that separates the two most likely causes. Keep everything unrelated intact.

For a concrete example of this method, see the [surface investigation](diagnostics.md#worked-example-with-a-skin-coloured-lock-of-hair). It applies only when the symptom matches.

## Bug report template

Copy the following fields into an issue. Remove names, tokens, file paths, private URLs and unneeded identifying details.

```text
Title
Model format and revision
Host, version, OS, device and camera input
Package, import path or attachments if relevant
Expected result
Actual result
Steps to reproduce
Angle, zoom and pose
Mesh, primitive, triangle and UV if relevant
Expression names, weights and whether combined
Does it happen in the local viewer
First known affected version
Last known good version
Relevant validation messages
Cropped evidence if safe to share
```

## Review before merging

- Can another person reproduce the problem using the recorded steps?
- Was the output reloaded from disk and the archived payload verified?
- Are unrelated expressions, physics, seams and textures still intact?
- Are changed numbers tied to measured landmarks or clearly labelled starting values?
- Have the project-specific checks been separated from the tests anyone can run?
- Does the public change include only code, documentation and safe examples?
