// Original procedural practice assets. No downloads or private model dependencies.
import * as T from 'three'
import { pack, unpack } from './structure.mjs'
import { build, proposal } from './builder.mjs'
export const samples = {
  orbit: 'Orbit · robot',
  fern: 'Fern · fox pilot',
  indigo: 'Indigo · human',
  pin: 'Star pin · item',
}
export function sample(kind = 'orbit') {
  if (!Object.hasOwn(samples, kind)) throw Error('Choose orbit, fern, indigo or pin.')
  const doc = {
    asset: { version: '2.0', generator: 'AI VTuber Model Tools / practice models' },
    scene: 0,
    scenes: [{ nodes: [] }],
    nodes: [],
    meshes: [],
    materials: [
      {
        name: 'Ceramic',
        doubleSided: true,
        pbrMetallicRoughness: { metallicFactor: 0.03, roughnessFactor: 0.72 },
      },
    ],
    accessors: [],
    bufferViews: [],
  }
  const robot = kind === 'orbit',
    fox = kind === 'fern',
    human = kind === 'indigo',
    pin = kind === 'pin'
  const chunks = []
  let offset = 0
  function put(list, type, component = 5126, bounds = false) {
    const a = component === 5123 ? new Uint16Array(list) : new Float32Array(list)
    const cols = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 }[type]
    const acc = {
      componentType: component,
      type,
      count: list.length / cols,
      bufferView: doc.bufferViews.length,
    }
    if (bounds) {
      acc.min = Array(cols).fill(Infinity)
      acc.max = Array(cols).fill(-Infinity)
      a.forEach((v, i) => {
        const k = i % cols
        acc.min[k] = Math.min(acc.min[k], v)
        acc.max[k] = Math.max(acc.max[k], v)
      })
    }
    doc.bufferViews.push({ buffer: 0, byteOffset: offset, byteLength: a.byteLength })
    chunks.push([offset, new Uint8Array(a.buffer)])
    offset += Math.ceil(a.byteLength / 4) * 4
    return doc.accessors.push(acc) - 1
  }
  const bones = {},
    rest = [],
    ibm = []
  function joint(name, parent, x, y, z = 0) {
    const base = bones[parent]
    const translation = [x, y, z].map((value, i) => value - (rest[base]?.[i] ?? 0))
    const node = { name: fox ? 'mixamorig:' + name[0].toUpperCase() + name.slice(1) : name, translation }
    const index = doc.nodes.push(node) - 1
    if (base != null) (doc.nodes[base].children ??= []).push(index)
    else doc.scenes[0].nodes.push(index)
    bones[name] = index
    rest.push([x, y, z])
    ibm.push(...new T.Matrix4().makeTranslation(-x, -y, -z).toArray())
  }
  const hip = robot ? 0.56 : fox ? 0.68 : 0.86,
    shoulder = hip + 0.422,
    head = hip + 0.573
  const L = human ? 0.335 : robot ? 0.236 : 0.274
  if (!pin) {
    joint('hips', null, 0, hip)
    joint('spine', 'hips', 0, hip + 0.14)
    joint('chest', 'spine', 0, hip + 0.325)
    joint('neck', 'chest', 0, shoulder + 0.063)
    joint('head', 'neck', 0, head)
    for (const [side, d] of [
      ['left', 1],
      ['right', -1],
    ]) {
      joint(side + 'UpperArm', 'chest', d * 0.206, shoulder)
      joint(side + 'LowerArm', side + 'UpperArm', d * (0.206 + L), shoulder)
      joint(side + 'Hand', side + 'LowerArm', d * (0.206 + 2 * L), shoulder)
      joint(side + 'UpperLeg', 'hips', d * 0.103, hip)
      joint(side + 'LowerLeg', side + 'UpperLeg', d * 0.103, hip * 0.56)
      joint(side + 'Foot', side + 'LowerLeg', d * 0.103, 0.101)
    }
    doc.skins = [{ inverseBindMatrices: put(ibm, 'MAT4'), skeleton: 0, joints: rest.map((_, i) => i) }]
  }
  const ivory = 0xffebc8,
    navy = 0x17203c,
    ink = 0x0c112b,
    teal = 0x1fb4ab,
    light = 0x7affed,
    orange = 0xe97735,
    gold = 0xffba42,
    purple = 0x8361e8
  const cloth = robot ? ivory : fox ? 0x286c7d : purple
  const skin = robot ? navy : fox ? orange : 0x995039
  const block = () => ({ p: [], n: [], c: [], j: [], w: [], t: [], pieces: [] })
  let data = block()
  function part(bone, color, x, y, z, rx, ry, rz, tag = '', roll = 0, shape = 'ball') {
    const geom =
      shape === 'cone'
        ? new T.ConeGeometry(1, 2, 14)
        : Array.isArray(shape)
          ? new T.SphereGeometry(1, 44, 12, 0, Math.PI * 2, shape[0], shape[1])
          : new T.SphereGeometry(1, 20, 14)
    geom.scale(rx, ry, rz)
    geom.rotateZ(roll)
    geom.translate(x, y, z)
    const base = data.p.length / 3
    const { position, normal } = geom.attributes
    const col = new T.Color(color).toArray()
    data.p.push(...position.array)
    data.n.push(...normal.array)
    for (let i = 0; i < position.count; i++) {
      data.c.push(...col)
      data.j.push(bones[bone] ?? 0, 0, 0, 0)
      data.w.push(1, 0, 0, 0)
    }
    for (const i of geom.index.array) data.t.push(i + base)
    data.pieces.push({ tag, base, end: data.p.length / 3, x, y, z })
    geom.dispose()
  }
  function star(bone, x, y, z, r) {
    for (let i = 0; i < 5; i++) {
      const a = (i * 2 * Math.PI) / 5
      part(
        bone,
        gold,
        x - Math.sin(a) * r * 0.45,
        y + Math.cos(a) * r * 0.45,
        z,
        r * 0.32,
        r * 0.55,
        r * 0.16,
        '',
        a,
        'cone',
      )
    }
    part(bone, ivory, x, y, z + r * 0.12, r * 0.35, r * 0.35, r * 0.15)
  }
  function flush(name, targets = []) {
    const a = {
      POSITION: put(data.p, 'VEC3', 5126, true),
      NORMAL: put(data.n, 'VEC3'),
      COLOR_0: put(data.c, 'VEC3'),
    }
    if (!pin) {
      a.JOINTS_0 = put(data.j, 'VEC4', 5123)
      a.WEIGHTS_0 = put(data.w, 'VEC4')
    }
    const prim = { attributes: a, indices: put(data.t, 'SCALAR', 5123), material: 0 }
    const mesh = { name, primitives: [prim] }
    if (targets.length) {
      mesh.extras = { targetNames: targets }
      mesh.weights = targets.map(() => 0)
      prim.targets = targets.map((key) => {
        const delta = new Float32Array(data.p.length)
        for (const { tag, base, end, x, y } of data.pieces)
          for (let i = base; i < end; i++) {
            const j = i * 3,
              u = data.p[j] - x,
              v = data.p[j + 1] - y
            if (tag === key && key.startsWith('blink')) delta[j + 1] = -v * 0.93
            if (tag === 'lip') {
              const scale = {
                aa: [0.1, 3.5],
                ih: [0.28, 0.64],
                ou: [-0.52, 2.1],
                ee: [0.38, 0.85],
                oh: [-0.28, 3.0],
              }[key]
              if (scale) {
                delta[j] = u * scale[0]
                delta[j + 1] = (v - 0.006) * scale[1]
                // Follow the chin as the lower edge of the mouth descends.
                delta[j + 2] = delta[j + 1] * 0.41
              }
              if (key === 'happy') {
                delta[j] = u * 0.24
                delta[j + 1] = 0.023 * (u / 0.044) ** 2
              }
            }
            if (tag === 'tail' && key === 'tailCurl') delta[j] += 0.135 * (data.p[j + 1] - hip + 0.23)
            if (tag === 'coat' && key === 'coatFlare') delta[j] = u * 0.32 * (1 - (v + 0.14) / 0.28)
          }
        return { POSITION: put([...delta], 'VEC3', 5126, true) }
      })
    }
    const node = { name, mesh: doc.meshes.push(mesh) - 1 }
    if (!pin) node.skin = 0
    doc.scenes[0].nodes.push(doc.nodes.push(node) - 1)
    data = block()
  }
  if (pin) {
    part('', teal, 0, 0, 0, 0.047, 0.047, 0.009)
    part('', navy, 0, 0, 0.005, 0.042, 0.042, 0.009)
    star('', 0, 0, 0.018, 0.037)
    flush('Pin')
  } else {
    const leg = hip - 0.1
    part('hips', navy, 0, hip + 0.025, 0, 0.19, 0.128, 0.126)
    part('spine', navy, 0, hip + 0.175, 0, 0.149, 0.193, 0.114)
    part('chest', cloth, 0, hip + 0.31, 0, 0.219, 0.187, 0.149)
    part('neck', skin, 0, shoulder + 0.081, 0, 0.082, 0.156, 0.075)
    part('chest', robot ? teal : fox ? gold : 0xff7868, 0, shoulder + 0.025, 0.005, 0.167, 0.064, 0.132)
    part('chest', navy, 0, hip + 0.309, 0.14, 0.071, 0.071, 0.017)
    star('chest', 0, hip + 0.31, 0.165, 0.049)
    for (const [side, d] of [
      ['left', 1],
      ['right', -1],
    ]) {
      const a = side + 'UpperArm',
        b = side + 'LowerArm',
        h = side + 'Hand',
        c = side + 'UpperLeg',
        k = side + 'LowerLeg',
        f = side + 'Foot'
      part(a, cloth, d * 0.22, shoulder, 0, 0.094, 0.094, 0.094)
      part(a, robot ? teal : cloth, d * (0.206 + 0.48 * L), shoulder, 0, L * 0.56, 0.064, 0.064)
      part(b, navy, d * (0.206 + L), shoulder, 0, 0.069, 0.065, 0.065)
      part(b, cloth, d * (0.206 + 1.51 * L), shoulder, 0, L * 0.51, 0.075, 0.075)
      part(b, robot ? teal : navy, d * (0.206 + 1.9 * L), shoulder, 0, 0.034, 0.075, 0.075)
      part(h, skin, d * (0.206 + 2 * L + 0.039), shoulder, 0, 0.09, 0.061, 0.053)
      part(h, skin, d * (0.206 + 2 * L + 0.023), shoulder, 0.051, 0.045, 0.029, 0.025)
      part(c, navy, d * 0.103, hip - leg * 0.232, 0, 0.082, leg * 0.293, 0.088)
      part(k, robot ? teal : navy, d * 0.103, hip * 0.56, 0, 0.078, 0.076, 0.078)
      part(k, robot ? ivory : 0x343655, d * 0.103, 0.1 + leg * 0.255, 0, 0.08, leg * 0.296, 0.087)
      part(f, robot ? teal : cloth, d * 0.103, 0.079, 0.022, 0.093, 0.078, 0.14)
      part(f, navy, d * 0.103, 0.028, 0.034, 0.093, 0.028, 0.14)
    }
    const y = head + (human ? 0.115 : 0.14)
    const R = human ? 0.164 : robot ? 0.236 : 0.205
    if (!robot) part('head', skin, 0, y, 0, R, 0.209, 0.182)
    if (robot) {
      // Three bands share a rim, avoiding intersecting ellipsoids around the display.
      const cap = 0.84
      for (const [t, length, color] of [
        [0, cap, ivory],
        [cap, Math.PI - 2 * cap, ink],
        [Math.PI - cap, cap, ivory],
      ])
        part('head', color, 0, y, 0, R, 0.215, 0.196, '', 0, [t, length])
      part('head', teal, 0, y + 0.232, 0, 0.012, 0.055, 0.012)
      part('head', gold, 0, y + 0.29, 0, 0.036, 0.036, 0.036)
    }
    if (human) {
      part('head', 0x301c46, 0, y + 0.082, -0.039, 0.183, 0.179, 0.172)
      part('head', 0x301c46, -0.097, y + 0.139, 0.081, 0.134, 0.065, 0.078, '', 0.57)
      part('head', 0x56306c, 0.087, y + 0.157, 0.064, 0.111, 0.059, 0.087, '', -0.48)
      part('head', 0x592d66, 0, y + 0.24, -0.062, 0.126, 0.104, 0.124)
      part('head', 0xbf6b49, 0, y - 0.023, 0.173, 0.019, 0.027, 0.022)
    }
    for (const d of [-1, 1]) {
      if (robot) {
        part('head', teal, d * 0.225, y, 0, 0.045, 0.091, 0.088)
        part('head', gold, d * 0.251, y, 0, 0.03, 0.059, 0.052)
      } else if (fox) {
        part('head', orange, 0.128 * d, y + 0.17, 0, 0.091, 0.145, 0.082, '', -0.22 * d, 'cone')
        part('head', navy, 0.138 * d, y + 0.189, 0.037, 0.054, 0.084, 0.045, '', -0.22 * d, 'cone')
        part('head', ivory, 0.047 * d, y - 0.051, 0.147, 0.093, 0.076, 0.055)
        part('head', 0xfcb04d, d * 0.165, y - 0.02, 0.046, 0.068, 0.08, 0.065, '', -0.55 * d)
      } else {
        part('head', skin, d * 0.161, y - 0.016, 0, 0.042, 0.055, 0.037)
        part('head', gold, d * 0.174, y - 0.071, 0.011, 0.018, 0.033, 0.017)
        part('head', 0x341733, d * 0.069, y + 0.069, 0.158, 0.043, 0.008, 0.013, '', -0.07 * d)
      }
      if (!fox)
        part(
          'head',
          robot ? 0x418dc1 : 0xf98774,
          d * (human ? 0.105 : 0.115),
          y - 0.039,
          robot ? 0.169 : 0.14,
          0.025,
          0.012,
          0.011,
        )
    }
    if (fox) part('head', navy, 0, y - 0.026, 0.2, 0.027, 0.019, 0.018)
    flush('Body')
    for (const d of [-1, 1]) {
      const tag = d > 0 ? 'blinkLeft' : 'blinkRight'
      const x = d * (human ? 0.065 : 0.082)
      const z = robot ? 0.181 : human ? 0.166 : 0.163
      if (human) part('head', ivory, x, y + 0.022, z, 0.041, 0.024, 0.012, tag)
      part(
        'head',
        robot ? light : ink,
        x,
        y + 0.022,
        z + 0.008,
        robot ? 0.019 : 0.015,
        human ? 0.023 : 0.034,
        0.011,
        tag,
      )
      if (!robot) part('head', ivory, x + 0.004, y + 0.033, z + 0.017, 0.0045, 0.006, 0.002, tag)
    }
    part(
      'head',
      robot ? light : 0x3b162d,
      0,
      y - 0.064,
      robot ? 0.188 : fox ? 0.206 : 0.176,
      0.044,
      0.008,
      0.008,
      'lip',
    )
    flush(
      'Expression surface',
      fox ? [] : ['blinkLeft', 'blinkRight', 'aa', 'ih', 'ou', 'ee', 'oh', 'happy'],
    )
    if (fox) {
      part('hips', orange, -0.186, hip + 0.072, -0.186, 0.098, 0.301, 0.099, 'tail', 0.79)
      part('hips', ivory, -0.362, hip + 0.26, -0.186, 0.084, 0.141, 0.086, 'tail', 0.79)
      part('hips', cloth, 0, hip + 0.155, 0, 0.182, 0.162, 0.14, 'coat')
      flush('Coat and tail', ['coatFlare', 'tailCurl'])
    }
  }
  doc.buffers = [{ byteLength: offset }]
  const bin = new Uint8Array(offset)
  for (const [i, bytes] of chunks) bin.set(bytes, i)
  return pack(doc, bin)
}

export function practice(kind) {
  const source = sample(kind)
  if (kind === 'pin') return source
  const plan = proposal(unpack(source).doc)
  plan.reviewed = true
  plan.meta.name = samples[kind]
  plan.meta.authors = ['AI VTuber Model Tools']
  return build(source, plan)
}
