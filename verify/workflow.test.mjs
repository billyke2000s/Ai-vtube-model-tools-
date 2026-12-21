import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'
import { inspect } from './audit.mjs'
import { makeBrief } from './brief.mjs'
import { sample, practice, samples } from './samples.mjs'
import { proposal, build } from './builder.mjs'
import { examine } from './runtime.mjs'
import { classify, unpack, pack } from './structure.mjs'

const codes = (r) => r.findings.map((f) => f.code)
const source = sample('orbit')
const ready = practice('orbit')
const get = () => unpack(ready).doc

test('same counts, different work. Speech and eyelid hints differ from coat and tail', () => {
  const doc = unpack(source).doc,
    m = doc.meshes[1]
  m.primitives[0].targets.length = 2
  m.extras.targetNames = ['blinkLeft', 'jawOpen']
  const first = makeBrief(doc)
  m.extras.targetNames = ['coatFlare', 'tailCurl']
  const second = makeBrief(doc)
  assert.notEqual(first, second)
  assert.match(first, /mouth opening candidate/)
  assert.match(first, /blinkLeft/)
  assert.match(second, /No recognised speech/)
  assert.match(second, /garment/)
  assert.doesNotMatch(second, /mouth opening candidate/)
  assert.equal(classify('Eye_Blink.R'), 'blinkRight')
  assert.equal(classify('vrc.v_aa'), 'aa')
})
test('roles, unknown joints, unknown names and optional budgets', () => {
  const { doc } = unpack(sample('pin'))
  assert.equal(inspect(doc).mode, 'undetermined')
  assert.deepEqual(codes(inspect(doc, { goal: 'item' })), [])
  assert.ok(codes(inspect(doc, { goal: 'avatar' })).includes('fit-rig'))
  assert.deepEqual(codes(inspect(doc, { goal: 'creature', maxTriangles: 99 })), ['budget', 'creature'])
  assert.throws(() => inspect(doc, { maxTriangles: -1 }))
  assert.throws(() => inspect(doc, { goal: 'none' }))
  const d = unpack(source).doc
  for (const n of d.nodes) n.name = 'SecretCharacter'
  d.meshes[1].extras.targetNames = ['SecretCharacter']
  assert.equal(inspect(d).mode, 'undetermined')
  assert.ok(codes(inspect(d, { goal: 'avatar' })).includes('map-rig'))
  assert.doesNotMatch(makeBrief(d), /SecretCharacter/)
})
test('bad humanoid parents, repeat slots, missing joints, loops and bind matrices', () => {
  const d = get(),
    map = d.extensions.VRMC_vrm.humanoid.humanBones
  map.leftLowerArm.node = map.rightHand.node
  delete map.rightFoot
  d.skins[0].joints.push(500)
  d.nodes[0].children.push(0)
  const f = codes(inspect(d))
  for (const code of ['missing-bones', 'bone-order', 'skin-joints', 'scene-tree', 'bind-count'])
    assert.ok(f.includes(code), code)
})
test('separate texture, skin and target errors are diagnosed at the primitive', () => {
  const d = get()
  const p = d.meshes[1].primitives[0]
  delete p.attributes.WEIGHTS_0
  p.targets[0].POSITION = p.indices
  d.materials[0].pbrMetallicRoughness.baseColorTexture = { index: 0 }
  d.images = [{ uri: 'private.png' }]
  const f = codes(inspect(d))
  for (const code of ['resource-uri', 'weight-data', 'morph-layout', 'texture-source', 'uv-set'])
    assert.ok(f.includes(code), code)
  assert.doesNotMatch(makeBrief(d), /private\.png/)
})
test('VRM 1 expression and spring references must resolve', () => {
  const d = get()
  const preset = d.extensions.VRMC_vrm.expressions.preset
  preset.aa.morphTargetBinds[0].index = 99
  preset.blinkLeft.morphTargetBinds[0].weight = 50
  preset.oh = {}
  d.extensions.VRMC_springBone = { colliders: [{ node: 100 }], springs: [{ joints: [{ node: -1 }] }] }
  const f = codes(inspect(d))
  for (const code of [
    'expression-index',
    'expression-weight',
    'empty-expression',
    'spring-ref',
    'collider-ref',
  ])
    assert.ok(f.includes(code), code)
})
test('VRM 0 binds use mesh indices and a percent scale', () => {
  const d = get()
  const humanBones = Object.entries(d.extensions.VRMC_vrm.humanoid.humanBones).map(([bone, { node }]) => ({
    bone,
    node,
  }))
  const bind = { mesh: 1, index: 2, weight: 100 }
  d.extensions = {
    VRM: {
      humanoid: { humanBones },
      blendShapeMaster: { blendShapeGroups: [{ presetName: 'a', binds: [bind] }] },
    },
  }
  assert.equal(inspect(d).bindings.aa, 1)
  assert.ok(!codes(inspect(d)).includes('bone-order'))
  bind.weight = 101
  assert.ok(codes(inspect(d)).includes('expression-weight'))
  bind.mesh = 999
  assert.ok(codes(inspect(d)).includes('expression-index'))
})
for (const kind of Object.keys(samples)) {
  test('portable example · ' + kind, async () => {
    const original = sample(kind)
    const final = practice(kind)
    const role = kind === 'pin' ? 'item' : 'auto'
    const r = await examine(final, { goal: role })
    assert.equal(r.validation.numErrors, 0)
    assert.ok(!r.findings.some((f) => f.level === 'error'))
    assert.ok(r.geometry.primitives > 0)
    assert.ok(r.runtime.loaded)
    assert.deepEqual(unpack(final).bin, unpack(original).bin)
    if (kind === 'pin') return assert.deepEqual(codes(r), [])
    assert.ok(r.runtime.humanoid)
    for (const b of ['head', 'leftUpperArm', 'rightUpperArm']) assert.ok(r.runtime.poses[b] > 0)
    if (kind === 'fern') {
      assert.ok(codes(r).includes('unknown-face'))
      assert.deepEqual(r.runtime.controls, {})
      assert.deepEqual(r.targets, { garment: 1, appendage: 1 })
    } else {
      assert.equal(Object.keys(r.runtime.controls).length, 8)
      for (const [small, full] of Object.values(r.runtime.controls)) {
        assert.ok(small.changed && small.peakMm > 0 && full.peakMm > small.peakMm)
      }
    }
  })
}
test('the importer requires explicit review and refuses invalid slots, bad binds, VRMs and dropped clips', () => {
  const plan = proposal(unpack(source).doc)
  assert.throws(() => build(source, plan), /Review/)
  plan.reviewed = true
  assert.throws(() => build(source, plan), /title/)
  plan.meta.name = 'A'
  plan.meta.authors = ['Tester']
  assert.throws(() => build(ready, plan), /standard GLB/)
  const { doc, bin } = unpack(source)
  doc.animations = [{}]
  const animated = pack(doc, bin)
  assert.throws(() => build(animated, plan), /dropClips/)
  plan.dropClips = true
  assert.equal(unpack(build(animated, plan)).doc.animations, undefined)
  assert.equal(unpack(animated).doc.animations.length, 1)
  plan.expressions.aa[0].index = 999
  assert.throws(() => build(source, plan), /Missing node or morph/)
  delete plan.bones.hips
  assert.throws(() => build(source, plan), /Map hips/)
})
test('detect empty targets, duplicate triangles and collapsed faces on decoded geometry', async () => {
  const { doc, bin } = unpack(ready.slice())
  const face = doc.meshes[1].primitives[0]
  const view = (id) => doc.bufferViews[doc.accessors[id].bufferView]
  const target = view(face.targets[2].POSITION)
  bin.fill(0, target.byteOffset, target.byteOffset + target.byteLength)
  const empty = doc.accessors[face.targets[2].POSITION]
  empty.min = [0, 0, 0]
  empty.max = [0, 0, 0]
  const iv = view(face.indices)
  const indices = new Uint16Array(bin.buffer, bin.byteOffset + iv.byteOffset, iv.byteLength / 2)
  indices.copyWithin(3, 0, 3)
  indices[6] = indices[7]
  const r = await examine(pack(doc, bin))
  for (const code of ['duplicate', 'degenerate', 'emptyMorphs', 'static-control'])
    assert.ok(codes(r).includes(code), code)
})
test('validator catches malformed weights before the loader can normalise them', async () => {
  const { doc, bin } = unpack(source.slice())
  const v = doc.bufferViews[doc.accessors[doc.meshes[0].primitives[0].attributes.WEIGHTS_0].bufferView]
  new DataView(bin.buffer, bin.byteOffset).setFloat32(v.byteOffset, 2, true)
  const r = await examine(pack(doc, bin))
  assert.ok(r.validation.numErrors > 0)
  assert.ok(!r.runtime)
})
test('reject broken containers and skip loading unresolved resources', async () => {
  assert.throws(() => unpack(ready.slice(0, 30)))
  const { doc, bin } = unpack(source)
  doc.images = [{ uri: 'file:///unavailable.jpg' }]
  const r = await examine(pack(doc, bin))
  assert.ok(codes(r).includes('resource-uri'))
  assert.equal(r.runtime, undefined)
})
test('CLI round trip, stale input guard, overwrite guard, JSON and comparison', () => {
  const dir = mkdtempSync(join(tmpdir(), 'avatar-check-'))
  const run = (...args) =>
    spawnSync(process.execPath, [fileURLToPath(new URL('./doctor.mjs', import.meta.url)), ...args], {
      cwd: dir,
      encoding: 'utf8',
    })
  try {
    const src = join(dir, 'test.glb'),
      dst = join(dir, 'new.vrm'),
      file = join(dir, 'plan.json')
    writeFileSync(src, source)
    assert.equal(run('plan', src, file).status, 0)
    const profile = JSON.parse(readFileSync(file))
    profile.reviewed = true
    profile.meta.name = 'Edited'
    profile.meta.authors = ['Tester']
    writeFileSync(file, JSON.stringify(profile))
    writeFileSync(src, sample('fern'))
    assert.match(run('build', src, file, dst).stderr, /different bytes/)
    writeFileSync(src, source)
    assert.equal(run('build', src, file, dst).status, 0)
    assert.notEqual(run('build', src, file, dst).status, 0)
    assert.equal(JSON.parse(run('audit', dst, '--json').stdout).format, 'VRM 1.x')
    assert.ok(JSON.parse(run('compare', src, dst).stdout).noLongerReported.includes('bind-blink'))
    assert.deepEqual(readFileSync(src), Buffer.from(source))
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
})

test('two points measure the intended surface independently of global peaks', async () => {
  const measure = (controls) => examine(ready, { probe: { a: '1/0/630', b: '1/0/924', controls } })
  const { measurements } = await measure(['aa'])
  assert.deepEqual(
    measurements.map((m) => m.input),
    [0, 0.1, 0.25, 0.5, 0.75, 1],
  )
  assert.equal(measurements[0].verticalMm, 16)
  assert.equal(measurements[1].verticalMm, 21.6)
  assert.equal(measurements[5].verticalMm, 72)
  assert.ok((await measure(['@head', 'aa'])).measurements[5].travelAmm > 10)
  await assert.rejects(measure(['unknown']), /Unknown runtime control/)
  await assert.rejects(
    examine(ready, { probe: { a: '1/0/999999', b: '1/0/1', controls: ['aa'] } }),
    /valid vertex/,
  )
})

test('the same rig can be silent, blinking only or speaking only without speculative repairs', async () => {
  const fern = practice('fern')
  assert.deepEqual(codes(await examine(fern, { face: 'none' })), [])
  assert.deepEqual(codes(await examine(fern, { face: 'eyes' })), ['blink-test'])
  assert.deepEqual(codes(await examine(fern, { face: 'speech' })), ['speech'])
  const eyes = await examine(ready, { face: 'eyes' })
  assert.deepEqual(Object.keys(eyes.runtime.controls), ['blinkLeft', 'blinkRight'])
  assert.ok(!eyes.manual.some((s) => s.includes('speech')))
  assert.throws(() => inspect(get(), { face: 'nonsense' }))
})
