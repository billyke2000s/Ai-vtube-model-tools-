/** Validate each unpacked static accessory. This does not simulate app placement. */
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { LoadingManager } from 'three'
import validator from 'gltf-validator'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

globalThis.self = globalThis
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} })
globalThis.ProgressEvent = class {
  constructor(type, props) {
    this.type = type
    Object.assign(this, props)
  }
}
const names = process.argv.slice(2)
assert(names.length, 'Pass each loose GLB path on the command line')
for (const name of names) {
  const bytes = fs.readFileSync(name)
  const report = await validator.validateBytes(new Uint8Array(bytes), { maxIssues: 1000 })
  const { numErrors, numWarnings, messages } = report.issues
  console.log(name, { numErrors, numWarnings, triangles: report.info?.totalTriangleCount })
  assert.equal(numErrors + numWarnings, 0, JSON.stringify(messages.slice(0, 10)))
  const doc = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString())
  assert(doc.buffers.length === 1 && !('uri' in doc.buffers[0]))
  assert((doc.images ?? []).every((i) => 'bufferView' in i && !('uri' in i)))
  assert(!doc.skins && !doc.animations && !doc.extensions)
  assert(doc.nodes.length === 1 && doc.meshes.length === 1 && doc.meshes[0].primitives.length === 1)
  const loader = new GLTFLoader()
  loader.manager = new LoadingManager()
  loader.manager.setURLModifier((url) => {
    if (!url.startsWith('blob:')) throw Error('External asset')
    return url
  })
  const parsed = await loader.parseAsync(
    bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
    '',
  )
  const m = parsed.scene.children[0]
  assert(m.isMesh && !m.isSkinnedMesh && !m.morphTargetInfluences && m.geometry.index)
  if (doc.images?.length) assert(m.material.map)
  assert.deepEqual(Object.keys(m.geometry.attributes).sort(), ['normal', 'position', 'uv'])
  m.geometry.computeBoundingBox()
  const { min, max } = m.geometry.boundingBox
  assert(min.clone().add(max).length() < 1e-6, 'Expected a centred piece in local coordinates')
  console.log(
    'Size (mm)',
    max
      .clone()
      .sub(min)
      .multiplyScalar(1000)
      .toArray()
      .map((v) => v.toFixed(1)),
  )
}
