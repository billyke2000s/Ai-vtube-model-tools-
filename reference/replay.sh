#!/usr/bin/env bash
# Run from a clean, trusted working copy. All generated files stay here.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}"
python -c 'import base'
for file in clean.npz simple.npz slices16*.npz cloth_v13.png Midnight_Violet_v*.vrm stage17*.vrm; do
  if [[ -e "$file" ]]; then echo "Use a fresh case folder. Found $file" >&2; exit 1; fi
done
for source in draw bake surface13 skin14 surface16 hair17; do
  out=$source
  if [[ "$source" == hair17 ]]; then out=repair17; fi
  g++ -std=c++17 -O3 -shared -fPIC -fopenmp "$source.cpp" -o "$out.so"
done
python prep.py
python carve.py
python atlas.py
python paint.py
python baker.py
convert tex0.png -resize 1024x1024 mini0.png
convert tex1.png -resize 1024x1024 mini1.png
convert tex2.png -resize 256x256 mini2.png
convert makeup.png -resize '1024x1024!' faceUV.png
python assemble.py
mv test.vrm Midnight_Violet_v12.vrm
mv mobile.vrm Midnight_Violet_v12_Mobile.vrm
for revision in 13 14 15 16 17; do python "violet$revision.py"; done
for suffix in '' _Mobile; do
  name="Midnight_Violet_v17$suffix"
  python ../tools/vrm_tools.py switches "stage17$suffix.vrm" "$name.vrm" ../examples/silver.json
  python ../tools/vrm_tools.py pack "$name.vrm" "$name.zip"
done
python quality17.py
python hair17.py 17
python violet18.py
for suffix in '' _Mobile; do
  name="Midnight_Violet_v18$suffix"
  python ../tools/vrm_tools.py pack "$name.vrm" "${name}_Embedded.zip"
  python ../tools/vcam_pack.py "$name.vrm" "${name}_VCam.zip" ../examples/silver.json
done
python quality17.py 18
python quality18.py
python hair17.py 18
