/** Photograph a VRM from every angle that matters, on one sheet. Everything stays on this computer.
 * node verify/photos.mjs avatar.vrm sheet.png [--face]
 * Uses the Chrome or Edge already installed. Set CHROME to a browser path if neither is found.
 */
import { createServer } from 'node:http'
import { readFile, writeFile } from 'node:fs/promises'
import { chromium } from 'playwright-core'

const args = process.argv.slice(2)
const [model, output] = args.filter((a) => a !== '--face')
if (!model || !output) throw Error('Run node verify/photos.mjs avatar.vrm sheet.png [--face]')
const bytes = await readFile(model)
const allowed = /^\/m\/(three|@pixiv\/three-vrm)\/[\w./-]+\.js$/
const server = createServer(async (req, res) => {
  try {
    if (req.url === '/model') return res.end(bytes)
    const script = allowed.test(req.url) && !req.url.includes('..')
    if (req.url !== '/' && !script) return res.writeHead(404).end()
    const file = script ? req.url.replace('/m/', 'node_modules/') : 'photos.html'
    const data = await readFile(new URL(file, import.meta.url))
    res.writeHead(200, { 'Content-Type': script ? 'text/javascript' : 'text/html' }).end(data)
  } catch {
    res.writeHead(404).end()
  }
})
await new Promise((done) => server.listen(0, '127.0.0.1', done))
const flags = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']
if (process.getuid?.() === 0) flags.push('--no-sandbox')
const choices = process.env.CHROME ? [{ executablePath: process.env.CHROME }] : [{ channel: 'chrome' }, { channel: 'msedge' }]
let browser
for (const choice of choices) browser ??= await chromium.launch({ ...choice, args: flags }).catch(() => undefined)
try {
  if (!browser) throw Error('Chrome or Edge not found. Set CHROME to the path of a Chromium browser.')
  const page = await browser.newPage()
  const broken = new Promise((_, no) => page.on('pageerror', no))
  broken.catch(() => {})
  await page.goto(`http://127.0.0.1:${server.address().port}/`)
  await Promise.race([page.waitForFunction('window.ready', null, { timeout: 180000 }), broken])
  const url = await page.evaluate((f) => window.sheet(f), args.includes('--face'))
  await writeFile(output, Buffer.from(url.split(',')[1], 'base64'), { flag: 'wx' })
  console.log(`Saved ${output}. Now open it and look for anything wrong.`)
} finally {
  await browser?.close()
  server.close()
}
