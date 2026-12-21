import fs from 'node:fs'
import { join } from 'node:path'
import { createHash } from 'node:crypto'
import { examine } from './runtime.mjs'
import { graph, unpack } from './structure.mjs'
import { makeBrief } from './brief.mjs'
import { ordered } from './audit.mjs'
import { build, proposal } from './builder.mjs'
import { sample, samples } from './samples.mjs'

const help = `From the project root, after npm ci --prefix verify
  node verify/doctor.mjs demo NEW_FOLDER
  node verify/doctor.mjs audit MODEL [--goal auto|avatar|creature|item] [--face auto|full|eyes|speech|none] [--max-triangles COUNT] [--json|--brief]
  node verify/doctor.mjs inventory MODEL
  node verify/doctor.mjs measure AVATAR.vrm M/P/V M/P/V CONTROL [CONTROL ...]
  node verify/doctor.mjs compare BEFORE AFTER [--goal GOAL] [--face auto|full|eyes|speech|none] [--max-triangles COUNT]
  node verify/doctor.mjs plan SOURCE.glb NEW_PROFILE.json
  node verify/doctor.mjs build SOURCE.glb REVIEWED_PROFILE.json NEW_MODEL.vrm
Read docs/quickstart.md before building. Files are written only to new paths.`
const json = (x) => JSON.stringify(x, null, 2) + '\n'
const write = (file, data) => fs.writeFileSync(file, data, { flag: 'wx' })
const digest = (data) => createHash('sha256').update(data).digest('hex')
const load = (file) => fs.readFileSync(file)
const fail = (message) => {
  throw Error(message)
}
const blocked = (r) => r.findings.some((f) => f.level === 'error')
function describe(r) {
  const { stats: s, geometry: g, runtime: v } = r
  console.log(
    r.format +
      ' · ' +
      r.mode +
      ' · ' +
      s.triangles +
      ' stored triangles · ' +
      s.skinned +
      ' skinned mesh nodes · ' +
      s.clips +
      ' clips · ' +
      s.expressions +
      ' expression groups',
  )
  console.log('Target hints', r.targets, '\nRecognised morph binds', r.bindings)
  console.log(
    'glTF errors',
    r.validation.numErrors,
    '· warnings',
    r.validation.numWarnings,
    '· decoded primitives',
    g?.primitives ?? 'pending',
  )
  if (v?.humanoid) {
    console.log('Maximum sampled displacement in mm for each rotation', v.poses)
    for (const [key, control] of Object.entries(v.controls))
      console.log(key, '· 10% and 100% input ·', control.map((x) => x.peakMm).join(' / '), 'mm')
  }
  for (const f of ordered(r)) console.log('[' + f.level + '] ' + f.code + ' · ' + f.detail + ' ' + f.action)
  for (const x of r.manual) console.log('[visual] ' + x)
}
function usable(r) {
  if (blocked(r) || !r.runtime?.loaded) {
    describe(r)
    fail('Resolve errors first. No new model written.')
  }
}
async function exportChecked(bytes, plan, dest) {
  if (!/\.vrm$/i.test(dest)) fail('Use a new .vrm file.')
  if (plan.sourceSha256 !== digest(bytes))
    fail('The profile belongs to different bytes. Run plan on this source again.')
  const result = build(bytes, plan)
  const report = await examine(result)
  usable(report)
  if (!report.runtime.humanoid) fail('No active humanoid.')
  write(dest, result)
  if (!load(dest).equals(Buffer.from(result))) fail('Saved bytes differ from tested output.')
  return report
}
function profile(bytes) {
  const { doc } = unpack(bytes)
  if (doc.extensions?.VRM || doc.extensions?.VRMC_vrm)
    fail('Use a source GLB here. Inspect an existing VRM with audit.')
  return { sourceSha256: digest(bytes), ...proposal(doc) }
}
async function demo(dir) {
  fs.mkdirSync(dir)
  for (const kind of Object.keys(samples)) {
    const source = sample(kind),
      base = join(dir, kind),
      item = kind === 'pin'
    write(base + '.glb', source)
    const first = await examine(load(base + '.glb'), { goal: item ? 'item' : 'avatar' })
    usable(first)
    write(base + '.source.json', json(first))
    let report = first
    if (!item) {
      const p = profile(source)
      p.meta.name = samples[kind]
      p.meta.authors = ['AI VTuber Model Tools']
      p.reviewed = true
      write(base + '.profile.json', json(p))
      report = await exportChecked(source, p, base + '.vrm')
      write(base + '.audit.json', json(report))
    }
    const output = load(base + (item ? '.glb' : '.vrm'))
    write(base + '.brief.txt', makeBrief(unpack(output).doc, null, report) + '\n')
    console.log(
      samples[kind] +
        ' · ' +
        report.format +
        ' · ' +
        (report.findings.map((f) => f.code).join(', ') || 'visual tests next'),
    )
  }
}
async function main([cmd, ...args]) {
  if (!cmd || cmd === '--help') return console.log(help)
  if (cmd === 'inventory' && args.length === 1) {
    const { doc } = unpack(load(args[0]))
    const tree = graph(doc)
    const joints = new Set((doc.skins ?? []).flatMap((s) => s.joints ?? []))
    const nodes = (doc.nodes ?? []).map((n, index) => ({
      index,
      name: n.name,
      parent: tree.parent.get(index),
      active: tree.active.has(index),
      joint: joints.has(index),
      mesh: n.mesh,
      skin: n.skin,
    }))
    const meshes = (doc.meshes ?? []).map((m, index) => ({
      index,
      name: m.name,
      targets: Array.from({ length: m.primitives?.[0]?.targets?.length ?? 0 }, (_, i) => ({
        index: i,
        name: m.extras?.targetNames?.[i],
      })),
    }))
    return process.stdout.write(json({ nodes, meshes }))
  }
  if (cmd === 'measure' && args.length >= 4) {
    const [file, a, b, ...controls] = args
    const report = await examine(load(file), { probe: { a, b, controls } })
    usable(report)
    return process.stdout.write(json({ a, b, controls, measurements: report.measurements }))
  }
  if (cmd === 'demo' && args.length === 1) return demo(args[0])
  if (cmd === 'plan' && args.length === 2) {
    if (!/\.json$/i.test(args[1])) fail('Use a .json profile path.')
    const source = load(args[0])
    const r = await examine(source, { goal: 'avatar' })
    usable(r)
    if (!r.stats.skinned) fail('Fit and skin the rig before planning a humanoid build.')
    write(args[1], json(profile(source)))
    console.log(
      'Review the proposed slots, expression targets and licence. Fill all required fields. See docs/quickstart.md.',
    )
    return
  }
  if (cmd === 'build' && args.length === 3) {
    const src = load(args[0])
    const plan = JSON.parse(
      load(args[1])
        .toString('utf8')
        .replace(/^\uFEFF/, ''),
    )
    usable(await examine(src, { goal: 'avatar' }))
    const report = await exportChecked(src, plan, args[2])
    console.log('Saved a VRM 1 copy. Visual and app tests still required.')
    return describe(report)
  }
  if (!['audit', 'compare'].includes(cmd)) fail(help)
  const file = args.shift(),
    other = cmd === 'compare' ? args.shift() : null
  if (!file || (cmd === 'compare' && !other)) fail(help)
  const options = {}
  let format
  while (args.length) {
    const arg = args.shift()
    if (arg === '--goal' && args.length) options.goal = args.shift()
    else if (arg === '--face' && args.length) options.face = args.shift()
    else if (arg === '--max-triangles' && args.length) options.maxTriangles = Number(args.shift())
    else if (cmd === 'audit' && !format && ['--brief', '--json'].includes(arg)) format = arg
    else fail(help)
  }
  const first = load(file)
  const r = await examine(first, options)
  if (!other) {
    if (blocked(r)) process.exitCode = 1
    if (format === '--json') return process.stdout.write(json(r))
    if (format === '--brief') return console.log(makeBrief(unpack(first).doc, null, r))
    return describe(r)
  }
  const b = await examine(load(other), options)
  const codes = (x) => new Set(x.findings.map((f) => f.code))
  const left = codes(r),
    right = codes(b)
  const lost = (a, b) => Object.keys(a ?? {}).filter((key) => !(key in (b ?? {})))
  console.log(
    json({
      before: r.stats,
      after: b.stats,
      noLongerReported: [...left].filter((k) => !right.has(k)),
      newFindings: [...right].filter((k) => !left.has(k)),
      stillReported: [...right].filter((k) => left.has(k)),
      lostBindingCategories: lost(r.bindings, b.bindings),
      lostRuntimeControls: lost(r.runtime?.controls, b.runtime?.controls),
      beforeMotion: r.runtime,
      afterMotion: b.runtime,
      visualChecks: b.manual,
    }),
  )
  if (blocked(r) || blocked(b)) process.exitCode = 1
}
main(process.argv.slice(2)).catch((e) => {
  console.error(e.message)
  process.exitCode = 1
})
