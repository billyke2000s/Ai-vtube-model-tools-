# Replaying the Midnight Violet case study

[Overview](../README.md) · [Build notes](../docs/build.md) · [Port this to another model](../docs/porting.md)

This directory preserves the actual offline reconstruction and the sequence of edits from the v11 rig through v18. It is intended for developers studying individual algorithms. The two inputs are private and absent from Git. The portable tools, browser viewer and unit tests run without either file.

The native routines assume the recorded layouts. They use fixed millimetre landmarks, selected connected components, specific joint tables, a packed array reader and direct pointers into contiguous arrays. [layout.py](layout.py) checks the expected input counts, texture dimensions and key slots. These checks catch a wrong profile. They are not a general parser for untrusted models. Use a fresh, trusted copy of the code, run with assertions enabled, and use the [porting worksheet](../examples/landmarks.md) to build another profile.

## Environment used for the reference replay

The reference build runs in a Linux shell. Windows users can use a Linux environment such as WSL for this part. The standalone file tools and browser viewer can run directly on Windows. The replay used Python 3.12, NumPy 2.3.5, SciPy 1.17.0, a C++17 compiler with OpenMP, ImageMagick 7 with the `convert` command, Node 24 and FFmpeg with libx264 for the optional movie. Exact Python versions are in [requirements.txt](requirements.txt). JavaScript versions are locked in [package-lock.json](../verify/package-lock.json).

For Debian or Ubuntu, install a compiler, Python with development headers and venv support, ImageMagick and FFmpeg. Ensure the selected Python is compatible with the pinned wheels. Install Node and npm if you plan to use the verifier, preview or motion exercise. These commands assume the repository root and an available Python 3.12.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
CC=gcc CXX=g++ python -m pip install -r reference/requirements.txt
npm ci --prefix verify
g++ --version
convert -version
node --version
ffmpeg -version
```

If a wheel build looks for a missing `clang++`, pass `CC=gcc CXX=g++` as above. The meshoptimizer wrapper uses the attribute-aware simplifier API from the pinned release. Changing the wrapper or compiler can change simplification. Do not reuse stale shared libraries after changing dependencies.

## Private inputs and exact order

Prepare a fresh working copy. Place the two original inputs under `reference/upload/` with these local aliases. The original filenames are unnecessary.

| Local path | Expected role |
| --- | --- |
| `reference/upload/source.glb` | Original animated, textured source, one mesh and 28 joints |
| `reference/upload/rig.vrm` | Earlier phone VRM 0.x, 19 meshes, 90 skin joints, 110 nodes |

Run from the repository root. The replay changes into this directory. It builds six shared libraries and writes intermediate files locally. Use a new work directory to restart. The script refuses to overwrite known model stages and caches.

```sh
bash reference/replay.sh
node verify/check.mjs reference/Midnight_Violet_v18.vrm examples/silver.json
node verify/check.mjs reference/Midnight_Violet_v18_Mobile.vrm examples/silver.json
(cd reference && python measure.py Midnight_Violet_v18.vrm && python measure.py Midnight_Violet_v18_Mobile.vrm)
```

The build writes four release archives under `reference/`. Treat all v12–v17 outputs as checkpoints.

| Full | Mobile | Contents |
| --- | --- | --- |
| `Midnight_Violet_v18_Embedded.zip` | `Midnight_Violet_v18_Mobile_Embedded.zip` | One self-contained VRM with three binary switches |
| `Midnight_Violet_v18_VCam.zip` | `Midnight_Violet_v18_Mobile_VCam.zip` | One base VRM, three independent GLBs and `START_HERE.txt` |

The v18 stage rebuilds the band on each density, packs both editions, runs the earlier pose suite with `python quality17.py 18` and adds `python quality18.py`. The latter opens the saved ZIPs, checks actual shell connections and radial samples, compares all earlier data that should be retained and reassembles each GLB numerically. To rerun the app-independent loaders on the separated items, extract into fresh folders from the root of the repository.

```sh
for suffix in '' _Mobile; do
  dir="out/check-vcam$suffix"
  python -m zipfile -e "reference/Midnight_Violet_v18${suffix}_VCam.zip" "$dir"
  node verify/check.mjs "$dir"/*.vrm
  node verify/item.mjs "$dir"/*.glb
done
```

See [the Android guide](../docs/vcam.md) for the distinct device checks. The v16 base lacks the later hair fix. Only pair the loose jewellery with the matching v18 base.

## Source map

| Stage | Inputs and output | Main files |
| --- | --- | --- |
| Read, validate and render | Private source pair, model arrays and comparable views | [layout.py](layout.py), [base.py](base.py), [viz.py](viz.py), [draw.cpp](draw.cpp) |
| Topology | Weld positions, inspect loops, clean, cut, bridge and simplify to `simple.npz` | [geo.py](geo.py), [prep.py](prep.py), [split.py](split.py), [carve.py](carve.py), [inspect3.py](inspect3.py) |
| Skeleton | Skin interpolation, limb alignment, hair chains, articulated hands | [rig.py](rig.py) |
| Atlas and face | Selection, rest maps, constrained eye and mouth patches | [atlas.py](atlas.py), [makeup.py](makeup.py), [face.py](face.py) |
| Shading | Eye, portrait, occlusion and three baked texture maps | [paint.py](paint.py), [baker.py](baker.py), [bake.cpp](bake.cpp) |
| v12 | Moving face, detail meshes, two mesh densities, binary export | [express.py](express.py), [details.py](details.py), [lite.py](lite.py), [exportvrm.py](exportvrm.py), [assemble.py](assemble.py) |
| v13 | Dental arches, emotion presets, trim, sleeve weights and two chest branches | [violet13.py](violet13.py), [mouth13.py](mouth13.py), [cloth13.py](cloth13.py), [surface13.cpp](surface13.cpp) |
| v14 | Neck shaping and weights, corner repair, cross spring and colliders | [violet14.py](violet14.py), [anatomy.py](anatomy.py), [neck14.py](neck14.py), [skin14.cpp](skin14.cpp) |
| v15 | Jaw range, vowels, seal and inner mouth | [violet15.py](violet15.py), [close15.py](close15.py) |
| v16 ear | Local spline and polished studs, metal and fabric swatches | [violet16.py](violet16.py), [sculpt16.py](sculpt16.py), [surface16.cpp](surface16.cpp) |
| v16 jewellery | Ring samples, choker, cuff and crescent geometry | [surveyfashion.py](surveyfashion.py), [collar16.py](collar16.py), [fit16.py](fit16.py), [ribbon16.py](ribbon16.py), [jeweller.py](jeweller.py), [gothic16.py](gothic16.py) |
| v17 | 3D hair mask, atlas gutters, switch insertion and ZIP | [violet17.py](violet17.py), [hair17.cpp](hair17.cpp), [vrm_tools.py](../tools/vrm_tools.py), [silver.json](../examples/silver.json) |
| v18 | Smooth collar, embedded edition and separate Android items | [band18.py](band18.py), [violet18.py](violet18.py), [vcam_pack.py](../tools/vcam_pack.py) |
| Package and fit tests | Topology, pose samples, retained data, loose item geometry and independent loading | [quality18.py](quality18.py), [item.mjs](../verify/item.mjs), [test_vcam_pack.py](../tests/test_vcam_pack.py) |
| Regression | Pose and edge checks, view grid, lip measurement and runtime checks | [quality17.py](quality17.py), [hair17.py](hair17.py), [measure.py](measure.py), [check.mjs](../verify/check.mjs) |

[replay.sh](replay.sh) is the authoritative order. Some helper modules extend the revision class using local source files loaded by name. They depend on that revision's scope and should be run through the driver. Names such as `clean.npz`, `atlas0.npz`, `cloth_v13.png` and `slices16.npz` belong to a single build. Recreate them if geometry, weights, UVs or resolution change.

## Scripted motion for a repeatable render

This optional sequence is synthetic motion driven through three-vrm. Use the full export from this directory. The names, skeleton and accessory timing in this script are specific to this build.

```sh
cd reference
export OPENBLAS_NUM_THREADS=1
node ../verify/perform17.mjs Midnight_Violet_v18.vrm 60 v18
python show17.py v18
python show17.py v18 final
ffmpeg -v error -xerror -i Midnight_Violet_v18_Motion.mp4 -f null -
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames,duration Midnight_Violet_v18_Motion.mp4
```

The simulation writes `anim18.json` with 420 samples of bone matrices and target influences. The first Python run creates a contact sheet. The second uses four workers, supersampling and FFmpeg to produce a silent 1080 × 1350 H.264 movie. The avatar removes and restores the three embedded items. From 8.9 to 14.9 seconds the camera orbits the isolated choker, then returns to the moving avatar. Expect 600 frames at 30 fps, 20 seconds total. This render demonstrates the fitted edition and its switches. VCam's own interface and attachment tracking require a device test.

## Reproduce the still images

After the reference replay, run `cd reference` from the repository root, then `python figures.py`. [figures.py](figures.py) sends the original geometry and saved VRMs through the case renderer. It writes six WebP comparisons under `reference/figures/`. The source and finished character share camera settings. The three wardrobe panels use direct switches. The jaw sequence uses direct morph inputs. The final choker view draws just the accessory mesh to reveal its hidden back.

The seventh illustration is a screenshot of the [optional inspector](../README.md#look-at-the-moving-model) with the v18 example selected. The figures are visual references. The public repository contains no downloadable avatar or original texture maps.

## Reproducibility limits

A clean replay succeeded on the original inputs, including both mesh densities, both archive formats and posed image comparisons. Rebuilding UV charts from scratch can change the packing and the number of duplicated vertices, especially compared with cached charts from an earlier development pass. Expect different compressed bytes. Check semantic counts, landmarks, seam continuity and rendered crops instead of assuming byte-identical output. See [the validation matrix](../docs/diagnostics.md#release-checks).
