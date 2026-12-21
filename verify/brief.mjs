import { inspect, ordered } from './audit.mjs'
// Compose a copyable request without embedding the file, paths, author or custom model strings.
export function makeBrief(doc, selection = null, report = inspect(doc)) {
  const v0 = doc.extensions?.VRM,
    v1 = doc.extensions?.VRMC_vrm
  const format = v1 ? 'VRM 1.x' : v0 ? 'VRM 0.x' : 'GLB'
  const meshes = doc.meshes ?? []
  const primitives = meshes.flatMap((m) => m.primitives ?? [])
  const withTargets = primitives.filter((p) => p.targets?.length).length
  const skinSizes = (doc.skins ?? []).map((s) => s.joints?.length ?? 0)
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
  const labels = (terms) =>
    Object.entries(terms)
      .map(([key, n]) => key + ' × ' + n)
      .join(', ') || 'none'
  facts.push(
    'Workflow  ' + report.mode,
    'Face checks  ' + report.face,
    'Stored triangles  ' + report.stats.triangles,
    'Target name hints  ' + labels(report.targets),
    'Recognised nonzero morph bindings by category  ' + labels(report.bindings),
  )
  const issues = ordered(report)
  const next = issues.slice(0, 12).map((f) => '[' + f.level + '] ' + f.detail + ' ' + f.action)
  if (issues.length > 12) next.push(issues.length - 12 + ' more findings in the local report.')
  if (report.mode === 'undetermined' && !skinned)
    next.push('Decide whether this is a static character or a loose part.')
  if (v1) next.push('Preserve VRM 1.x and use compatible editing tools.')
  if (!next.length) next.push('No automatic findings in these checks. Perform the visual tests.')
  facts.push(
    'Geometry scan  ' +
      (report.geometry ? 'ran on ' + report.geometry.primitives + ' loaded primitives' : 'pending'),
  )
  if (report.runtime?.humanoid) {
    const values = Object.entries(report.runtime.controls).map(
      ([k, v]) => k + ' ' + v.map((x) => x.peakMm).join('/'),
    )
    facts.push(
      'Peak sampled displacement, mm at 10% and 100% input  ' +
        (values.join(', ') || 'no standard inputs tested') +
        '. Measure individual surface gaps separately.',
    )
  }
  if (selection)
    facts.push('Selected surface at click time (viewer coordinates, approximate)\n' + selection)
  return [
    report.mode === 'item'
      ? 'Help me check a separate item for my VTuber. Test size, attachment and material.'
      : report.mode === 'creature'
        ? 'Help me animate my creature. Confirm the supported skeleton and the controls I want.'
        : 'Help me build or repair my own 3D VTuber avatar.',
    'Target app and platform  [fill in]\nWhat I want to achieve  [fill in]\nWhat must stay the same  [fill in]',
    'Use https://github.com/billyke2000s/Ai-vtube-model-tools-/blob/main/docs/master-guide.md as a guide. Measure my file. Keep the original intact. Use the reference character only as a worked example.',
    'Local file inventory\n' + facts.join('\n'),
    'First checks\n' + next.map((s) => '- ' + s).join('\n'),
    'Still to verify in motion\n' + report.manual.map((item) => '- ' + item).join('\n'),
    'Treat names as hints. Reproduce each issue before repairing it. Leave working features alone.',
    'Work on a new copy if you have the file and editing tools. Show one change at a time with matching before and after views. Reopen the export and report what passed and what needs a device test. If you only have this summary, tell me the next concrete check and what evidence to provide.',
  ].join('\n\n')
}
