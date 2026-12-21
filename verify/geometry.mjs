// Operate on decoded Three.js attributes, including interleaved and sparse data.
export function scanGeometry(report, asset) {
  const totals = {
    primitives: 0,
    degenerate: 0,
    duplicate: 0,
    overlapSkipped: 0,
    invalidIndices: 0,
    invalidWeights: 0,
    invalidPositions: 0,
    invalidNormals: 0,
    emptyMorphs: 0,
    unweightedSlots: 0,
    missingSkin: 0,
  }
  const used = new Map()
  const locations = {}
  function bump(key, label, count = 1) {
    totals[key] += count
    locations[key] ??= label
  }
  asset.scene.traverse((o) => {
    if (!o.isMesh || (o.isSkinnedMesh && o.userData?.isOutline)) return
    const association = asset.parser.associations.get(o) ?? {}
    if (association.meshes == null) return
    const id = 'mesh ' + association.meshes + ', primitive ' + (association.primitives ?? 0)
    const g = o.geometry,
      p = g.attributes.position,
      n = g.attributes.normal
    if (!p?.count) {
      bump('invalidPositions', id)
      return
    }
    totals.primitives++
    const a = g.attributes.skinIndex,
      w = g.attributes.skinWeight
    const joints = o.skeleton?.bones ?? []
    if (o.isSkinnedMesh && (!a || !w || !joints.length)) bump('missingSkin', id)
    if (joints.length && !used.has(o.skeleton)) used.set(o.skeleton, new Set())
    const extra = g.attributes.weights_1
    for (let i = 0; i < p.count; i++) {
      if (!Number.isFinite(p.getX(i) + p.getY(i) + p.getZ(i))) bump('invalidPositions', id)
      if (n && !(Math.abs(Math.hypot(n.getX(i), n.getY(i), n.getZ(i)) - 1) < 0.02))
        bump('invalidNormals', id)
      if (a && w && o.isSkinnedMesh) {
        let sum = 0
        for (let j = 0; j < 4; j++) {
          const slot = a.getComponent(i, j),
            wt = w.getComponent(i, j)
          if (!Number.isInteger(slot) || slot < 0 || slot >= joints.length) bump('invalidIndices', id)
          if (!(wt >= 0 && wt <= 1)) bump('invalidWeights', id)
          sum += wt
          if (wt > 0) used.get(o.skeleton)?.add(slot)
        }
        if (!extra && !(Math.abs(sum - 1) < 0.002)) bump('invalidWeights', id)
      }
    }
    const targets = g.morphAttributes.position ?? []
    for (let k = 0; k < targets.length; k++) {
      const t = targets[k]
      let moves = false
      for (let i = 0; i < t.count; i++) {
        const d = Math.abs(t.getX(i)) + Math.abs(t.getY(i)) + Math.abs(t.getZ(i))
        if (!Number.isFinite(d)) {
          bump('invalidPositions', id)
          break
        }
        if (d > 1e-10) moves = true
      }
      if (!moves) bump('emptyMorphs', id + ', target ' + k)
    }
    const size = g.index?.count ?? p.count
    // Position keys detect coincident triangles even across a UV seam, within this primitive.
    const dedup = size <= 1200000
    const ids = dedup ? new Map() : null
    const key = dedup ? new Int32Array(p.count) : null
    if (dedup) {
      for (let i = 0; i < p.count; i++) {
        const value = p.getX(i) + ',' + p.getY(i) + ',' + p.getZ(i)
        if (!ids.has(value)) ids.set(value, ids.size)
        key[i] = ids.get(value)
      }
    } else bump('overlapSkipped', id)
    const seen = new Set()
    for (let i = 0; i < size; i += 3) {
      const ix = (k) => (g.index ? g.index.getX(k) : k)
      const j = ix(i),
        k = ix(i + 1),
        l = ix(i + 2)
      if (!(j >= 0 && j < p.count && k >= 0 && k < p.count && l >= 0 && l < p.count)) {
        bump('invalidIndices', id)
        continue
      }
      const x = p.getX(k) - p.getX(j),
        y = p.getY(k) - p.getY(j),
        z = p.getZ(k) - p.getZ(j)
      const u = p.getX(l) - p.getX(j),
        v = p.getY(l) - p.getY(j),
        b = p.getZ(l) - p.getZ(j)
      if (y * b === z * v && z * u === x * b && x * v === y * u) {
        bump('degenerate', id)
        continue
      }
      if (dedup) {
        const f = [key[j], key[k], key[l]].sort((a, b) => a - b).join(',')
        if (seen.has(f)) bump('duplicate', id)
        else seen.add(f)
      }
    }
  })
  for (const [s, slots] of used) totals.unweightedSlots += s.bones.length - slots.size
  const messages = {
    invalidIndices: [
      'error',
      'Invalid triangle indices or joint slots',
      'Re-export index and joint data using this skin.',
    ],
    invalidPositions: [
      'error',
      'Missing or non-finite vertex or morph data',
      'Repair the affected geometry before posing.',
    ],
    invalidWeights: [
      'error',
      'Invalid decoded weight values or sums',
      'Repaint or normalise the affected vertices. Check the source with the file validator.',
    ],
    missingSkin: ['error', 'Incomplete skinned objects', 'Resolve the missing joints or weights.'],
    degenerate: [
      'check',
      'Zero-area rest triangles',
      'Check intentional collapses and seams before removing geometry.',
    ],
    duplicate: [
      'check',
      'Coincident rest triangles within one primitive',
      'Check opposite faces and intentional double layers before merging.',
    ],
    emptyMorphs: [
      'check',
      'Targets with no position delta',
      'Check whether these controls animate normals or were exported empty.',
    ],
    invalidNormals: ['check', 'Non-unit normals', 'Inspect shading and repair unintended normal changes.'],
    overlapSkipped: [
      'check',
      'Large primitives skipped for duplicate detection',
      'Inspect overlapping surfaces in the editor.',
    ],
  }
  for (const [key, [level, text, action]] of Object.entries(messages))
    if (totals[key])
      report.findings.push({
        level,
        code: key,
        detail: text + ' (' + totals[key] + '). First at ' + locations[key] + '.',
        action,
      })
  report.geometry = totals
  return report
}
