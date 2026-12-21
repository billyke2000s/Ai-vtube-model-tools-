// Node-only. Test the saved model with the real loader, without a GPU or network access.
import validator from 'gltf-validator'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { VRMLoaderPlugin } from '@pixiv/three-vrm'
import { inspect } from './audit.mjs'
import { unpack } from './structure.mjs'
import { scanGeometry } from './geometry.mjs'

globalThis.self ??= globalThis
globalThis.createImageBitmap ??= async () => ({ width: 1, height: 1, close() {} })
globalThis.ProgressEvent ??= class {
  constructor(type, props) {
    Object.assign(this, { type }, props)
  }
}
function exercise(asset, report) {
  const rig = asset.userData.vrm
  const state = (report.runtime = { loaded: true, humanoid: !!rig?.humanoid, poses: {}, controls: {} })
  if (!rig?.humanoid) {
    if (report.format !== 'GLB')
      report.findings.push({
        level: 'error',
        code: 'missing-runtime',
        detail: 'The VRM humanoid did not load.',
        action: 'Check the VRM version and rig mapping.',
      })
    return
  }
  const scene = asset.scene
  const meshes = []
  scene.traverse((o) => {
    if (o.isMesh && asset.parser.associations.get(o)?.meshes != null) meshes.push(o)
  })
  const em = rig.expressionManager
  const sync = () => {
    rig.humanoid.update()
    em?.update()
    scene.updateMatrixWorld(true)
  }
  const point = new THREE.Vector3()
  function sample() {
    sync()
    const values = []
    for (const o of meshes) {
      const n = o.geometry.attributes.position.count
      for (let i = 0; i < n; i += Math.max(1, Math.ceil(n / 1800))) {
        o.getVertexPosition(i, point).applyMatrix4(o.matrixWorld)
        values.push(point.x, point.y, point.z)
      }
    }
    return values
  }
  const base = sample()
  state.verticesSampled = base.length / 3
  function peak() {
    const points = sample()
    let delta = 0
    for (let i = 0; i < points.length; i += 3)
      delta = Math.max(
        delta,
        Math.hypot(points[i] - base[i], points[i + 1] - base[i + 1], points[i + 2] - base[i + 2]),
      )
    if (!Number.isFinite(delta)) throw Error('Invalid vertex after posing.')
    return Math.round(delta * 100000) / 100
  }
  for (const [name, axis, angle] of [
    ['head', 'y', 0.52],
    ['leftUpperArm', 'z', 0.65],
    ['rightUpperArm', 'z', -0.65],
  ]) {
    const bone = rig.humanoid.getNormalizedBoneNode(name)
    if (!bone) continue
    const original = bone.quaternion.clone()
    bone.rotation[axis] += angle
    state.poses[name] = peak()
    bone.quaternion.copy(original)
    if (!state.poses[name])
      report.findings.push({
        level: 'check',
        code: 'pose-static',
        detail: 'No sampled displacement on ' + name + ' rotation.',
        action: 'Check bone mapping, weights and small parts in a full pose test.',
      })
  }
  if (!em) return
  sync()
  const weights = () => meshes.flatMap((o) => o.morphTargetInfluences ?? [])
  const neutral = weights()
  for (const name of [
    'blinkLeft',
    'blinkRight',
    'blink',
    'aa',
    'ih',
    'ou',
    'ee',
    'oh',
    'happy',
    'jawOpen',
  ]) {
    if (
      report.face === 'none' ||
      (report.face === 'eyes' && !name.startsWith('blink')) ||
      (report.face === 'speech' && (name.startsWith('blink') || name === 'happy'))
    )
      continue
    const group = em.getExpression(name)
    if (!group) continue
    const prev = em.getValue(name)
    const response = []
    for (const input of [0.1, 1]) {
      em.setValue(name, input)
      const peakMm = peak()
      const changed = weights().filter((w, i) => Math.abs(w - neutral[i]) > 1e-6).length
      response.push({ input, changed, peakMm })
    }
    state.controls[name] = response
    em.setValue(name, prev ?? 0)
    sync()
    if (!response[1].peakMm)
      report.findings.push({
        level: 'check',
        code: 'static-control',
        detail: 'No sampled position response to ' + name + ' at full input.',
        action: 'Check material changes, sparse targets and bind weights in the viewer.',
      })
  }
}
function measure(asset, report, probe) {
  const vrm = asset.userData.vrm
  if (!vrm?.humanoid) throw Error('Measuring controls requires a VRM humanoid.')
  const h = vrm.humanoid,
    em = vrm.expressionManager
  function point(text) {
    if (!/^\d+\/\d+\/\d+$/.test(text)) throw Error('Use mesh/primitive/vertex for each point.')
    const [m, p, v] = text.split('/').map(Number)
    const found = []
    asset.scene.traverse((o) => {
      const loc = asset.parser.associations.get(o)
      if (o.isMesh && loc?.meshes === m && (loc.primitives ?? 0) === p) found.push(o)
    })
    if (found.length !== 1 || v >= found[0].geometry.attributes.position.count)
      throw Error(
        'Expected one visible-scene primitive and a valid vertex per point. Check instances and indices.',
      )
    return () => found[0].getVertexPosition(v, new THREE.Vector3()).applyMatrix4(found[0].matrixWorld)
  }
  const a = point(probe.a),
    b = point(probe.b)
  if (!probe.controls?.length || new Set(probe.controls).size !== probe.controls.length)
    throw Error('Supply one or more distinct runtime controls.')
  const setters = probe.controls.map((name) => {
    const pose = {
      '@head': ['head', 'y', 0.65],
      '@nod': ['head', 'x', 0.34],
      '@left': ['leftUpperArm', 'z', 0.76],
      '@right': ['rightUpperArm', 'z', -0.76],
    }
    if (Object.hasOwn(pose, name)) {
      const [key, axis, radians] = pose[name]
      const bone = h.getNormalizedBoneNode(key)
      if (!bone) throw Error('Mapped pose unavailable.')
      const start = bone.rotation[axis]
      return (value) => {
        bone.rotation[axis] = start + radians * value
      }
    }
    if (!em?.getExpression(name)) throw Error('Unknown runtime control. Check the viewer spelling.')
    return (value) => em.setValue(name, value)
  })
  const mm = (value) => {
    if (!Number.isFinite(value)) throw Error('Non-finite result at a selected vertex.')
    return Math.round(value * 1e6) / 1e3
  }
  let startA, startB
  report.measurements = [0, 0.1, 0.25, 0.5, 0.75, 1].map((input) => {
    for (const set of setters) set(input)
    h.update()
    em?.update()
    asset.scene.updateMatrixWorld(true)
    const x = a(),
      y = b()
    startA ??= x
    startB ??= y
    return {
      input,
      verticalMm: mm(x.y - y.y),
      distanceMm: mm(x.distanceTo(y)),
      travelAmm: mm(x.distanceTo(startA)),
      travelBmm: mm(y.distanceTo(startB)),
    }
  })
}

export async function examine(input, options = {}) {
  const bytes = input instanceof Uint8Array ? input : new Uint8Array(input)
  const { doc } = unpack(bytes)
  const report = inspect(doc, options)
  const { issues } = await validator.validateBytes(new Uint8Array(bytes), { maxIssues: 10000 })
  const { numErrors, numWarnings, truncated, messages } = issues
  report.validation = { numErrors, numWarnings, truncated: !!truncated }
  const codes = new Set()
  for (const m of messages) {
    if (m.severity > 1 || codes.has(m.code)) continue
    codes.add(m.code)
    // Never echo user-defined keys, paths or values into the shareable brief.
    const loc = (m.pointer ?? '').match(
      /^\/(?:meshes|skins|nodes|textures|images|accessors|bufferViews|materials|animations|scenes|buffers)\/\d+/,
    )?.[0]
    report.findings.push({
      level: m.severity ? 'check' : 'error',
      code: m.code,
      detail: 'glTF validator reported ' + m.code + (loc ? ' at ' + loc : '') + '.',
      action: 'Check this in the original export and run the validator again.',
    })
  }
  if (truncated)
    report.findings.push({
      level: 'error',
      code: 'validator-limit',
      detail: 'The issue list was truncated.',
      action: 'Resolve the first findings and rerun.',
    })
  if (numErrors || report.findings.some((x) => x.level === 'error')) return report
  const manager = new THREE.LoadingManager()
  manager.setURLModifier((url) => {
    if (!url.startsWith('blob:')) throw Error('External resource')
    return url
  })
  const loader = new GLTFLoader(manager)
  let asset
  loader.register((parser) => new VRMLoaderPlugin(parser))
  try {
    asset = await loader.parseAsync(
      bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
      '',
    )
    scanGeometry(report, asset)
    if (!report.geometry.primitives)
      report.findings.push({
        level: 'error',
        code: 'no-surface',
        detail: 'No mesh primitives loaded in the active scene.',
        action: 'Select the correct scene and export the intended meshes.',
      })
    if (!report.findings.some((f) => f.level === 'error')) exercise(asset, report)
  } catch {
    report.findings.push({
      level: 'error',
      code: 'runtime',
      detail: 'The local loader or pose test failed.',
      action:
        'Use the viewer to isolate the failing feature. Check compression, extensions and rig hierarchy.',
    })
  }
  if (options.probe && !report.findings.some((f) => f.level === 'error'))
    measure(asset, report, options.probe)
  return report
}
