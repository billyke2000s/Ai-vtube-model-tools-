// A deliberately narrow adapter for an existing, skinned, +Z T-pose GLB.
import {
  checkMapping,
  graph,
  guessBones,
  hasIndex,
  pack,
  presets,
  required,
  roles,
  targetList,
  unpack,
} from './structure.mjs'
import { inspect } from './audit.mjs'
export function proposal(doc) {
  const bones = guessBones(doc)
  const expr = {}
  for (const [node, n] of (doc.nodes ?? []).entries()) {
    const m = doc.meshes?.[n.mesh]
    if (!m) continue
    targetList(m).forEach((role, index) => {
      if (presets.includes(role)) (expr[role] ??= []).push({ node, index, weight: 1 })
    })
  }
  return {
    meta: { name: '', authors: [], licenseUrl: 'https://vrm.dev/licenses/1.0/' },
    reviewed: false,
    dropClips: false,
    bones: { ...Object.fromEntries(required.map((key) => [key, null])), ...bones },
    expressions: expr,
  }
}
function demand(condition, message) {
  if (!condition) throw Error(message)
}
export function build(input, profile) {
  const { doc, bin } = unpack(input)
  const r = inspect(doc, { goal: 'avatar' })
  demand(
    r.format === 'GLB' && !Object.keys(doc.extensions ?? {}).some((k) => k.startsWith('VRMC_')),
    'Start with a standard GLB. Keep existing VRM behaviour in a VRM-aware editor.',
  )
  demand(
    profile.reviewed === true,
    'Review the mapping, authors, licence, T-pose and +Z forward direction before setting reviewed to true.',
  )
  const { meta, bones, expressions } = profile
  demand(
    meta &&
      typeof meta.name === 'string' &&
      meta.name.trim() &&
      Array.isArray(meta.authors) &&
      meta.authors.length &&
      meta.authors.every((a) => typeof a === 'string' && a.trim()) &&
      meta.licenseUrl === 'https://vrm.dev/licenses/1.0/',
    'Supply a title, authors and the VRM 1 licence URL in meta.',
  )
  demand(
    doc.scenes?.length === 1 && doc.buffers?.length === 1 && bin.length && r.stats.skinned > 0,
    'Use a single-scene, self-contained GLB with skinned geometry.',
  )
  demand(!doc.cameras?.length && !doc.nodes.some((n) => n.camera != null), 'Export a copy without cameras.')
  const defects = r.findings.filter((f) => f.level === 'error')
  demand(!defects.length, defects.map((f) => f.detail).join(' '))
  demand(
    !(
      doc.extensionsRequired?.length ||
      doc.extensionsUsed?.some((k) => /draco|meshopt|quantization|basisu/i.test(k))
    ),
    'Use uncompressed core glTF with embedded PNG or JPEG images.',
  )
  demand(
    (doc.images ?? []).every((i) => ['image/jpeg', 'image/png'].includes(i.mimeType)),
    'Embed PNG or JPEG maps.',
  )
  demand(
    doc.meshes.every((m) =>
      m.primitives.every(
        (p) => (p.mode ?? 4) === 4 && p.attributes.NORMAL != null && p.attributes.WEIGHTS_1 == null,
      ),
    ),
    'Use triangles with normals and up to four influences per vertex.',
  )
  const scene = graph(doc)
  demand(
    bones && Object.keys(bones).every((k) => roles.includes(k)),
    'Use the supported body, eye and jaw slots.',
  )
  const { missing, invalid } = checkMapping(doc, bones, false, scene)
  demand(!missing.length && !invalid.length, [...missing.map((s) => 'Map ' + s), ...invalid].join('. '))
  const joints = new Set(
    doc.nodes.flatMap((n, i) =>
      scene.active.has(i) && n.mesh != null && n.skin != null ? doc.skins[n.skin].joints : [],
    ),
  )
  for (const [key, id] of Object.entries(bones))
    demand(joints.has(id), key + ' must reference a joint of an active mesh.')
  const preset = {}
  demand(
    expressions && typeof expressions === 'object' && !Array.isArray(expressions),
    'Provide an expressions object.',
  )
  for (const [name, binds] of Object.entries(expressions)) {
    demand(
      presets.includes(name) && Array.isArray(binds) && binds.length,
      'Use a VRM 1 preset with a nonempty list of binds.',
    )
    const seen = new Set()
    const morphTargetBinds = binds.map(({ node, index, weight }) => {
      const mesh = doc.meshes[doc.nodes[node]?.mesh]
      demand(
        scene.active.has(node) && mesh?.primitives.every((p) => hasIndex(p.targets, index)),
        'Missing node or morph target for ' + name,
      )
      demand(
        Number.isFinite(weight) && weight > 0 && weight <= 1,
        'Use a positive weight up to 1 for ' + name,
      )
      demand(!seen.has(node + ':' + index), 'Duplicate bind for ' + name)
      seen.add(node + ':' + index)
      return { node, index, weight }
    })
    preset[name] = { morphTargetBinds }
  }
  if (doc.animations?.length)
    demand(
      profile.dropClips === true,
      'The GLB includes motion. Save the original, then opt into dropClips to omit playback clips on the VRM copy.',
    )
  delete doc.animations
  for (const m of doc.meshes)
    for (const p of m.primitives) {
      delete p.attributes.TANGENT
      for (const t of p.targets ?? []) {
        delete t.TANGENT
        demand(Object.keys(t).length, 'A target contains only tangents. Rebuild it in the editor.')
      }
    }
  const humanBones = Object.fromEntries(Object.entries(bones).map(([k, node]) => [k, { node }]))
  const extension = { specVersion: '1.0', meta, humanoid: { humanBones } }
  if (Object.keys(preset).length) extension.expressions = { preset }
  doc.extensions = { ...doc.extensions, VRMC_vrm: extension }
  doc.extensionsUsed = [...new Set([...(doc.extensionsUsed ?? []), 'VRMC_vrm'])]
  return pack(doc, bin)
}
