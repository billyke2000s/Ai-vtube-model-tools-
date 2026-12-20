# Midnight Violet, from source mesh to working avatar

[Overview](../README.md) · [Porting checklist](porting.md) · [Runnable source map](../reference/README.md)

## What we started with

The animated source supplied a recognisable head profile, short black bob, makeup, striped garment and body proportions. The earlier phone avatar supplied a VRM 0.x humanoid, hand geometry and weights, an expression vocabulary, spring roots and material settings. These were two separate private inputs. The documented reconstruction begins with those inputs. No earlier process for generating the donor rig is assumed.

| Input | What the scripts found | What was retained |
| --- | --- | --- |
| Animated GLB | 1 mesh, 178,738 vertex records, 206,210 triangles, 28 joints, 3 images | Surface, source UVs and shading data, proportions and many joint locations |
| Phone VRM v11 | 19 meshes, 90 skin joints, 110 nodes | Skeleton layout, finger articulation, expression names and mappings, avatar metadata and initial spring setup |

The original generated face had the visual features of eyes and lips. For live movement, the lids, globes, lips and mouth interior needed independent geometry and matching motion. Replacing the entire face lost the profile. We kept the surface around those features and cut only the openings.

## v12 · Recover the likeness and build the moving parts

### A. Normalise the inputs

The [reader](../reference/base.py) loads the JSON and binary chunks and resolves the accessors, textures and inverse bind matrices required for this layout. Use [the portable inventory](../tools/vrm_tools.py) to examine other layouts. The [renderer](../reference/viz.py) creates comparable views using the same size, orientation and camera centre.

The working space in this case uses millimetres. Source GLB metres are multiplied by 1,000. For the existing VRM the reconstruction rotates around the vertical axis by 180° as well.

```text
display_mm = vrm_local_m × (−1000, 1000, −1000)
vrm_local_m = display_mm × (−0.001, 0.001, −0.001)
```

This is a component-wise conversion chosen for these aligned models. Confirm axes before reusing it. Normals use direction transforms without a positional offset. The code assumes a translation-only rest hierarchy in the rebuilt rig. For arbitrary transforms use full matrix composition and the appropriate inverse-transpose normal transform.

### B. Separate the bob from the torso

[geo.py](../reference/geo.py) welds coincident source positions for topology analysis and retains a reverse map. [prep.py](../reference/prep.py) cleans the triangle mesh. [carve.py](../reference/carve.py) identifies the upper head and hair and the lower body with different height and depth masks. Connected components restrict each selection to the intended shell.

The neck passes between these two regions. Trace the boundary loops, resample by cumulative arc length, create intermediate rings and connect unequal edge counts without swapping winding. The original join uses 88 samples and 11 steps. The loop order is specific to this model. Replace ordinal loop selection with landmarks on another mesh. Close residual small boundaries and inspect edge counts. The preliminary fill can report incomplete fixes. A later cleanup and an explicit neck edge test check the region that matters. This is not a whole-model manifold guarantee.

The clean replay produced a 60,600-triangle intermediate with 30,292 points before hand replacement, facial openings and details. Intermediate counts are diagnostics, not targets for all models.

### C. Fit the skeleton

[rig.py](../reference/rig.py) interpolates source weights from four nearest vertices using normalised inverse-square weights with a 0.1 mm offset. It maps named limb chains, repositions eye pivots, anchors the head and neck and distributes the bob over twelve three-point hair chains. The reference head pivot is (−8, 1463, −44) mm and the neck pivot is (−6, 1392, −54) mm.

Upper-arm elevation and forearm direction are solved separately. A constrained adjacency smoothing pass blends the armpit while protecting the chest. The donor's fitted hands replace the coarse wrist ends. Finger bones and their corresponding hand vertices receive the same scale and translation. Join each wrist, smooth the transition and blend hand and forearm weights. When reducing to four influences per vertex, normalise after trimming.

### D. Unwrap, bake and rebuild the face

1. [atlas.py](../reference/atlas.py) splits body, head/hair and hands. It creates chart indices and UV coordinates with xatlas, preserving the mapping to the parent vertices. Requested packing resolutions are 2048, 1536 and 640 with a padding setting of five. The final raster sizes differ from the chart packing targets.
2. [makeup.py](../reference/makeup.py) identifies three local openings by depth and an elliptical selection. [face.py](../reference/face.py) builds paired eye and mouth curves, triangulates the surrounding patches with boundary constraints, samples the original portrait depth and relaxes new interior vertices. Eye curves contain 32 intervals per lid and the lip curves contain 38 per side of the opening.
3. [paint.py](../reference/paint.py) renders a frontal source sample to prepare makeup and iris textures. [bake.cpp](../reference/bake.cpp) builds a triangle search hierarchy and interpolates source UVs from the nearest surface. [baker.py](../reference/baker.py) supplies normals, hair labels and an occlusion estimate. Body, head and hands rasterise to 2048², 2048² and 512². Keep the original and posed coordinates distinct so a raised arm does not sample empty space.
4. [express.py](../reference/express.py) constructs morph deltas, globes, liners, mouth lining, teeth and tongue. [details.py](../reference/details.py) adds the original cross, studs, nails and tapered hair ends.
5. [assemble.py](../reference/assemble.py) separates moving head triangles from the static portrait while retaining their UV correspondence. [exportvrm.py](../reference/exportvrm.py) regenerates the glTF tables, joint translations, inverse binds, expression binds, MToon settings and first-person annotations. The file uses one embedded buffer and four-byte alignment.

### E. Make a smaller export

[lite.py](../reference/lite.py) reduces the body, static bob/portrait and hands with border locking. It uses normal and UV attributes and keeps the returned vertex selection aligned with UV, weight and normal arrays. Target triangle counts are 15,600, 8,450 and 2,580. The dynamic mouth and eye loops are kept. Mobile body and head maps become 1024², the hands become 256², and the painted facial patch remains 1024². The later accessories use fewer profile samples on mobile.

## v13 · Repair the smile, teeth, fabric and raised arm

The first close-up showed a flat tooth strip with dark divisions. [mouth13.py](../reference/mouth13.py) rebuilds each dental arch, places curved tooth surfaces on it, creates an enamel map and adds six expression groups. The lining follows the outer lip in cheek and nose movements too.

[cloth13.py](../reference/cloth13.py) evaluates the garment with arms lowered by 65°. [surface13.cpp](../reference/surface13.cpp) evaluates curves across the upper trim, reconstructs the border and blends it into the existing fabric. The full map supplies the downsampled mobile garment map.

[violet13.py](../reference/violet13.py) moves excess shoulder and arm influence off the torso and introduces two secondary chest branches. These are weighted locally across both skin and fabric. The test pose lifts one arm and checks the opposite requirement at two locations. The sleeve must be able to rise while the outer fabric on the torso remains in place.

## v14 · Close the eye corner, soften the throat and articulate the earring

[anatomy.py](../reference/anatomy.py) builds a seam-aware surface across the body, static head, moving contours and face. [neck14.py](../reference/neck14.py) identifies the connected torso below 1455 mm, excludes moving hair and adjusts the transition under the jaw. It computes common normals and neck weights before scattering the changes back to seam partners. [skin14.cpp](../reference/skin14.cpp) handles throat shading and the remaining pale eyeliner mark.

[violet14.py](../reference/violet14.py) changes chest stiffness and drag, anchors the studs to the head and separates the link from the cross. The parent chain runs from head to CharmLink to CharmCross to CharmTip. The final tip establishes direction and length. The link and cross get skin slots and inverse binds. Their approximate pivot positions are (76, 1511, −29.6) and (76.5, 1492, −27.7) mm. A dedicated head collider group prevents the dangling section from freely travelling through the jaw.

## v15 · Recover small speech and wide vowels

[violet15.py](../reference/violet15.py) expands the direct jaw range while compensating expression groups that shared that target. [close15.py](../reference/close15.py) keeps lip contact independent from jaw opening and propagates corrections into the mouth lining. The [measured response table](motion.md#measured-jaw-response) records the actual result at six input values.

## v16 · Sculpt the ear and fit the silver set

The old ear silhouette had little steps around the outer rim and lobe. [sculpt16.py](../reference/sculpt16.py) smooths the original backing, moves seam duplicates together and fits a periodic spline in a local plane rotated 48°. A rounded helix, recesses and a continuous back give it thickness. The two polished studs keep the moving link's original pivot. [surface16.cpp](../reference/surface16.cpp) provides the palette and cleans the backing region.

- The **crescent clip** uses inner and outer arcs, a bevelled curved section, a star and violet stones. The **cuff** follows a short upper-ear arc and moves rigidly with the head. [gothic16.py](../reference/gothic16.py) and [jeweller.py](../reference/jeweller.py) construct the parts.
- The **choker** fits the actual neck. [collar16.py](../reference/collar16.py) traces rays against the selected throat triangles. [fit16.py](../reference/fit16.py) measures 120 azimuths at seven offsets around a shaped centreline. [ribbon16.py](../reference/ribbon16.py) smooths the sampled radii, restores clearance at protrusions, adds 2.64 mm to the fitting radius, and interpolates skin weights. The front setting and decorative trim follow the fitted surface.
- [violet16.py](../reference/violet16.py) creates separate named meshes inside the avatar. Base models in this step are intermediate checks. For a new VCam pack, use the v18 base generated from the final switched file.

## v17 · Repair the inner lock and make the jewellery switchable

A three-quarter view exposed a skin-coloured triangle and a thin line beside the lips. The colour came from an earlier facial bake spilling onto adjacent hair. A second, deeper surface was visible through the same gap. [hair17.cpp](../reference/hair17.cpp) and [violet17.py](../reference/violet17.py) repair the shared atlas in local 3D space and protect adjacent chart interiors. A special pass covers tiny mobile triangles whose UV footprint misses every pixel centre. [Reproduce the diagnosis](diagnostics.md#worked-example-with-a-skin-coloured-lock-of-hair).

The v17 pass uses the same [portable switch editor](../tools/vrm_tools.py) and [configuration](../examples/silver.json) supplied here. It appends three independent binary controls. The old 68 expression definitions, existing accessor values, materials, skin and secondary animation data were checked against v16. The same case can be rebuilt from the two private inputs with [replay.sh](../reference/replay.sh).

## v18 · Rebuild the band and split the packages

The v17 choker had a continuous mesh. The front dipped approximately 31 mm below the side peaks, so from the front the collar looked like two raised tabs. A check for open edges alone would accept that result. We also needed to test its silhouette. The second issue had a different cause. Three working VRM expressions did not give the user three tiles in VCam Camera’s Accessories tab.

### Fit a smooth loop

1. [band18.py](../reference/band18.py) works in display millimetres around the measured neck axis at X = −5 and Z = −44. With `a` in radians and zero facing forward, the centreline height is `1424.1 + 5.95 sin²(a) + 1.3 (1 − cos(a))`. Both the height and slope are continuous across the back seam. The measured rise is about 7.32 mm. Fit a new axis and height range to each character.
2. Trace 160 evenly spaced directions at nine heights from −8 to +8 mm relative to that line. Sample the first skin intersection and its weights using [collar16.py](../reference/collar16.py). Exclude hair. Inspect multiple hits near shoulders. An outward ray that passes through the neck and then the jacket can produce a sharp spike if the outermost hit wins.
3. Smooth the radius cyclically. Compensate for lost peaks and add 2.15 mm before shaping the cross section. The full velvet shell uses 128 sections by 19 rows. Mobile uses 80 by 13. Connect the last section to the first and the inside to the outside. Keep the trim continuous. Close the band behind a small clasp while leaving room under the jaw for the large stone.
4. Sample upper chest, neck and head weights at each point. Blend the central ornament towards its own common weight sample to limit bending. Normalise each row. [violet18.py](../reference/violet18.py) replaces the exported band attributes, indices and hide deltas. Reusing old deltas after a vertex count change can leave visible fragments.
5. Run [the geometric and packaging tests](diagnostics.md#choker-and-package-checks). Orbit with hair hidden, inspect the profile with the hair restored, and repeat in real tracking. A clipped camera view of a continuous band can look like a missing section.

### Keep the two delivery routes independent

The Embedded build carries the three named meshes and hide expressions. The [VCam exporter](../tools/vcam_pack.py) reads that same final file, removes the selected items from a copy and emits one loose object per item. The original swinging cross remains part of the base rig. This keeps the ear and its motion intact when the cuff comes off. A detached choker cannot use the avatar’s live skin weights. See [VCam installation and limitations](vcam.md).

## What varies on a rebuild

The reference was replayed in a clean directory. It reproduced the triangle counts, joint counts, expression behaviour and targeted quality checks. UV packing, seam duplication, compressed image sizes and output bytes can differ from the incremental development build. Compare posed surfaces and the numerical checks before comparing file sizes. A vertex or texture pixel ID is only meaningful for the exact export it came from.
