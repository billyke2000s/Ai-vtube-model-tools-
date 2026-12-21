import { inspect, ordered } from './audit.mjs'
import { unpack } from './structure.mjs'
import { scanGeometry } from './geometry.mjs'
import { samples, practice } from './samples.mjs'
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
let dirty = true
orbit.addEventListener('change', () => {
  dirty = true
})
document.addEventListener('input', () => {
  dirty = true
})
document.addEventListener('click', () => {
  dirty = true
})
function resize() {
  dirty = true
  const { clientWidth: w, clientHeight: h } = stage
  display.setSize(w, h, false)
  camera.aspect = w / Math.max(h, 1)
  camera.updateProjectionMatrix()
}
new ResizeObserver(resize).observe(stage)
resize()
function fit(face) {
  dirty = true
  if (!model) return
  const box = new THREE.Box3().setFromObject(model, true),
    size = box.getSize(new THREE.Vector3())
  const bone = rig?.humanoid?.getRawBoneNode('head')
  let center = box.getCenter(new THREE.Vector3())
  let height = Math.max(size.y, size.x / camera.aspect, size.z, 0.01) * 1.23
  if (face && bone) {
    center = bone.getWorldPosition(new THREE.Vector3())
    const above = Math.max(size.y * 0.1, box.max.y - center.y)
    center.y += above * 0.33
    height = Math.max(above * 1.7, size.y * 0.255) * Math.max(1, 1.12 / camera.aspect)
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
let currentReport, loadedAsset, restPose
for (const [key, name] of Object.entries(samples)) el('example').add(new Option(name, key))
el('example').onchange = () => {
  const key = el('example').value
  if (!key) return
  const item = key === 'pin'
  el('facePlan').value = 'auto'
  el('goal').value = item ? 'item' : 'auto'
  openFile(new File([practice(key)], key + (item ? '.glb' : '.vrm')), true)
}
function review(rescan = false) {
  if (!loadedDoc) return
  const budget = el('budget')
  const previous = currentReport
  const report = inspect(loadedDoc, {
    goal: el('goal').value,
    face: el('facePlan').value,
    maxTriangles:
      budget.validity.valid && Number.isSafeInteger(budget.valueAsNumber) ? budget.valueAsNumber : 0,
  })
  if (loadedAsset) {
    if (rescan) scanGeometry(report, loadedAsset)
    else if (previous?.geometry) {
      report.geometry = previous.geometry
      report.findings.push(...previous.findings.filter((f) => Object.hasOwn(report.geometry, f.code)))
    }
  }
  el('facePlan').disabled = report.mode === 'item'
  currentReport = report
  const findings = ordered(report),
    errors = findings.filter((f) => f.level === 'error').length
  const stats = report.stats
  el('result').dataset.errors = String(!!errors)
  el('result').textContent =
    report.mode +
    ' · ' +
    stats.triangles.toLocaleString() +
    ' triangles · ' +
    (errors ? errors + ' errors' : findings.length ? findings.length + ' to review' : 'Visual tests next')
  const section = el('checks')
  section.replaceChildren()
  const line = (label, text) => {
    const p = document.createElement('p'),
      b = document.createElement('b')
    b.textContent = label + '  '
    p.append(b, text)
    section.append(p)
  }
  line('Target hints', Object.keys(report.targets).join(', ') || 'None recognised')
  line('Morph bindings', Object.keys(report.bindings).join(', ') || 'None recognised')
  for (const f of findings) line(f.level.toUpperCase(), f.detail + ' ' + f.action)
  for (const text of report.manual) line('VISUAL', text)
  line(
    'Scope',
    report.geometry
      ? 'Decoded surfaces and metadata. Use the command-line audit for glTF validation and motion measurements.'
      : 'Metadata only. No loaded geometry.',
  )
  el('diagnostic').hidden = false
  if (errors) el('diagnostic').open = true
}
el('goal').onchange = el('facePlan').onchange = () => review()
el('budget').oninput = () => review()
function pose(name) {
  const h = rig?.humanoid
  if (!h) return
  h.setNormalizedPose(restPose)
  const bone = (key) => h.getNormalizedBoneNode(key)
  if (name === 'turn' && bone('head')) bone('head').rotation.y += 0.66
  if (name === 'nod' && bone('head')) bone('head').rotation.x += 0.34
  if (name === 'left' && bone('leftUpperArm')) bone('leftUpperArm').rotation.z += 0.76
  if (name === 'right' && bone('rightUpperArm')) bone('rightUpperArm').rotation.z -= 0.76
  h.update()
  model.updateMatrixWorld(true)
}
el('exercise').onchange = () => {
  const name = el('exercise').value
  pose(name)
  if (name) fit(name === 'turn' || name === 'nod')
}
el('sheet').onclick = () => {
  const sheet = document.createElement('canvas')
  sheet.width = 1440
  sheet.height = 1060
  const ctx = sheet.getContext('2d')
  const h = rig?.humanoid,
    em = rig?.expressionManager
  const saved = entries.map((e) => [e.input.value, e.input.checked])
  const oldCamera = camera.clone(),
    target = orbit.target.clone()
  const live = display.getSize(new THREE.Vector2()),
    ratio = display.getPixelRatio()
  const originalPose = el('exercise').value
  const render = (i, label, face, angle = 0, action = '', names = []) => {
    if (h) pose(action)
    el('reset').click()
    for (const key of names) {
      const e = entries.find((x) => x.name === key)
      if (e) {
        if (e.binary) e.input.checked = true
        else e.input.value = 100
        e.set()
      }
    }
    em?.update()
    model.updateMatrixWorld(true)
    fit(face)
    const dir = camera.position.clone().sub(orbit.target)
    camera.position.copy(orbit.target).add(dir.applyAxisAngle(new THREE.Vector3(0, 1, 0), angle))
    camera.lookAt(orbit.target)
    display.render(world, camera)
    const x = (i % 3) * 480,
      y = Math.floor(i / 3) * 530
    ctx.fillStyle = '#282437'
    ctx.fillRect(x, y, 480, 530)
    const bg = ctx.createRadialGradient(x + 240, y + 190, 0, x + 240, y + 220, 337)
    bg.addColorStop(0, '#706088')
    bg.addColorStop(1, '#373045')
    ctx.fillStyle = bg
    ctx.fillRect(x + 2, y + 2, 476, 476)
    ctx.drawImage(canvas, x + 2, y + 2, 476, 476)
    ctx.fillStyle = '#f4eeff'
    ctx.font = '600 20px system-ui'
    ctx.fillText(label, x + 19, y + 511)
  }
  try {
    display.setPixelRatio(1)
    display.setSize(768, 768, false)
    camera.aspect = 1
    camera.updateProjectionMatrix()
    render(0, 'Front', false)
    render(1, 'Profile', false, Math.PI / 2)
    render(2, 'Back', false, Math.PI)
    if (h) {
      render(3, 'Head turn', true, 0, 'turn')
      const blink = em?.getExpression('blink')
        ? ['blink']
        : ['blinkLeft', 'blinkRight'].filter((n) => em?.getExpression(n))
      const speech = ['aa', 'jawOpen'].find((n) => em?.getExpression(n))
      if (['speech', 'none'].includes(currentReport.face)) render(4, 'Right arm lift', false, 0, 'right')
      else
        render(
          4,
          blink.length ? 'Blink input · ' + blink.join(' + ') : 'No standard blink · face',
          true,
          0,
          '',
          blink,
        )
      if (['eyes', 'none'].includes(currentReport.face)) render(5, 'Left arm lift', false, 0, 'left')
      else if (speech) render(5, 'Speech input · ' + speech, true, 0, '', [speech])
      else render(5, 'No speech preset · arm lift', false, 0, 'left')
    } else {
      render(3, 'Opposite profile', false, -Math.PI / 2)
      render(4, 'Three-quarter left', false, 0.72)
      render(5, 'Three-quarter right', false, -0.72)
    }
    const link = document.createElement('a')
    link.href = sheet.toDataURL('image/png')
    link.download = 'avatar-views.png'
    link.click()
  } finally {
    entries.forEach(({ input, set }, i) => {
      input.value = saved[i][0]
      input.checked = saved[i][1]
      set()
    })
    em?.update()
    if (h) pose(originalPose)
    display.setPixelRatio(ratio)
    display.setSize(live.x, live.y, false)
    camera.copy(oldCamera)
    orbit.target.copy(target)
    orbit.update()
  }
}

const briefPanel = el('briefPanel'),
  briefText = el('briefText')
el('briefOpen').onclick = () => {
  briefText.value = makeBrief(loadedDoc, selectedSurface, currentReport)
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
  const groups = Object.entries(em?.expressionMap ?? {}).map(([name, e]) => [
    name,
    e.isBinary,
    (weight) => em.setValue(name, weight),
    0,
  ])
  const raw = !groups.length
  if (raw)
    for (const [id, objects] of meshes) {
      const names = parser.json.meshes[id].extras?.targetNames ?? []
      const w = objects[0].morphTargetInfluences ?? []
      for (let i = 0; i < w.length; i++) {
        groups.push([
          'M' + id + ' · ' + i + ' · ' + (names[i] ?? 'Unnamed'),
          false,
          (weight) => {
            for (const o of objects) if (o.morphTargetInfluences) o.morphTargetInfluences[i] = weight
          },
          w[i],
        ])
      }
    }
  el('controlTitle').textContent = raw ? 'Raw targets' : 'Expressions'
  for (const [name, binary, applyWeight, initial] of groups) {
    const label = document.createElement('label'),
      text = document.createElement('span')
    const input = document.createElement('input'),
      output = document.createElement('output')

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
      input.value = initial * 100
      label.append(output)
      el('controls').append(label)
    }
    const set = () => {
      const weight = binary ? Number(input.checked) : Number(input.value) / 100
      applyWeight(weight)
      output.value = Math.round(weight * 100)
    }
    input.oninput = set
    set()
    entries.push({ input, label, name, binary, set, initial })
  }
  el('switchBlock').hidden = !el('switches').childElementCount
  el('query').disabled = el('reset').disabled = !entries.length
  if (!entries.length) el('controls').textContent = 'No VRM groups or raw morph sliders available.'
}
el('reset').onclick = () => {
  for (const { input, set, binary, initial } of entries) {
    if (binary) input.checked = false
    else input.value = initial * 100
    set()
  }
}
el('query').oninput = () => {
  for (const { label, name, binary } of entries)
    if (!binary)
      label.style.display = name.toLowerCase().includes(el('query').value.toLowerCase()) ? '' : 'none'
}
async function openFile(file, demo = false) {
  el('example').disabled = true
  if (!demo) {
    if (el('example').value) {
      el('goal').value = 'auto'
      el('facePlan').value = 'auto'
    }
    el('example').value = ''
  }
  el('diagnostic').hidden = true
  el('result').textContent = ''
  el('body').disabled = el('head').disabled = el('exercise').disabled = el('sheet').disabled = true
  el('exercise').value = ''
  el('switchBlock').hidden = true
  el('reset').disabled = el('query').disabled = true
  for (const id of ['meshes', 'controls', 'stats', 'point']) el(id).replaceChildren()
  entries = []
  loadedAsset = currentReport = restPose = undefined
  if (model) {
    world.remove(model)
    VRMUtils.deepDispose(model)
    model = rig = parser = undefined
  }
  display.clear()

  el('open').disabled = true
  el('briefOpen').disabled = true
  selectedSurface = null
  loadedDoc = undefined
  el('message').hidden = false
  el('message').textContent = 'Opening model…'
  try {
    const bytes = await file.arrayBuffer()
    const { doc: json } = unpack(bytes)
    loadedDoc = json
    review()
    el('briefOpen').disabled = false
    if (currentReport.findings.some((f) => f.level === 'error'))
      throw Error('Open Checks and next steps to review errors before previewing.')
    const manager = new THREE.LoadingManager()
    manager.setURLModifier((url) => {
      if (!url.startsWith('blob:')) throw Error('External file refused.')
      return url
    })
    const loader = new GLTFLoader(manager)
    loader.register((p) => new VRMLoaderPlugin(p))
    const asset = await loader.parseAsync(bytes, '')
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
    loadedAsset = asset
    review(true)
    restPose = rig?.humanoid?.getNormalizedPose()
    el('exercise').disabled = !restPose
    el('sheet').disabled = false
    configure()
    el('briefOpen').disabled = false
    dirty = true
    const hasHead = !!rig?.humanoid?.getRawBoneNode('head')
    el('body').disabled = false
    el('head').disabled = !hasHead
    fit(hasHead && !demo)
    const kind = rig ? 'VRM ' + rig.meta.metaVersion : 'GLB'
    el('stats').textContent = [
      file.name,
      kind,
      (json.meshes?.length ?? 0) + ' meshes',
      entries.length + (el('controlTitle').textContent === 'Raw targets' ? ' raw targets' : ' expressions'),
    ].join(' · ')
    el('point').textContent = 'Click the model to read the mesh, triangle and UV.'
    el('message').hidden = true
  } catch (e) {
    el('message').textContent = e.message
  } finally {
    el('example').disabled = el('open').disabled = false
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
    const weights = hit.barycoord.toArray()
    const vertex = [a, b, c][weights.indexOf(Math.max(...weights))]
    if (ix.meshes != null) parts.push('Point ID  ' + [ix.meshes, ix.primitives ?? 0, vertex].join('/'))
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
  if (!model || (!dirty && !rig?.springBoneManager?.joints?.size)) return
  if (rig) rig.update(dt)
  display.render(world, camera)
  dirty = false
})
