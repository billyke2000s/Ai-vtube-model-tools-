import {
  checkMapping,
  classify,
  graph,
  guessBones,
  hasIndex,
  roles,
  targetList,
  required,
} from './structure.mjs'

export function inspect(doc, { goal = 'auto', face = 'auto', maxTriangles = 0 } = {}) {
  if (!['auto', 'avatar', 'item', 'creature'].includes(goal))
    throw Error('Choose auto, avatar, creature or item.')
  if (!['auto', 'full', 'eyes', 'speech', 'none'].includes(face))
    throw Error('Choose auto, full, eyes, speech or none for face checks.')
  if (!Number.isSafeInteger(maxTriangles) || maxTriangles < 0)
    throw Error('Use a non-negative triangle budget.')
  const nodes = doc.nodes ?? [],
    meshes = doc.meshes ?? [],
    skins = doc.skins ?? [],
    materials = doc.materials ?? []
  const { VRM: v0, VRMC_vrm: v1, VRMC_springBone: physics } = doc.extensions ?? {}
  const tree = graph(doc)
  const groups = v0?.blendShapeMaster?.blendShapeGroups ?? []
  const exp1 = [
    ...Object.entries(v1?.expressions?.preset ?? {}),
    ...Object.entries(v1?.expressions?.custom ?? {}),
  ]
  const skinned = nodes.filter((n) => n.skin != null && n.mesh != null).length
  const mode =
    goal !== 'auto'
      ? goal
      : v0 || v1
        ? 'avatar'
        : skinned && Object.keys(guessBones(doc)).length >= 3
          ? 'rigged'
          : 'undetermined'
  const human = mode === 'avatar' || mode === 'rigged'
  // A character can be silent, masked, eye-only, or driven by a non-humanoid rig.
  const focus =
    mode === 'item'
      ? 'none'
      : face !== 'auto'
        ? face
        : human
          ? 'full'
          : mode === 'creature'
            ? 'custom'
            : 'auto'
  const eyes = ['eyes', 'full'].includes(focus),
    speech = ['speech', 'full'].includes(focus)
  const result = {
    face: focus,
    format: v1 ? 'VRM 1.x' : v0 ? 'VRM 0.x' : 'GLB',
    mode,
    stats: {
      meshes: meshes.length,
      skinned,
      images: doc.images?.length ?? 0,
      materials: materials.length,
      clips: doc.animations?.length ?? 0,
      triangles: 0,
      vertices: 0,
      expressions: groups.length + exp1.length,
      springs: physics?.springs?.length ?? v0?.secondaryAnimation?.boneGroups?.length ?? 0,
    },
    targets: {},
    bindings: {},
    findings: [],
    manual: [],
  }
  const stats = result.stats,
    findings = result.findings
  const add = (level, code, detail, action) => findings.push({ level, code, detail, action })
  const error = (...args) => add('error', ...args),
    check = (...args) => add('check', ...args),
    step = (...args) => add('step', ...args)
  const manual = (action) => result.manual.push(action)
  if (v0 && v1)
    error('mixed-vrm', 'Both avatar extension versions are present.', 'Export a single VRM version.')
  if (tree.errors.length)
    error(
      'scene-tree',
      tree.errors.slice(0, 4).join('. '),
      'Repair the scene hierarchy before fitting a rig.',
    )
  if (!meshes.length)
    error(
      'no-mesh',
      'This file contains no meshes.',
      'Provide the character mesh along with any motion files.',
    )
  const resources = [...(doc.images ?? []), ...(doc.buffers ?? [])]
  if (resources.some((i) => i.uri != null))
    error(
      'resource-uri',
      'Some images or buffers use URIs.',
      'Embed resources as binary views for this local workflow.',
    )
  nodes.forEach((n, i) => {
    if (n.mesh != null && !hasIndex(meshes, n.mesh))
      error(
        'mesh-index',
        'Node ' + i + ' has a missing mesh.',
        'Resolve the node to a mesh in this export.',
      )
    if (n.skin != null && !hasIndex(skins, n.skin))
      error('skin-index', 'Node ' + i + ' has a missing skin.', 'Map the node to its own skin.')
  })
  skins.forEach((s, i) => {
    const joints = s.joints ?? []
    if (!joints.length || joints.some((j) => !hasIndex(nodes, j)) || new Set(joints).size !== joints.length)
      error(
        'skin-joints',
        'Skin ' + i + ' has invalid or repeated joints.',
        'Rebuild its joint table and bind matrices together.',
      )
    if (s.inverseBindMatrices != null && !(doc.accessors?.[s.inverseBindMatrices]?.count >= joints.length))
      error(
        'bind-count',
        'Skin ' + i + ' lacks a matrix for each joint.',
        'Re-export the rest pose and bind matrices together.',
      )
  })
  const hintNodes = { hair: false, garment: false, appendage: false }
  const instances = meshes.map(() => [])
  nodes.forEach((n, i) => {
    if (hasIndex(meshes, n.mesh)) instances[n.mesh].push(i)
    const k = classify(n.name)
    if (Object.hasOwn(hintNodes, k)) hintNodes[k] = true
  })
  const missingTextures = new Set()
  const maps = ['normalTexture', 'occlusionTexture', 'emissiveTexture']
  materials.forEach((m, i) => {
    const p = m.pbrMetallicRoughness ?? {}
    for (const map of [p.baseColorTexture, p.metallicRoughnessTexture, ...maps.map((k) => m[k])]) {
      if (!map) continue
      const tex = doc.textures?.[map.index]
      const src =
        tex?.source ??
        tex?.extensions?.KHR_texture_basisu?.source ??
        tex?.extensions?.EXT_texture_webp?.source
      if (!hasIndex(doc.images, src)) missingTextures.add(i)
    }
  })
  if (missingTextures.size)
    error(
      'texture-source',
      'Missing texture or image on material ' + [...missingTextures].join(', ') + '.',
      'Relink the texture and embed the original image.',
    )
  meshes.forEach((m, i) => {
    const k = classify(m.name)
    if (Object.hasOwn(hintNodes, k)) hintNodes[k] = true
    const list = targetList(m)
    for (const key of list) result.targets[key] = (result.targets[key] ?? 0) + 1
    const prims = m.primitives ?? []
    if (!prims.length) error('empty-mesh', 'Mesh ' + i + ' has no primitives.', 'Export visible geometry.')
    if (prims.some((p) => (p.targets?.length ?? 0) !== list.length))
      error(
        'target-count',
        'Mesh ' + i + ' has inconsistent target counts.',
        'Give each primitive the same target order.',
      )
    prims.forEach((p, j) => {
      const id = 'Mesh ' + i + ', primitive ' + j,
        attr = p.attributes ?? {}
      const count = doc.accessors?.[attr.POSITION]?.count ?? 0
      const n = p.indices == null ? count : (doc.accessors?.[p.indices]?.count ?? 0)
      if (!count || !n)
        error(
          'geometry',
          id + ' lacks readable positions or indices.',
          'Inspect its accessors and buffer views.',
        )
      stats.vertices += count
      const primitiveMode = p.mode ?? 4
      if (primitiveMode === 4) stats.triangles += Math.floor(n / 3)
      else if ([5, 6].includes(primitiveMode)) stats.triangles += Math.max(0, n - 2)
      else
        check(
          'primitive-mode',
          id + ' uses non-triangle geometry.',
          'Check that the chosen app renders it.',
        )
      if (attr.NORMAL == null)
        check(
          'normals',
          id + ' omits normals.',
          'Inspect shading under side light and export normals if needed.',
        )
      if (p.material != null && !hasIndex(materials, p.material))
        error(
          'material-index',
          id + ' references a missing material.',
          'Restore a valid material assignment.',
        )
      const mat = materials[p.material] ?? {}
      const pbr = mat.pbrMetallicRoughness ?? {}
      const uvMissing = [
        pbr.baseColorTexture,
        pbr.metallicRoughnessTexture,
        ...maps.map((k) => mat[k]),
      ].some(
        (tex) =>
          tex &&
          attr['TEXCOORD_' + (tex.extensions?.KHR_texture_transform?.texCoord ?? tex.texCoord ?? 0)] ==
            null,
      )
      if (uvMissing)
        error(
          'uv-set',
          id + ' has a texture without its requested UV set.',
          'Restore that UV channel or correct the texture coordinates.',
        )
      if (
        instances[i].some((n) => nodes[n].skin != null) &&
        (attr.JOINTS_0 == null || attr.WEIGHTS_0 == null)
      )
        error(
          'weight-data',
          id + ' has a skin but no complete joint and weight pair.',
          'Bind its vertices and export joint slots and weights.',
        )
      if (attr.WEIGHTS_1 != null)
        check(
          'extra-weights',
          id + ' has additional skin influences.',
          'Compare bending in the editor and in the intended host.',
        )
      if (p.targets?.some((t) => Object.values(t).some((a) => doc.accessors?.[a]?.count !== count)))
        error(
          'morph-layout',
          id + ' has target data with a different vertex count.',
          'Restore vertex correspondence or rebuild affected targets.',
        )
    })
  })
  if (maxTriangles && stats.triangles > maxTriangles)
    check(
      'budget',
      stats.triangles + ' stored triangles exceed the selected ' + maxTriangles + ' budget.',
      'Reduce static surfaces first. Compare lip and eyelid seams after export.',
    )
  if (v0 || v1) {
    const slots = v1
      ? Object.entries(v1.humanoid?.humanBones ?? {}).map(([key, b]) => [key, b.node])
      : (v0.humanoid?.humanBones ?? []).map((b) => [b.bone, b.node])
    const map = Object.fromEntries(slots)
    if (slots.length !== Object.keys(map).length)
      error(
        'repeated-slot',
        'More than one node was assigned to a humanoid slot.',
        'Resolve duplicate assignments.',
      )
    const { missing, invalid } = checkMapping(doc, map, !!v0, tree)
    if (missing.length)
      error(
        'missing-bones',
        'Required mapping missing for ' + missing.join(', ') + '.',
        'Fit or map the missing slots in a VRM editor.',
      )
    if (invalid.length)
      error(
        'bone-order',
        invalid.slice(0, 6).join('. '),
        'Check parents, scale, uniqueness and the active scene.',
      )
    if (v1 && (!v1.meta?.name || !v1.meta?.authors?.length || !v1.meta?.licenseUrl))
      error(
        'metadata',
        'Required VRM 1 metadata is incomplete.',
        'Review title, authors and usage settings.',
      )
    result.bones = roles.filter((r) => map[r] != null)
  } else if (human) {
    const guess = guessBones(doc)
    result.bones = roles.filter((r) => guess[r] != null)
    const absent = required.filter((r) => guess[r] == null)
    if (!skinned)
      step(
        'fit-rig',
        'No skinned mesh nodes.',
        'Check for rigid bone parenting. Fit a humanoid and test an elbow before face work.',
      )
    else if (absent.length)
      step(
        'map-rig',
        'No unambiguous name match for ' + absent.join(', ') + '.',
        'Map joints by position and hierarchy. Unfamiliar joint names alone do not prove a bone is absent.',
      )
    else
      step(
        'review-map',
        'Candidate names cover the required VRM 1 joints.',
        'Confirm left and right, hierarchy, direction and T-pose before building a VRM.',
      )
  } else if (mode === 'undetermined')
    step(
      'choose',
      skinned ? 'Skinned GLB with an unfamiliar skeleton.' : 'Unskinned GLB.',
      'Choose avatar, creature or item before deciding whether it needs a body rig.',
    )
  else if (mode === 'creature')
    step(
      'creature',
      'Custom character layout selected.',
      'Check the target app supports this skeleton. Plan a humanoid proxy if the app requires one.',
    )
  function expression(index, ex, legacy, label) {
    const binds = legacy ? (ex.binds ?? []) : (ex.morphTargetBinds ?? [])
    if (
      !binds.length &&
      !ex.materialValues?.length &&
      !ex.materialColorBinds?.length &&
      !ex.textureTransformBinds?.length
    )
      check(
        'empty-expression',
        'Expression ' + index + ' has no binds.',
        'Check for an intentional placeholder before making a new control.',
      )
    let live = false
    for (const b of binds) {
      const m = legacy ? b.mesh : nodes[b.node]?.mesh,
        target = b.index
      const limit = legacy ? 100 : 1
      const fault =
        !hasIndex(meshes, m) ||
        !meshes[m].primitives?.length ||
        meshes[m].primitives.some((p) => !hasIndex(p.targets, target))
      if (fault)
        error(
          'expression-index',
          'An expression points at missing geometry or a missing target.',
          'Check ' + (legacy ? 'the mesh' : 'the node') + ' and target index in the exported file.',
        )
      else if (!Number.isFinite(b.weight) || b.weight < 0 || b.weight > limit)
        error(
          'expression-weight',
          'A bind weight falls outside 0–' + limit + '.',
          'Use the weight scale for this VRM version.',
        )
      else if (b.weight > 0) live = true
    }
    if (binds.length && !live && binds.every((b) => b.weight === 0))
      check(
        'zero-bind',
        'A morph expression has only zero weights.',
        'Move its slider and confirm whether it should affect the mesh.',
      )
    if (live) result.bindings[label] = (result.bindings[label] ?? 0) + 1
  }
  groups.forEach((ex, i) =>
    expression(
      i,
      ex,
      true,
      classify(ex.presetName && ex.presetName !== 'unknown' ? ex.presetName : ex.name),
    ),
  )
  exp1.forEach(([name, ex], i) => expression(i, ex, false, classify(name)))
  const sg = physics?.springs ?? v0?.secondaryAnimation?.boneGroups ?? []
  sg.forEach((s, i) => {
    const joints = physics ? (s.joints ?? []).map((o) => o.node) : (s.bones ?? [])
    const cols = physics?.colliderGroups ?? v0?.secondaryAnimation?.colliderGroups
    if (
      !joints.length ||
      joints.some((j) => !hasIndex(nodes, j)) ||
      (s.center != null && s.center !== -1 && !hasIndex(nodes, s.center)) ||
      s.colliderGroups?.some((j) => !hasIndex(cols, j))
    )
      error(
        'spring-ref',
        'Spring group ' + i + ' has a missing joint, centre or collider group.',
        'Remap the chain against the final node table.',
      )
    else if (physics && joints.some((j, k) => k && !tree.below(j, joints[k - 1])))
      check(
        'spring-order',
        'Spring ' + i + ' leaves the parent chain.',
        'Trace each joint to the preceding one.',
      )
  })
  const colliders = physics?.colliders ?? v0?.secondaryAnimation?.colliderGroups ?? []
  if (
    colliders.some((c) => !hasIndex(nodes, c.node)) ||
    physics?.colliderGroups?.some((c) => c.colliders?.some((i) => !hasIndex(colliders, i)))
  )
    error(
      'collider-ref',
      'A collider refers to a missing node or collider.',
      'Reassign colliders in rest space.',
    )
  if (sg.length && !colliders.length)
    check(
      'spring-clearance',
      'Spring motion is present without colliders.',
      'Inspect the swing near solid surfaces. Add colliders only if necessary.',
    )
  const t = result.targets,
    b = result.bindings
  if (focus === 'full' || focus === 'auto') {
    const faceHint =
      t.blink ||
      t.blinkLeft ||
      t.blinkRight ||
      t.jaw ||
      t.aa ||
      t.ih ||
      t.ou ||
      t.ee ||
      t.oh ||
      t.happy ||
      b.blink ||
      b.blinkLeft ||
      b.blinkRight ||
      b.aa ||
      b.jaw ||
      b.happy
    if (!Object.keys(t).length && (human || skinned))
      step(
        'no-morphs',
        'No morph targets are listed.',
        'Check bone-driven motion and material changes before rebuilding lips or lids.',
      )
    else if (Object.keys(t).length && !faceHint)
      step(
        'unknown-face',
        'No recognised speech, blink or smile target names.',
        'Preview the unnamed or custom shapes. Body controls alone cannot establish face support.',
      )
    if (!human && faceHint)
      step(
        'inspect-targets',
        'Potential facial controls found.',
        'Preview their actual motion before choosing a humanoid workflow.',
      )
  }
  if (eyes) {
    if (!b.blink && !(b.blinkLeft && b.blinkRight)) {
      if (t.blink || (t.blinkLeft && t.blinkRight))
        step(
          'bind-blink',
          'Blink candidates exist without complete recognised VRM blink binds.',
          'Confirm lid movement and map the working targets.',
        )
      else
        check(
          'blink-test',
          'Independent eyelid closure is unverified.',
          'Test each eye in the editor. Check alternate control names or a bone-driven face.',
        )
    }
  }
  if (speech) {
    if (!b.aa && !b.jaw)
      step(
        'speech',
        t.jaw || t.aa
          ? 'A mouth opening candidate has no recognised opening bind.'
          : 'A mapped mouth opening is unconfirmed.',
        t.jaw || t.aa
          ? 'Move the existing candidate at low and full input before binding it.'
          : 'Locate jaw motion, vowel shapes or an alternative talking control.',
      )
    else if (['aa', 'ih', 'ou', 'ee', 'oh'].some((v) => !b[v]))
      check(
        'vowels',
        'The five standard vowel morph binds are incomplete.',
        'Check whether the intended tracker uses vowels, jaw tracking or a custom mapping.',
      )
  }
  if (human)
    manual('Turn and nod, raise each arm and compare the rest silhouette. Check left and right separately.')
  if (eyes) manual('Check each eyelid at low and full input. Repeat during a head turn.')
  if (speech)
    manual(
      'Test the intended speech controls at small and full inputs. Compare direct and tracked movement.',
    )
  if (focus === 'full') manual('Check a smile alone and combined with speech if both are intended.')
  if (mode === 'item')
    manual('Check local pivot, size, material and attachment during movement. A loose item may be rigid.')
  if (mode === 'creature') manual('Pose the actual appendages and check their motion against the design.')
  for (const role of ['hair', 'garment', 'appendage'])
    if (t[role] || hintNodes[role])
      manual(
        {
          hair: 'Look for hair sliding through the face or collar during head turns.',
          garment: 'Compare clothing clearance and fabric stretch in arm lifts and bends.',
          appendage:
            'Sweep the tail, ear or wing through its full range and check contact and return to rest.',
        }[role],
      )
  if (sg.length)
    manual('Turn and stop. Check anchor drift, damping and collision clearance with and without physics.')
  manual('Compare matched views in the intended app. Record the device and frame rate there.')
  return result
}
export function ordered(report) {
  return ['error', 'check', 'step'].flatMap((level) => report.findings.filter((f) => f.level === level))
}
