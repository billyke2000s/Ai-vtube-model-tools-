import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
const paths = new Map([
  ['/', 'viewer.html'],
  ...['brief', 'audit', 'structure', 'geometry', 'builder', 'samples'].map((n) => [
    '/' + n + '.mjs',
    n + '.mjs',
  ]),
  ['/viewer.js', 'viewer.js'],
  ['/vrm.js', 'node_modules/@pixiv/three-vrm/lib/three-vrm.module.js'],
  ...['three.module.js', 'three.core.js'].map((n) => ['/' + n, 'node_modules/three/build/' + n]),
  ...[
    'loaders/GLTFLoader',
    'controls/OrbitControls',
    'utils/BufferGeometryUtils',
    'utils/SkeletonUtils',
  ].map((n) => ['/' + n + '.js', 'node_modules/three/examples/jsm/' + n + '.js']),
])
const server = createServer(async (req, res) => {
  if (req.method !== 'GET' || !paths.has(req.url)) {
    res.writeHead(404)
    res.end()
    return
  }
  try {
    const bytes = await readFile(new URL(paths.get(req.url), import.meta.url))
    res.writeHead(200, {
      'Content-Type': (req.url === '/' ? 'text/html' : 'text/javascript') + '; charset=utf-8',
      'Cache-Control': 'no-store',
      'Content-Security-Policy':
        "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; img-src blob: data:; connect-src blob:; frame-ancestors 'none'; base-uri 'none'",
    })
    res.end(bytes)
  } catch {
    res.writeHead(500)
    res.end('Missing dependency. Run npm ci --prefix verify first.')
  }
})
server.on('error', (e) => {
  console.error(e.message)
  process.exitCode = 1
})
server.listen(4317, '127.0.0.1', () =>
  console.log('Open http://127.0.0.1:4317 in a WebGL2 browser. Ctrl+C stops the server.'),
)
