import { makeBrief } from './brief.mjs'
import * as THREE from 'three'
import { GLTFLoader } from './loaders/GLTFLoader.js'
import { OrbitControls } from './controls/OrbitControls.js'
import { VRMLoaderPlugin, VRMUtils } from './vrm.js'

const el = (id) => document.getElementById(id)
const stage = el('stage'),
  canvas = document.querySelector('canvas')
const display = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true })
display.setPixelRatio(Math.min(2, devicePixelRatio))
const world = new THREE.Scene(),
  camera = new THREE.PerspectiveCamera(29, 1, 0.005, 1000)
camera.position.z = 3
const orbit = new OrbitControls(camera, canvas)
world.add(new THREE.HemisphereLight(0xfffaff, 0xc1b0bf, 1.5))
const key = new THREE.DirectionalLight(0xfff8f5, 1.83)
key.position.set(1, 2, 3)
world.add(key)
let model,
  rig,
  parser,
  entries = [],
  press
function resize() {
  const { clientWidth: w, clientHeight: h } = stage
  display.setSize(w, h, false)
  camera.aspect = w / Math.max(h, 1)
  camera.updateProjectionMatrix()
}
new ResizeObserver(resize).observe(stage)
resize()
function fit(face) {
  if (!model) return
  const box = new THREE.Box3().setFromObject(model, true),
    size = box.getSize(new THREE.Vector3())
  const bone = rig?.humanoid?.getRawBoneNode('head')
  let center = box.getCenter(new THREE.Vector3())
  let height = Math.max(size.y, size.x / camera.aspect, size.z, 0.01) * 1.1
  if (face && bone) {
    center = bone.getWorldPosition(new THREE.Vector3())
    center.y += size.y * 0.036
    height = size.y * Math.max(0.247, 0.211 / camera.aspect)
  }
  camera.position.copy(center)
  camera.position.z += (height * 0.5) / Math.tan((camera.fov * Math.PI) / 360)
  orbit.target.copy(center)
  orbit.update()
}
el('body').onclick = () => fit(false)
el('head').onclick = () => fit(true)
el('open').onclick = () => el('file').click()
let selectedSurface = null
let loadedDoc
const briefPanel = el('briefPanel'),
  briefText = el('briefText')
el('briefOpen').onclick = () => {
  briefText.value = makeBrief(loadedDoc, selectedSurface)
  el('briefNote').textContent = 'Closing discards edits. Save a copy to keep them.'
  briefPanel.showModal()
  briefText.setSelectionRange(0, 0)
  briefText.scrollTop = 0
}
el('briefClose').onclick = () => briefPanel.close()
el('briefCopy').onclick = async () => {
  try {
    await navigator.clipboard.writeText(briefText.value)
    el('briefNote').textContent = 'Copied. Paste into your assistant when ready.'
  } catch {
    briefText.focus()
    briefText.select()
    el('briefNote').textContent = 'Text selected. Use your device’s Copy command.'
  }
}
el('briefSave').onclick = () => {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([briefText.value], { type: 'text/plain;charset=utf-8' }))
  link.download = 'avatar-brief.txt'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 10000)
}
function configure() {
  el('switches').replaceChildren()
  el('controls').replaceChildren()
  el('query').value = ''
  entries = []
  el('meshes').replaceChildren()
  const meshes = new Map()
  model.traverse((o) => {
    if (!o.isMesh) return
    const id = parser.associations.get(o)?.meshes
    if (id == null) return
    if (!meshes.has(id)) meshes.set(id, [])
    meshes.get(id).push(o)
  })
  for (const [id, objects] of meshes) {
    const row = document.createElement('label'),
      input = document.createElement('input')
    row.className = 'check'
    input.type = 'checkbox'
    input.checked = objects.some((o) => o.visible)
    input.oninput = () => {
      for (const o of objects) o.visible = input.checked
    }
    row.append(id + ' · ' + (parser.json.meshes[id].name ?? 'Unnamed'), input)
    el('meshes').append(row)
  }
  const em = rig?.expressionManager
  for (const [name, expression] of Object.entries(em?.expressionMap ?? {})) {
    const label = document.createElement('label'),
      text = document.createElement('span')
    const input = document.createElement('input'),
      output = document.createElement('output')
    const binary = expression.isBinary
    text.textContent = name
    label.title = name
    label.className = binary ? 'check' : 'row'
    label.append(text, input)
    if (binary) {
      input.type = 'checkbox'
      el('switches').append(label)
    } else {
      input.type = 'range'
      input.min = 0
      input.max = 100
      input.value = 0
      label.append(output)
      el('controls').append(label)
    }
    const set = () => {
      const weight = binary ? Number(input.checked) : Number(input.value) / 100
      em.setValue(name, weight)
      output.value = Math.round(weight * 100)
    }
    input.oninput = set
    set()
    entries.push({ input, label, name, binary, set })
  }
  el('switchBlock').hidden = !el('switches').childElementCount
  el('query').disabled = el('reset').disabled = !entries.length
  if (!entries.length) el('controls').textContent = 'No VRM expression groups found.'
}
el('reset').onclick = () => {
  for (const { input, set, binary } of entries) {
    if (binary) input.checked = false
    else input.value = 0
    set()
  }
}
el('query').oninput = () => {
  for (const { label, name, binary } of entries)
    if (!binary)
      label.style.display = name.toLowerCase().includes(el('query').value.toLowerCase()) ? '' : 'none'
}
async function openFile(file) {
  el('open').disabled = true
  el('briefOpen').disabled = true
  selectedSurface = null
  loadedDoc = undefined
  el('message').hidden = false
  el('message').textContent = 'Opening model…'
  try {
    const bytes = await file.arrayBuffer(),
      hdr = new DataView(bytes)
    if (hdr.getUint32(0, true) !== 0x46546c67) throw Error('Expected a binary GLB or VRM file.')
    const json = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, 20, hdr.getUint32(12, true))))
    if ([...(json.buffers ?? []), ...(json.images ?? [])].some((item) => 'uri' in item))
      throw Error('Embed buffers and images first.')
    const manager = new THREE.LoadingManager()
    manager.setURLModifier((url) => {
      if (!url.startsWith('blob:')) throw Error('External file refused.')
      return url
    })
    const loader = new GLTFLoader(manager)
    loader.register((p) => new VRMLoaderPlugin(p))
    const asset = await loader.parseAsync(bytes, '')
    if (model) {
      world.remove(model)
      VRMUtils.deepDispose(model)
    }
    parser = asset.parser
    model = asset.scene
    rig = asset.userData.vrm
    if (rig) VRMUtils.rotateVRM0(rig)
    model.traverse((o) => {
      if (o.isMesh) o.frustumCulled = false
    })
    world.add(model)
    rig?.update(0)
    model.updateMatrixWorld(true)
    configure()
    loadedDoc = json
    el('briefOpen').disabled = false
    const hasHead = !!rig?.humanoid?.getRawBoneNode('head')
    el('body').disabled = false
    el('head').disabled = !hasHead
    fit(hasHead)
    const kind = rig ? 'VRM ' + rig.meta.metaVersion : 'GLB'
    el('stats').textContent = [
      file.name,
      kind,
      (json.meshes?.length ?? 0) + ' meshes',
      entries.length + ' expressions',
    ].join(' · ')
    el('point').textContent = 'Click the model to read the mesh, triangle and UV.'
    el('message').hidden = true
  } catch (e) {
    el('message').textContent = e.message
  } finally {
    el('open').disabled = false
  }
}
el('file').onchange = (e) => {
  const file = e.target.files[0]
  e.target.value = ''
  if (file) openFile(file)
}
canvas.addEventListener('pointerdown', (e) => {
  press = [e.clientX, e.clientY]
})
canvas.addEventListener('pointerup', (e) => {
  if (!model || !press || Math.hypot(e.clientX - press[0], e.clientY - press[1]) > 4) return
  const rect = canvas.getBoundingClientRect()
  const ray = new THREE.Raycaster()
  ray.setFromCamera(
    new THREE.Vector2(
      (2 * (e.clientX - rect.left)) / rect.width - 1,
      1 - (2 * (e.clientY - rect.top)) / rect.height,
    ),
    camera,
  )
  const hit = ray.intersectObject(model, true).find((h) => h.object.isMesh && h.object.visible)
  if (!hit) {
    selectedSurface = null
    el('point').textContent = 'No surface at that point.'
    return
  }
  const o = hit.object,
    ix = parser.associations.get(o) ?? {}
  const parts = [
    parser.json.meshes?.[ix.meshes]?.name ?? o.name,
    'Mesh ' +
      (ix.meshes ?? '?') +
      ' · primitive ' +
      (ix.primitives ?? '?') +
      ' · triangle ' +
      hit.faceIndex,
    'World m  ' +
      hit.point
        .toArray()
        .map((v) => v.toFixed(4))
        .join('  '),
  ]
  if (hit.face && hit.barycoord) {
    const { a, b, c } = hit.face
    const rest = THREE.Triangle.getInterpolatedAttribute(
      o.geometry.attributes.position,
      a,
      b,
      c,
      hit.barycoord,
      new THREE.Vector3(),
    )
    parts.push(
      'Rest local  ' +
        rest
          .toArray()
          .map((v) => v.toFixed(5))
          .join('  '),
    )
  }
  if (hit.uv)
    parts.push(
      'UV0  ' +
        hit.uv
          .toArray()
          .map((v) => v.toFixed(5))
          .join('  '),
    )
  const im = o.material?.map?.image
  if (hit.uv && im && !o.material.map.channel) {
    const uv = o.material.map.transformUv(hit.uv.clone())
    const px = (x, n) => Math.min(n - 1, Math.max(0, Math.floor(n * x)))
    parts.push(
      'Base pixel  ' +
        px(uv.x, im.width) +
        ', ' +
        px(uv.y, im.height) +
        '  (' +
        im.width +
        ' × ' +
        im.height +
        ')',
    )
  }
  // Skip the user-supplied mesh name. Only include the numeric probe details.
  selectedSurface = parts.slice(1).join('\n')
  el('point').textContent = parts.join('\n')
})
let last = performance.now()
display.setAnimationLoop((now) => {
  const dt = Math.min(0.05, Math.max(0, (now - last) / 1000))
  last = now
  if (rig) rig.update(dt)
  if (model) display.render(world, camera)
})
