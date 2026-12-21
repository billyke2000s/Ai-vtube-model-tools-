// Shared by the local viewer, read-only report and reviewed GLB import.
export const required = ['hips', 'spine', 'head']
export const parents = {
  spine: 'hips',
  chest: 'spine',
  upperChest: 'chest',
  neck: 'upperChest',
  head: 'neck',
  jaw: 'head',
}
export const roles = ['hips', 'spine', 'chest', 'upperChest', 'neck', 'head', 'jaw']
for (const side of ['left', 'right']) {
  for (const limb of ['UpperLeg', 'LowerLeg', 'Foot', 'UpperArm', 'LowerArm', 'Hand'])
    required.push(side + limb)
  for (const names of [
    ['hips', 'UpperLeg', 'LowerLeg', 'Foot', 'Toes'],
    ['upperChest', 'Shoulder', 'UpperArm', 'LowerArm', 'Hand'],
    ['head', 'Eye'],
  ]) {
    let par = names[0]
    for (const n of names.slice(1)) {
      roles.push(side + n)
      parents[side + n] = par
      par = side + n
    }
  }
}
export function hasIndex(list, i) {
  return Number.isInteger(i) && i >= 0 && i < (list?.length ?? 0)
}
export function graph(doc) {
  const nodes = doc.nodes ?? [],
    parent = new Map(),
    errors = []
  nodes.forEach((n, i) => {
    for (const child of n.children ?? []) {
      if (!hasIndex(nodes, child) || parent.has(child))
        errors.push('Invalid or repeated child on node ' + i)
      else parent.set(child, i)
    }
  })
  const done = new Set()
  for (let i = 0; i < nodes.length; i++) {
    const visited = new Set()
    for (let j = i; j != null && !done.has(j); j = parent.get(j)) {
      if (visited.has(j)) {
        errors.push('Cycle at node ' + j)
        break
      }
      visited.add(j)
    }
    for (const idx of visited) done.add(idx)
  }
  const active = new Set()
  const todo = [...(doc.scenes?.[doc.scene ?? 0]?.nodes ?? [])]
  while (todo.length) {
    const i = todo.pop()
    if (!hasIndex(nodes, i)) {
      errors.push('Invalid scene root')
      continue
    }
    if (!active.has(i)) {
      active.add(i)
      todo.push(...(nodes[i].children ?? []))
    }
  }
  function below(i, ancestor) {
    if (errors.length) return false
    for (let p = parent.get(i); p != null; p = parent.get(p)) if (p === ancestor) return true
    return false
  }
  return { active, parent, errors, below }
}
export function checkMapping(doc, map, legacy = false, tree = graph(doc)) {
  const missing = [],
    invalid = [],
    seen = new Set()
  for (const r of legacy ? [...required, 'neck', 'chest'] : required) if (map[r] == null) missing.push(r)
  for (const [role, i] of Object.entries(map)) {
    const label = roles.includes(role) ? role : 'optional slot'
    if (!hasIndex(doc.nodes, i)) {
      invalid.push(label + ' has no valid node')
      continue
    }
    if (seen.has(i)) invalid.push('Repeated bone node ' + i)
    seen.add(i)
    if (doc.scenes?.length && !tree.active.has(i)) invalid.push(label + ' is outside the active scene')
    if (doc.nodes[i].scale?.some((x) => x <= 0)) invalid.push(label + ' has a non-positive scale')
    if (!roles.includes(role)) continue
    let par = parents[role]
    while (par && map[par] == null) par = parents[par]
    if (par && !tree.errors.length && !tree.below(i, map[par]))
      invalid.push(role + ' must descend from ' + par)
  }
  if (map.upperChest != null && map.chest == null) invalid.push('upperChest needs chest')
  return { missing, invalid }
}
export const normalize = (s) =>
  String(s ?? '')
    .toLowerCase()
    .replace(/[^a-z0-9]/g, '')
const dictionary = {
  blinkLeft: ['blinkleft', 'leftblink', 'eyeblinkleft', 'blinkl', 'eyeblinkl', 'winkleft'],
  blinkRight: ['blinkright', 'rightblink', 'eyeblinkright', 'blinkr', 'eyeblinkr', 'winkright'],
  blink: ['blink', 'eyeblink', 'eyesclosed', 'blinkboth'],
  aa: ['a', 'aa', 'visemeaa', 'moutha', 'vrcvaa', 'vrcva', 'fclmtha'],
  ih: ['i', 'ih', 'visemeih', 'mouthi', 'vrcvih', 'fclmthi'],
  ou: ['u', 'ou', 'visemeou', 'mouthu', 'vrcvou', 'fclmthu'],
  ee: ['e', 'ee', 'visemee', 'mouthe', 'vrcve', 'fclmthe'],
  oh: ['o', 'oh', 'visemeoh', 'moutho', 'vrcvoh', 'fclmtho'],
  jaw: ['jawopen', 'openjaw', 'mouthopen', 'openmouth', 'jawdown'],
  happy: ['smile', 'happy', 'joy', 'grin', 'mouthsmile', 'fclalljoy'],
  smileSide: ['mouthsmileleft', 'mouthsmileright', 'smilel', 'smiler'],
  angry: ['angry'],
  sad: ['sad', 'sorrow'],
  relaxed: ['relaxed', 'fun'],
  surprised: ['surprised', 'surprise'],
}
const known = new Map(Object.entries(dictionary).flatMap(([role, names]) => names.map((n) => [n, role])))
export function classify(name) {
  const n = normalize(name)
  if (known.has(n)) return known.get(n)
  if (/^(tail|wing|earflap)/.test(n)) return 'appendage'
  if (/^(coat|skirt|hood|sleeve|jacket|dress|trouser|cloth)/.test(n)) return 'garment'
  if (/^(bangs|hair|fringe|ponytail)/.test(n)) return 'hair'
  if (/^(hide|show|toggle|accessory)/.test(n)) return 'visibility'
  if (/^(lip|tongue|mouth|jaw|cheek|viseme)/.test(n)) return 'otherMouth'
  if (/^(eye|brow|pupil|lid)/.test(n)) return 'otherEye'
  return 'unknown'
}
export const presets = [
  'aa',
  'ih',
  'ou',
  'ee',
  'oh',
  'happy',
  'angry',
  'sad',
  'relaxed',
  'surprised',
  'blink',
  'blinkLeft',
  'blinkRight',
  'lookUp',
  'lookDown',
  'lookLeft',
  'lookRight',
  'neutral',
]
export function targetList(mesh) {
  const count = Math.max(0, ...(mesh.primitives ?? []).map((p) => p.targets?.length ?? 0))
  return Array.from({ length: count }, (_, i) => classify(mesh.extras?.targetNames?.[i]))
}
export function guessBones(doc) {
  const nodes = doc.nodes ?? [],
    candidates = {}
  function add(key, id) {
    ;(candidates[key] ??= []).push(id)
  }
  const aliases = { pelvis: 'hips', spine1: 'chest', spine2: 'upperChest' }
  for (const side of ['left', 'right']) {
    for (const [key, slot] of Object.entries({
      upleg: 'UpperLeg',
      leg: 'LowerLeg',
      arm: 'UpperArm',
      forearm: 'LowerArm',
      toebase: 'Toes',
    }))
      aliases[side + key] = side + slot
  }
  const human = Object.fromEntries(roles.map((r) => [normalize(r), r]))
  const joints = new Set((doc.skins ?? []).flatMap((s) => s.joints ?? []))
  nodes.forEach((n, i) => {
    const key = normalize(n.name).replace(/^mixamorig[0-9]*/, '')
    const slot = Object.hasOwn(human, key) ? human[key] : Object.hasOwn(aliases, key) ? aliases[key] : null
    if (slot && joints.has(i)) add(slot, i)
  })
  return Object.fromEntries(
    roles.flatMap((r) => (candidates[r]?.length === 1 ? [[r, candidates[r][0]]] : [])),
  )
}
export function unpack(input) {
  const bytes = input instanceof Uint8Array ? input : new Uint8Array(input)
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
  const u = (i) => view.getUint32(i, true)
  if (
    bytes.length < 20 ||
    u(0) !== 0x46546c67 ||
    u(4) !== 2 ||
    u(8) !== bytes.length ||
    u(16) !== 0x4e4f534a ||
    u(12) % 4
  )
    throw Error('Expected an intact binary GLB or VRM 2.0 container.')
  const end = 20 + u(12)
  if (end > bytes.length) throw Error('Truncated JSON chunk.')
  const doc = JSON.parse(new TextDecoder().decode(bytes.subarray(20, end)))
  if (doc.asset?.version !== '2.0') throw Error('Expected glTF 2.0.')
  if (end === bytes.length) return { doc, bin: new Uint8Array() }
  if (
    end + 8 > bytes.length ||
    u(end + 4) !== 0x004e4942 ||
    u(end) % 4 ||
    end + 8 + u(end) !== bytes.length
  )
    throw Error('Expected one embedded binary chunk.')
  return { doc, bin: bytes.subarray(end + 8) }
}
export function pack(doc, bin) {
  const json = new TextEncoder().encode(JSON.stringify(doc))
  const j = Math.ceil(json.length / 4) * 4,
    b = Math.ceil(bin.length / 4) * 4
  const bytes = new Uint8Array(28 + j + b),
    view = new DataView(bytes.buffer)
  const u = (i, n) => view.setUint32(i, n, true)
  u(0, 0x46546c67)
  u(4, 2)
  u(8, bytes.length)
  u(12, j)
  u(16, 0x4e4f534a)
  bytes.fill(32, 20, 20 + j)
  bytes.set(json, 20)
  u(20 + j, b)
  u(24 + j, 0x004e4942)
  bytes.set(bin, 28 + j)
  return bytes
}
