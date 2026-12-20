import fs from 'node:fs'
import validator from 'gltf-validator'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { VRMLoaderPlugin } from '@pixiv/three-vrm'
const f = fs.readFileSync(process.argv[2] || 'test.vrm')
const a = await validator.validateBytes(new Uint8Array(f), { maxIssues: 300 })
console.log(
  [a.issues.numErrors, a.issues.numWarnings],
  a.issues.messages.slice(0, 6),
  a.info.totalTriangleCount,
)
if (a.issues.numErrors) throw Error('Invalid glTF')
globalThis.self = globalThis
globalThis.createImageBitmap = async (b) => {
  let d = new DataView(await b.arrayBuffer())
  return { width: d.getUint32(16), height: d.getUint32(20), close() {} }
}
globalThis.ProgressEvent = class ProgressEvent {
  constructor(type, props) {
    this.type = type
    Object.assign(this, props)
  }
}
let loader = new GLTFLoader()
loader.register((parser) => new VRMLoaderPlugin(parser))
let gltf = await loader.parseAsync(f.buffer.slice(f.byteOffset, f.byteOffset + f.byteLength), '')
const v = gltf.userData.vrm
console.log(
  'vrm',
  v.meta.name || v.meta.title,
  'joints',
  v.springBoneManager.joints.size,
  Object.keys(v.expressionManager.expressionMap).length,
)
for (let i = 0; i < 100; i++) {
  let h = v.humanoid.getNormalizedBoneNode('head')
  h.rotation.y = 0.65 * Math.sin(i * 0.08)
  h.rotation.x = 0.32 * Math.sin(i * 0.24)
  v.expressionManager.setValue('aa', Math.abs(Math.cos(i * 0.3)))
  v.expressionManager.setValue('blink', Math.max(0, Math.sin(i * 0.2)) ** 18)
  v.update(1 / 60)
}
v.scene.traverse((o) => {
  if (o.isBone && !o.matrixWorld.elements.every(Number.isFinite)) throw new Error('bad bone ' + o.name)
})
console.log('ok')
const frames = []
v.humanoid.resetNormalizedPose()
v.expressionManager.resetValues()
console.log(Object.keys(v.expressionManager.expressionMap).slice(0, 18))
const bone = (name) => v.humanoid.getNormalizedBoneNode(name)
const g = (x, w) => Math.exp(-(x * x) / (w * w))
const em = v.expressionManager
const set = (n, f) => em.setValue(n, Math.max(0, Math.min(1, f)))
const { PI, sin, cos } = Math
const eye = (s) => v.humanoid.getRawBoneNode(s + 'Eye')
v.lookAt.autoUpdate = false
const hand = v.scene.getObjectByName('Hands')
const list = []
v.scene.traverse((o) => {
  if (o.morphTargetInfluences?.length) list.push(o)
})
console.log(list.map((o) => o.name))
const ease = (x) => {
  x = THREE.MathUtils.clamp(x, 0, 1)
  return x * x * (3 - 2 * x)
}
const y0 = bone('hips').position.y
const gauss = (t, at, w) => g(t - at, w)
const fps = +(process.argv[3] || 60)
const s = hand.skeleton
const id = (n) => s.bones.findIndex((b) => b.name == n)
const xf = (n) => new THREE.Matrix4().multiplyMatrices(s.bones[id(n)].matrixWorld, s.boneInverses[id(n)])
const vec = (n, x, y, z) => new THREE.Vector3(-x / 1000, y / 1000, -z / 1000).applyMatrix4(xf(n))
const errors = [],
  distances = [],
  pivots = [],
  ang = [],
  bounces = []
for (let i = -2 * fps; i < fps * 14; i++) {
  let t = Math.max(i, 0) / fps
  let e = (a, w) => gauss(t, a, w)
  const r = (a, b) => ease((t - a) / (b - a))
  const wave = r(10.04, 10.93) - r(12.04, 12.98)
  for (let side of ['right', 'left']) {
    const d = side == 'left' ? 1 : -1,
      k = d == 1 ? wave : 0
    bone(side + 'Shoulder').rotation.z = -d * 0.21 * k
    bone(side + 'UpperArm').rotation.z = d * (1.225 - k * 1.36 + 0.026 * sin((PI * 2 * t) / 3.5))
    bone(side + 'LowerArm').rotation.set(
      0,
      d * (0.075 + 0.1 * k),
      -d * k * (1.12 + 0.164 * sin((t - 11.24) * 7.2)),
    )
    bone(side + 'Hand').rotation.set(
      1.36 * k,
      0.035 * d,
      d * (0.04 + k * 0.225 * sin((t - 11.24) * 7.2 - 0.27)),
    )
    for (let finger of ['Index', 'Middle', 'Ring', 'Little'])
      for (let joint of ['Proximal', 'Intermediate', 'Distal'])
        bone(side + finger + joint).rotation.z = d * (0.15 + 0.044 * sin(t * PI)) * (1 - 0.92 * k)
  }
  let lift = 0.009 * e(9.6, 0.35) + 0.013 * e(11.3, 0.33)
  bone('hips').position.y = y0 + lift + 0.002 * sin((PI * t * 4) / 7)
  const nod =
    0.072 * e(1.04, 0.45) -
    0.048 * e(2.71, 0.6) +
    0.096 * e(3.23, 0.38) -
    0.079 * e(4.99, 0.48) +
    0.126 * e(5.87, 0.44) -
    0.118 * e(6.24, 0.52) +
    0.188 * e(7.89, 0.64) +
    0.12 * e(8.75, 0.5) -
    0.081 * e(9.9, 0.27) +
    0.087 * e(11.81, 0.44)
  const turn =
    0.093 * e(1.54, 0.48) +
    0.284 * e(2.58, 0.9) +
    0.21 * e(3.39, 0.6) -
    0.382 * e(5.0, 0.71) -
    0.41 * e(6.13, 0.58) -
    0.094 * e(7.19, 0.42) +
    0.085 * e(8.63, 0.54) -
    0.194 * e(9.89, 0.66) +
    0.172 * e(11.17, 0.66) -
    0.084 * e(12.8, 0.68)
  const tilt =
    0.064 * e(0.77, 0.44) -
    0.105 * e(2.7, 0.64) +
    0.117 * e(3.43, 0.51) -
    0.149 * e(4.76, 0.45) +
    0.158 * e(5.31, 0.38) -
    0.231 * e(5.9, 0.42) +
    0.16 * e(6.4, 0.32) -
    0.076 * e(7.9, 0.56) +
    0.104 * e(8.83, 0.59) -
    0.148 * e(10.1, 0.32) +
    0.142 * e(11.59, 0.53)
  bone('upperChest').rotation.set(
    0.027 * sin((PI * t * 6) / 7) - 0.067 * e(8.97, 0.29) + 0.078 * e(10.13, 0.29),
    turn * 0.25,
    0.024 * sin((t * PI * 4) / 7) - wave * 0.047 + 0.047 * e(9.95, 0.69),
  )
  bone('neck').rotation.set(nod * 0.23, turn * 0.26, tilt * 0.17)
  bone('head').rotation.set(
    nod * 0.77 + 0.014 * sin(PI * t),
    turn * 0.7 + 0.041 * sin((t * PI * 6) / 7),
    tilt * 0.83,
  )
  const blink = e(2.03, 0.106) + e(4.91, 0.095) + e(7.3, 0.102) + e(9.86, 0.105) + e(12.61, 0.087)
  const wink = r(0.63, 0.846) - r(1.39, 1.61)
  const smile =
    0.61 * e(0.43, 0.42) +
    0.49 * e(3.73, 0.48) +
    0.65 * e(6.72, 0.49) +
    0.76 * e(9.96, 0.44) +
    0.67 * e(11.55, 0.57)
  em.resetValues()
  set('HideClip', +(t >= 1.0 && t < 7.8))
  set('HideCuff', +(t >= 2.05 && t < 6.3))
  set('HideChoker', +(t >= 3.1 && t < 5.05))
  set('blink', blink * 1.12)
  set('blinkRight', wink)
  set('happy', smile * (1 - blink) * (1 - wink))
  set('Smile', 0.73 * e(2.47, 0.52) + 0.89 * e(4.18, 0.42) + 0.51 * e(7.22, 0.45) + 0.83 * e(13.14, 0.39))
  set('Grin', 0.66 * e(3.91, 0.51) + 0.42 * e(6.82, 0.45))
  set('Smirk', 0.86 * e(1.12, 0.43))
  set('Laugh', 0.38 * e(10.68, 0.214))
  set('aa', 0.31 * e(9.4, 0.117) + 0.28 * e(9.91, 0.142) + 0.51 * e(11.81, 0.125) + 0.29 * e(12.51, 0.12))
  set('ih', 0.49 * e(10.13, 0.13) + 0.54 * e(12.34, 0.114))
  set('oh', 0.46 * e(9.76, 0.135) + 0.54 * e(12.1, 0.11))
  set('ee', 0.32 * e(9.59, 0.117) + 0.52 * e(11.52, 0.104))
  v.update(1 / fps)
  for (let side of ['left', 'right'])
    eye(side).rotation.set(
      -0.38 * nod - 0.029 * sin(t * PI),
      -0.42 * turn + 0.04 * sin((t * PI * 3) / 7),
      0,
    )
  v.scene.updateMatrixWorld(true)
  if (i >= 0) {
    let gap = vec('CharmLink', 76, 1511, -29.6).distanceTo(vec('head', 76, 1511, -29.6))
    let join = vec('CharmLink', 76.5, 1492, -27.7).distanceTo(vec('CharmCross', 76.5, 1492, -27.7))
    let tip = vec('CharmCross', 76.5, 1471, -27.7).distanceTo(vec('head', 76.5, 1471, -27.7))
    let swing = vec('CharmCross', 76.5, 1471, -27.7)
      .sub(vec('CharmLink', 76, 1511, -29.6))
      .normalize()
    let bust =
      vec('BustLeft', 73, 1228, 160)
        .sub(vec('upperChest', 73, 1228, 160))
        .length() * 0.855
    errors.push(join * 1e3)
    pivots.push(gap * 1e3)
    distances.push(tip * 1e3)
    ang.push((Math.acos(-swing.y) * 180) / PI)
    bounces.push(bust * 1e3)
    if (i % (fps / 30) === 0) {
      const M = hand.skeleton.bones.map((o, j) =>
        new THREE.Matrix4().multiplyMatrices(o.matrixWorld, hand.skeleton.boneInverses[j]).toArray(),
      )
      if (!M.flat().every(Number.isFinite)) throw Error('nonfinite matrices')
      const shapes = {}
      for (let m of list) shapes[m.name] = m.morphTargetInfluences
      frames.push(JSON.parse(JSON.stringify({ M, shapes })))
    }
  }
}
for (let q of [pivots, errors, distances, ang, bounces]) {
  let max = Math.max(...q),
    at = q.indexOf(max) / fps
  let sorted = q.toSorted((a, b) => a - b)
  console.log(
    fps,
    'median',
    sorted[Math.floor(0.5 * q.length)],
    'p90',
    sorted[Math.floor(0.9 * q.length)],
    'max',
    max,
    'at',
    at,
  )
}
if (process.argv[4] != 'test')
  fs.writeFileSync(process.argv[4] === 'v18' ? 'anim18.json' : 'anim17.json', JSON.stringify(frames))
