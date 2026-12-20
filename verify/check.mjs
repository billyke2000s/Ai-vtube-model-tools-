/** Check VRM structure and exercise each independent binary switch with three-vrm.
 * The image stub only lets the loader build materials. No GPU or pixels here.
 */
import fs from 'node:fs'
import assert from 'node:assert/strict'
import validator from 'gltf-validator'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { VRMLoaderPlugin } from '@pixiv/three-vrm'

const [path, configFile] = process.argv.slice(2)
if (!path) throw Error('Run node verify/check.mjs input.vrm [config.json]')
const file = fs.readFileSync(path)
const config = configFile ? JSON.parse(fs.readFileSync(configFile, 'utf8').replace(/^\uFEFF/, '')) : []
const result = await validator.validateBytes(new Uint8Array(file), { maxIssues: 1000 })
const { numErrors, numWarnings, messages } = result.issues
console.log({ numErrors, numWarnings, triangles: result.info?.totalTriangleCount })
for (const m of messages.filter((m) => m.severity <= 1).slice(0, 12)) console.log(m.code, m.pointer)
assert.equal(numErrors, 0)
const json = JSON.parse(file.subarray(20, 20 + file.readUInt32LE(12)).toString())
assert(json.buffers.length === 1 && !('uri' in json.buffers[0]))
assert((json.images ?? []).every((im) => 'bufferView' in im && !('uri' in im)))
globalThis.self = globalThis
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} })
globalThis.ProgressEvent = class {
  constructor(type, props) {
    this.type = type
    Object.assign(this, props)
  }
}
const loader = new GLTFLoader()
loader.manager = new THREE.LoadingManager()
loader.manager.setURLModifier((url) => {
  if (!url.startsWith('blob:')) throw Error('External URL')
  return url
})
loader.register((parser) => new VRMLoaderPlugin(parser))
const gltf = await loader.parseAsync(
  file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength),
  '',
)
const vrm = gltf.userData.vrm
assert(vrm?.humanoid && vrm.expressionManager, 'Missing VRM rig or expression manager')
const em = vrm.expressionManager
const all = []
vrm.scene.traverse((o) => {
  if (o.isMesh) all.push(o)
})
console.log(
  'Expressions',
  Object.keys(em.expressionMap).length,
  'spring joints',
  vrm.springBoneManager?.joints.size ?? 0,
)
assert(Array.isArray(config) && config.length <= 8, 'For larger sets test batches of 8 or fewer')
const checked = config.map(({ expression, mesh }) => {
  const group = em.getExpression(expression)
  assert(group?.isBinary, 'Expected binary ' + expression)
  const ix = json.meshes.findIndex((m) => m.name === mesh)
  assert(ix >= 0, mesh)
  const rendered = all.filter((o) => gltf.parser.associations.get(o)?.meshes === ix)
  assert.equal(rendered.length, json.meshes[ix].primitives.length, 'Primitive count for ' + mesh)
  return { expression, rendered }
})
const normalised = (name) => vrm.humanoid.getNormalizedBoneNode(name)
const frames = 1 << checked.length
for (let state = 0; state < frames; state++) {
  for (const [k, low, high] of [
    [0, 0, 1],
    [1, 0.24, 0.76],
  ]) {
    em.resetValues()
    for (const [i, item] of checked.entries()) em.setValue(item.expression, (state >> i) & 1 ? high : low)
    if (em.getExpression('blink')) em.setValue('blink', k * 0.87)
    if (em.getExpression('aa')) em.setValue('aa', k ? 0.53 : 0.11)
    normalised('head').rotation.set(k ? 0.37 : -0.33, 0.64 * Math.cos(state), 0.21 * Math.sin(state))
    for (let step = 0; step < 10; step++) vrm.update(1 / 60)
    vrm.scene.updateMatrixWorld(true)
    for (const [i, item] of checked.entries())
      for (const mesh of item.rendered) {
        assert.equal(mesh.morphTargetInfluences[0], (state >> i) & 1, item.expression + ' at ' + state)
      }
    vrm.scene.traverse((o) => assert(o.matrixWorld.elements.every(Number.isFinite), o.name))
    for (const o of all) if (o.morphTargetInfluences) assert(o.morphTargetInfluences.every(Number.isFinite))
  }
}
console.log('OK', frames, 'states at endpoints and intermediate inputs')
