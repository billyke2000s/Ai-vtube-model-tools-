# Prompts for your AI assistant

[Overview](../README.md) · [Blank worksheet](../examples/landmarks.md) · [Troubleshooting](diagnostics.md)

Every prompt here works best after the assistant has read [AGENTS.md](../AGENTS.md). Ask for the [photo sheet](quality.md) after each one.

For a fresh chat, begin with the [starter prompt](master-guide.md#1-give-your-assistant-a-useful-starting-point). Use the prompts below one at a time for the stage you are working on. You can paste them into ChatGPT, Claude or another assistant. If the assistant has no editor access, ask for concrete steps and expected results in your own software.

If a chat has become confused, attach the best working revision, the failed view and the [short handover](master-guide.md#9-carry-the-result-into-the-next-chat). Name the one improvement that matters next. Include a protected view so a correction to the profile cannot silently change the front.

## Prepare the handoff

Keep an immutable source, the last working export and a revision folder. Run [the inventory](../README.md#inspect-a-model). If you are sharing material with a service, choose only the assets and metadata that you have permission to provide. A cropped screenshot of a glitch, its angle and the relevant mesh names can sometimes be enough.

### Example of a useful repair request

> Turning the head about 30° shows a skin-coloured triangle between the inner hair edge and the lips. The front view already looks right. Reproduce the side view and identify which surface draws the triangle before painting anything. Check the same angle after the repair and show that the cheek colour stayed intact.

![The same view before and after resolving the skin patch at the hair edge](figures/hair.webp)

This [worked repair](diagnostics.md#worked-example-with-a-skin-coloured-lock-of-hair) is a pattern for reporting an issue. Substitute your own symptom, camera angle and feature to preserve.

### Pass 1 · Inventory

> Read this repository's README and porting guide. Inspect my supplied model without writing to it. Report the exact format, primitive and texture layout, coordinate axes, joint maps, face targets, VRM bindings, springs, missing components and external files. Explain what you measured, what is inferred and what remains unknown. If I provided a source mesh and a working VRM, list what is worth retaining from each. Make a landmark worksheet for my files. Do not assume Midnight Violet's vertex indices, joint indices or dimensions.

### Pass 2 · Establish a baseline

> Render my original and current export with identical camera settings, front, both sides, back, three-quarter and underneath. Save neutral, wink, smile, jaw at 10% and 100%, head tilt and one raised arm. Give each frame a reproducible camera and pose record. Identify the failing view and a protected region that already looks correct. Keep all private data in the working directory.

### Pass 3 · Repair a visual issue

> Reproduce the highlighted defect on the actual mesh. Report the first visible primitive, triangle, rest and posed positions, UV, texture pixel, joint weights and any active morphs. Hide the suspect surface to distinguish painted colour, a hole, geometry behind it or a bad deform. Make the smallest supported repair on a fresh output. Compare the original crop and matching mobile crop, then orbit across both edges. If a screenshot is the only available evidence, label the diagnosis provisional.

### Pass 4 · Facial performance

> List the input expression names actually exposed by my host and map them to existing target names. Measure the centre and corner lip gaps at 0, 10, 25, 50, 75 and 100% input. Test direct jaw motion separately from vowels and combined smile. Keep teeth, tongue and lining synchronised. Prove that mouthClose seals an open jaw. Check each eye alone from above and below and repeat while the head turns. Explain any difference between a direct slider result and live camera tracking.

### Pass 5 · Costume and springs

> Compare a relaxed pose with an overhead wave. Locate unwanted arm influence on the torso and measure it before and after. Preserve useful sleeve deformation. Inspect each secondary branch for a parent, weighted mesh, tail and collider clearance. Keep attachment points fixed. Test a turn, sudden stop and return to rest. Record parameters, time step, peak displacement and any clipping. Never copy a spring group by guessed node index.

### Pass 6 · Wardrobe controls and fit

> Identify the exact host, tab and import path requested. Distinguish custom catalogue entries, VRM expressions and mesh visibility. For a fitted band, inspect the hidden back in a turntable view, measure height changes and check surface clearance with the head moving. Document the result separately from the closed-edge count.

> Keep each accessory on a separately named mesh within the same avatar. Propose a safe mesh-local interior anchor for each and explain how you measured it. Preserve the ear, hair and underlying clothes. For VRM 0.x, generate a switches configuration for this file, add binary custom clips, and test all combinations against true mesh hiding at several angles. Identify which features the target app documents. Mark any host menu behaviour you could not test.

### Pass 7 · Release

> Produce a full export and a mobile export only if both are useful. For Embedded, pack just one VRM. For the VCam Accessories tab, make a separate ZIP with a base VRM free of the selected items, one textured GLB per item and import instructions. Document Pro, the manual import and the rigid attachment limit. Check the base by comparing it against true mesh removal. Verify mobile and full contents separately. Keep private models and media out of the public repository. Reopen the saved bytes, validate glTF and VRM behaviour, rerun all established pose checks and compare untouched expressions, materials, textures and spring settings against the baseline. Summarise the changes and disclose warnings or untested devices. Preserve the previous working revision.

## Bug report template

Copy the following fields into an issue. Remove names, tokens, file paths, private URLs and unneeded identifying details.

```text
Title
Model format and revision
Host, version, OS, device and camera input
Package edition, import path, visible item names and chosen attachment Type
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
