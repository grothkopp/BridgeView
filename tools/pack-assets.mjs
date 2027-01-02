// Quantise and meshopt-compress the Blender exports. usage: node tools/pack-assets.mjs <srcdir>
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { dedup, prune, weld, quantize, reorder, meshopt } from '@gltf-transform/functions'
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'
import fs from 'node:fs'
import path from 'node:path'

const [src, only] = process.argv.slice(2)
const out = new URL('../public/ship/', import.meta.url).pathname
fs.mkdirSync(out, { recursive: true })
await MeshoptEncoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const meta = {}
const metaFile = path.join(out, 'ship.json')
if (fs.existsSync(metaFile)) Object.assign(meta, JSON.parse(fs.readFileSync(metaFile)))
for (const f of fs.readdirSync(src).filter((f) => f.endsWith('.glb'))) {
  const name = f.slice(0, -4)
  if (only && !only.split(',').includes(name)) continue
  const doc = await io.read(path.join(src, f))
  for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
    if (name === 'captain') p.setAttribute('TEXCOORD_1', null)
    if (name === 'hull' && !['hull', 'decal', 'screen'].includes(p.getMaterial()?.getName())) p.setAttribute('TEXCOORD_0', null)
  }
  const hull = name === 'hull'
  await doc.transform(prune({ keepAttributes: true, keepLeaves: true }),
    meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeTexcoord: 16, quantizeNormal: hull ? 12 : 10, quantizeColor: 8 }))
  const bin = await io.writeBinary(doc)
  fs.writeFileSync(path.join(out, f), bin)
  if (name === 'hull') { console.log(name, (bin.length / 1e6).toFixed(2), 'MB'); continue }
  meta[name] = JSON.parse(fs.readFileSync(path.join(src, name + '.json')))
  console.log(name, (fs.statSync(path.join(src, f)).size / 1e6).toFixed(1), '->', (bin.length / 1e6).toFixed(2), 'MB')
}
fs.writeFileSync(metaFile, JSON.stringify(meta))
