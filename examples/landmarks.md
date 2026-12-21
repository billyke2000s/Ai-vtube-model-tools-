# Private character worksheet

Copy this file into a private working folder. Record the minimum evidence needed for this character. Skip irrelevant sections. Use “unknown” for an unresolved question and “out of scope” for a feature the creator does not want.

## Performance brief

| Decision | This character |
| --- | --- |
| Intended use, app, version, device and tracker | |
| What successful behaviour looks like | |
| Visual and motion features that must survive | |
| Input files, their roles, attribution and permitted uses | |
| Last working export and editable source | |
| Intended delivery format and optional performance budget | |

## Capability decisions

Add one row per requested behaviour. A screenshot is visual evidence for one view. A joint name is a hint. A saved file that moves correctly under direct input provides evidence about that control.

| Behaviour | Observed evidence | Unknowns | Keep, test, create or repair | Pass condition |
| --- | --- | --- | --- | --- |
| | | | | |

## Record only the landmarks that matter

| Task | Useful measurements | Values |
| --- | --- | --- |
| All geometry work | Units, origin, up and forward axes, rest pose, camera position, lens, mirrored preview | |
| Skeletal motion | Node, parent, world pivot, joint slot, mesh weights and the angle where movement fails | |
| Face, mask or display | Control type, target index, expression name, bind weight, alternate states or material changes | |
| Contact or seam | Pair of viewer point IDs, view angle, local and world positions, gap at rest and at full movement | |
| Texture | Mesh, primitive, triangle, UV set, material, image size, pixel, transform and wrap mode | |
| Character-specific parts | Wing fold, antenna pivot, muzzle depth, cable clearance or another chosen landmark | |
| Secondary motion | Root, chain, tip, collision surfaces, motion with physics off and time to settle | |
| Removable item | Local pivot, attachment, orientation, scale and appearance with the part hidden | |
| Performance | Stored triangles, peak texture dimensions, frame rate, target hardware and test duration | |

## Repeatable test record

| Revision and file | Pose or control and value | Expected | Observed | Evidence or pending check |
| --- | --- | --- | --- | --- |
| Baseline | | | | |
| New export | | | | |
| Protected feature | | | | |
| Extracted package in the host | | | | |

Keep a camera record for comparisons. Re-pick point IDs after a topology or vertex-order change. Save the final file identifier, device results and next useful action with the [handover](../docs/master-guide.md#9-carry-the-result-into-the-next-chat).
