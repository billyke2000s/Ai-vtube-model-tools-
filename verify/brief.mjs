// Compose a copyable request without embedding the file, paths, author or custom model strings.
export function makeBrief(doc, selection = null) {
  const v0 = doc.extensions?.VRM,
    v1 = doc.extensions?.VRMC_vrm
  const format = v1 ? 'VRM 1.x' : v0 ? 'VRM 0.x' : 'GLB'
  const meshes = doc.meshes ?? []
  const primitives = meshes.flatMap((m) => m.primitives ?? [])
  const withTargets = primitives.filter((p) => p.targets?.length).length
  const skinSizes = (doc.skins ?? []).map((s) => s.joints.length)
  const skinned = (doc.nodes ?? []).filter((n) => n.skin != null && n.mesh != null).length
  const humanoid = v1
    ? Object.keys(v1.humanoid?.humanBones ?? {}).length
    : (v0?.humanoid?.humanBones ?? []).length
  const countExpressions = v1
    ? ['preset', 'custom'].reduce(
        (count, key) => count + Object.keys(v1.expressions?.[key] ?? {}).length,
        0,
      )
    : (v0?.blendShapeMaster?.blendShapeGroups?.length ?? 0)
  const springs = v1
    ? (doc.extensions?.VRMC_springBone?.springs?.length ?? 0)
    : (v0?.secondaryAnimation?.boneGroups?.length ?? 0)
  const facts = [
    'Format  ' + format,
    'Meshes  ' +
      meshes.length +
      '   |   Primitives  ' +
      primitives.length +
      '   |   Images  ' +
      (doc.images?.length ?? 0),
    'Skinned mesh nodes  ' + skinned + '   |   Joint counts per skin  ' + (skinSizes.join(', ') || 'none'),
    'Animation clips  ' +
      (doc.animations?.length ?? 0) +
      '   |   Primitives with morph targets  ' +
      withTargets,
    'Humanoid bone entries  ' +
      humanoid +
      '   |   VRM expressions  ' +
      countExpressions +
      '   |   Spring groups  ' +
      springs,
  ]
  let next = []
  if (!skinned)
    next.push(
      'Check whether this is a static character or a loose part. A static character needs a fitted skeleton and weights.',
    )
  else next.push('Check the skin and rest pose with a head turn and an arm raise.')
  if (!humanoid) next.push('Identify the humanoid mapping still needed for a VRM export.')
  if (!withTargets)
    next.push(
      'No morph targets are listed. Look for bone-driven motion or painted lids and lips before choosing a face rig.',
    )
  else
    next.push(
      'Inspect what the existing targets actually move. Check left and right blinks and small and large mouth openings.',
    )
  if (!countExpressions) next.push('Check which expressions still need binding in a VRM-aware editor.')
  if (v1) next.push('Preserve VRM 1.x and use compatible editing tools.')
  if (selection)
    facts.push('Selected surface at click time (viewer coordinates, approximate)\n' + selection)
  return [
    'Help me build or repair my own 3D VTuber avatar.',
    'Target app and platform  [fill in]\nWhat I want fixed  [fill in]\nWhat must stay the same  [fill in]',
    'Use https://github.com/billyke2000s/Ai-vtube-model-tools-/blob/main/docs/master-guide.md as a guide. Measure my file. Keep the original intact. Use the reference character only as a worked example.',
    'Local file inventory\n' + facts.join('\n'),
    'First checks\n' + next.map((s) => '- ' + s).join('\n'),
    'Work on a new copy if you have the file and editing tools. Show one change at a time with matching before and after views. Reopen the export and report what passed and what needs a device test. If you only have this summary, tell me the next concrete check and what evidence to provide.',
  ].join('\n\n')
}
