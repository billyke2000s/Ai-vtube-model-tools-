import test from 'node:test'
import assert from 'node:assert/strict'
import { makeBrief } from './brief.mjs'

test('walk animation, a skin and no facial morphs', () => {
  const doc = {
    asset: { generator: 'private' },
    skins: [{ joints: [0, 1] }],
    nodes: [{ mesh: 0, skin: 0 }],
    meshes: [{ name: 'private', primitives: [{}] }],
    animations: [{ name: 'private' }],
  }
  const brief = makeBrief(doc)
  assert.match(brief, /Format  GLB/)
  assert.match(brief, /Skinned mesh nodes  1/)
  assert.match(brief, /Animation clips  1/)
  assert.match(brief, /No morph targets/)
  assert.doesNotMatch(brief, /private/)
})
test('VRM 0.x keeps a surface probe and suppresses personal metadata', () => {
  const doc = {
    extensions: {
      VRM: {
        meta: { author: 'secret' },
        humanoid: { humanBones: [{}, {}] },
        blendShapeMaster: { blendShapeGroups: [{ name: 'secret' }] },
        secondaryAnimation: { boneGroups: [{}] },
      },
    },
    meshes: [{ primitives: [{ targets: [{}] }] }],
  }
  const brief = makeBrief(doc, 'Mesh 4 · triangle 47')
  assert.match(brief, /VRM 0.x/)
  assert.match(brief, /Mesh 4 · triangle 47/)
  assert.match(brief, /Humanoid bone entries  2/)
  assert.match(brief, /VRM expressions  1/)
  assert.match(brief, /Spring groups  1/)
  assert.doesNotMatch(brief, /secret|No morph targets/)
})
test('VRM 1.x counts preset and custom expressions, and handles static GLBs separately', () => {
  const doc = {
    extensions: {
      VRMC_vrm: {
        humanoid: { humanBones: { head: {} } },
        expressions: { preset: { blink: {} }, custom: { hat: {} } },
      },
      VRMC_springBone: { springs: [{}, {}] },
    },
  }
  const brief = makeBrief(doc)
  assert.match(brief, /VRM 1.x/)
  assert.match(brief, /VRM expressions  2/)
  assert.match(brief, /Spring groups  2/)
  assert.match(makeBrief({}), /static character/)
  assert.doesNotMatch(makeBrief({}), /Selected surface/)
})
