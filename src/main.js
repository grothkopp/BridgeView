import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { EffectComposer, RenderPass, EffectPass, BloomEffect, ToneMappingEffect, ToneMappingMode, VignetteEffect, NoiseEffect, BlendFunction, HueSaturationEffect, Effect, SMAAEffect, SMAAPreset } from 'postprocessing'
import { loadTextures, material, shared } from './materials.js'
import { makeSky } from './sky.js'
import { consoleMaterial, rearMaterial, frontMaterial, coreMaterial, forcefieldMaterial, hazeMaterial } from './screens.js'
import { FloorMirror } from './reflector.js'
import { Player } from './player.js'
import { Hull, Orbit } from './hull.js'
import { Sound } from './audio.js'
import { ROOMS, CX, zoneOf, drawPlan, inside } from './plan.js'

const $ = (id) => document.getElementById(id)
const Q = new URLSearchParams(location.search)
const touch = matchMedia('(pointer: coarse)').matches
const canvas = $('view')
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false, depth: false })
renderer.toneMapping = THREE.NoToneMapping
renderer.info.autoReset = false
const scene = new THREE.Scene()
const camera = new THREE.PerspectiveCamera(68, 1, 0.04, 400)
camera.layers.enable(1)                       // layer 1: captain, kept out of mirrors
const sky = makeSky(renderer, touch ? 2048 : 4096)
scene.add(sky.mesh)
const mirror = new FloorMirror()
const clock = { t: performance.now(), getDelta() { const n = performance.now(), d = (n - this.t) / 1000; this.t = n; return d } }

// ------------------------------------------------------------------ rooms
const rooms = {}, doors = []
// where the hull stands relative to a room: the deck is really up on the spine, and side windows
// are screens fed by cameras on the skin, so the wing is shown from there
const HULL_AT = {
  deck: { at: [14, 1.6, -7.9], parts: ['body', 'wing', 'glass', 'plume', 'cover'] },
  hangar: { at: [0, 0, 0], parts: ['body', 'wing'] },
  mess: { at: [14.6, 56.4, -6.95], parts: ['wing'] },
  ready: { at: [14.2, 65.1, -7.5], parts: ['wing'] },
}
let meta = {}, captain = null, chair = null
const v3 = (p) => new THREE.Vector3(p[0], p[2], -p[1])
const PROBE = { mess: [-2.6, -19.3, 1.6], hangar: [5, -56.5, 2.2], engine: [0.2, -34.3, 1.8], corridor: [CX, -28.05, 1.5], bridge: [0, -1.6, 2.0], deck: [11.2, -22.4, 1.7], captain: [0, 0, 1] }

function makeRoom(name, info) {
  const b = info.bounds?.[0] ?? [-9, -9, 0, 9, 9, 4], p = PROBE[name] ?? info.probes?.[0] ?? [0, 0, 1]
  const slide = name === 'corridor'
  if (slide) { b[1] = p[1] - 7; b[4] = p[1] + 7 }
  return {
    name, info, group: new THREE.Group(), lit: [], nodes: {}, captured: false, probe: v3(p),
    env: {
      uBoxMin: { value: new THREE.Vector3(b[0], b[2] - 0.02, -b[4]) }, uBoxMax: { value: new THREE.Vector3(b[3], b[5], -b[1]) },
      uProbe: { value: v3(p) }, uSlide: { value: slide ? 1 : 0 }, uShift: { value: new THREE.Vector3() }, uCut: { value: 0 },
    },
  }
}
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
const special = { rear: null, front: frontMaterial(), core: coreMaterial(), forcefield: forcefieldMaterial(), haze: hazeMaterial() }

async function loadRoom(name) {
  const room = makeRoom(name, meta[name])
  const [gltf, lm] = await Promise.all([
    loader.loadAsync(`./ship/${name}.glb`),
    name === 'captain' ? null : new THREE.TextureLoader().loadAsync(`./ship/${name}${touch ? '_s' : ''}.webp`),
  ])
  if (lm) {
    lm.flipY = false; lm.channel = 1; lm.colorSpace = THREE.SRGBColorSpace; lm.anisotropy = 4
    if (touch) lm.generateMipmaps = true
  }
  const pivots = meta[name].pivots ?? {}
  gltf.scene.updateMatrixWorld(true)
  const meshes = []
  gltf.scene.traverse((o) => o.isMesh && meshes.push(o))
  for (const o of meshes) {
    const mn = o.material.name
    let part = o.name
    let q = o
    while (q && !q.name.startsWith(name)) q = q.parent
    part = (q?.name ?? name).slice(name.length + 1).replace(/_\d+$/, '')
    let m
    if (mn === 'screen' || mn === 'desk') m = room['m' + mn] ??= consoleMaterial(mn, room)
    else if (mn === 'rear') m = special.rear ??= rearMaterial(room, sky)
    else if (mn === 'frontglass') m = special.front
    else if (mn === 'forcefield') m = special.forcefield
    else if (mn === 'core') m = special.core
    else m = material(mn, room, lm)
    const mesh = new THREE.Mesh(o.geometry, m)
    mesh.matrixAutoUpdate = false
    mesh.matrix.copy(o.matrixWorld)
    if (mn === 'frontglass') { mesh.visible = false; special.frontMesh = mesh; mesh.renderOrder = 20 }
    if (mn === 'forcefield') mesh.renderOrder = 21
    let g = room.nodes[part]
    if (!g) {
      g = room.nodes[part] = new THREE.Group()
      const pv = pivots[part]
      if (pv && pv.length === 3) { g.userData.pivot = v3(pv); g.position.copy(g.userData.pivot) }
      room.group.add(g)
    }
    if (g.userData.pivot) mesh.matrix.premultiply(new THREE.Matrix4().makeTranslation(g.userData.pivot.clone().negate()))
    g.add(mesh)
  }
  for (const d of meta[name].doors ?? []) {
    const l = room.nodes[`door_${d.name}_l`], r = room.nodes[`door_${d.name}_r`], g = new THREE.Group()
    if (l) g.add(l); if (r) g.add(r)                 // leaves show from either side
    scene.add(g); doors.push({ ...d, l, r, g, open: 0, want: 0 })
  }
  if (name === 'engine') {
    const haze = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.2, 9, 48, 1, true), special.haze)
    haze.position.set(-5.6, 4.6, 34.3); haze.renderOrder = 22
    room.group.add(haze)
  }
  scene.add(room.group)
  rooms[name] = room
  return room
}

// Doors live in the room that modelled them but open between two compartments.
const LINK = { ready: ['bridge', 'ready'], mess: ['corridor', 'mess'], deck: ['corridor', 'deck'], lift: ['deck', 'deck'], engine: ['corridor', 'engine'], airlock: ['corridor', 'airlock'], hangar: ['corridor', 'hangar'] }

const ship = {
  floor(x, y) {
    if (y < -7 || !meta.bridge) return 0
    const r = Math.hypot(x, y - 2.1)
    if (Math.abs(x) > 5.4) return 0
    return y > -1.2 || r < 6.72 ? 0.32 : r < 7.17 ? 0.16 : 0
  },
  _c: null,
  walls(x, y) {
    const c = (this._c ??= { x: 1e9, y: 1e9, segs: [], discs: [] })
    if (Math.hypot(c.x - x, c.y - y) > 1) {
      c.x = x; c.y = y; c.segs = []; c.discs = []
      const near = (a) => { const t = Math.max(0, Math.min(1, ((x - a[0]) * (a[2] - a[0]) + (y - a[1]) * (a[3] - a[1])) / ((a[2] - a[0]) ** 2 + (a[3] - a[1]) ** 2 || 1))); return Math.hypot(a[0] + (a[2] - a[0]) * t - x, a[1] + (a[3] - a[1]) * t - y) < 2.2 }
      for (const n in meta) { if (n === 'captain') continue; c.segs.push(...(meta[n].walls ?? []).filter(near)); c.discs.push(...(meta[n].circles ?? []).filter((k) => Math.hypot(k[0] - x, k[1] - y) < k[2] + 2.2)) }
      c.base = c.segs
    }
    c.segs = c.base.slice()
    for (const d of doors) if (d.open < 0.55) { const h = d.w / 2; c.segs.push([d.x - d.dir[0] * h, d.y - d.dir[1] * h, d.x + d.dir[0] * h, d.y + d.dir[1] * h]) }
    return c
  },
}
const player = new Player(ship, canvas)
const sound = new Sound()
const hull = new Hull(renderer, sky, touch), orbit = new Orbit(canvas)
player.stepCb = (s) => sound.step(s)

// ------------------------------------------------------------ room probes
const pmrem = new THREE.PMREMGenerator(renderer)
const cubeRT = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter })
const cubeCam = new THREE.CubeCamera(0.05, 300, cubeRT)

function capture(room, passes = 3) {
  const vis = Object.values(rooms).map((r) => [r, r.group.visible])
  for (const [r] of vis) r.group.visible = r === room || (room.name === 'bridge' && r.name === 'corridor')
  shared.uReflOn.value = 0
  const was = sky.uniforms.uOut.value; sky.out(false)
  const yaw = sky.uniforms.uYaw.value, hv = hull.group.visible; sky.face(room.name); hull.group.visible = false
  const oldFront = special.frontMesh?.visible
  for (let i = 0; i < passes; i++) {
    cubeCam.position.copy(room.probe)
    cubeCam.update(renderer, scene)
    const rt = pmrem.fromCubemap(cubeRT.texture)
    for (const m of room.lit) { m.envMap = rt.texture; if (i === 0 && !room.captured) m.needsUpdate = true }
    room.rt?.dispose(); room.rt = rt
  }
  if (special.frontMesh) special.frontMesh.visible = oldFront
  sky.uniforms.uYaw.value = yaw; hull.group.visible = hv; if (was) sky.out(true, hull.u.uSunDir.value)
  room.captured = true
  shared.uReflOn.value = 1
  for (const [r, v] of vis) r.group.visible = v
}

// ----------------------------------------------------------------- image
const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType, multisampling: touch ? 2 : 4 })
composer.addPass(new RenderPass(scene, camera))
const bloom = new BloomEffect({ mipmapBlur: true, intensity: 0.55, luminanceThreshold: 1.9, luminanceSmoothing: 0.5, radius: 0.72, levels: 7 })
const tone = new ToneMappingEffect({ mode: ToneMappingMode.AGX })
const grade = new HueSaturationEffect({ saturation: 0.14 })
// filmic S-curve on luminance: contrast without crushing or tinting the shadows
const bc = new Effect('Curve', `
  float sc( float x ) { x = clamp( x, 0., 1. ); float a = pow( x, 1.85 ), b = pow( 1. - x, 1.85 ); return a / ( a + b ); }
  void mainImage( const in vec4 i, const in vec2 uv, out vec4 o ) {
    float l = max( dot( i.rgb, vec3( .3, .59, .11 ) ), 1e-4 );
    vec3 pc = vec3( sc( i.r ), sc( i.g ), sc( i.b ) ), lm = i.rgb * sc( l ) / l;
    vec3 c = mix( lm, pc, .45 );
    c = mix( vec3( dot( c, vec3( .3, .59, .11 ) ) ), c, .35 + .65 * smoothstep( .0, .16, l ) );
    // the tone mapper bleaches bright lamplight: give warm tones their gold back
    float gold = smoothstep( .02, .10, i.r - i.b ) * smoothstep( .30, .85, l );
    c = mix( c, c * vec3( 1.06, .99, .87 ), gold );
    float teal = smoothstep( .05, .22, i.g - i.r ) * smoothstep( -.10, .02, i.g - i.b );       // and teal its green
    c = mix( c, c * vec3( .62, 1.02, .94 ), teal );
    o = vec4( clamp( c, 0., 1. ), i.a );
  }`)
const vig = new VignetteEffect({ offset: 0.28, darkness: 0.42 })
const grain = new NoiseEffect({ blendFunction: BlendFunction.OVERLAY, premultiply: false }); grain.blendMode.opacity.value = 0.055
composer.addPass(new EffectPass(camera, bloom, tone, bc, grade, vig))
composer.addPass(new EffectPass(camera, new SMAAEffect({ preset: SMAAPreset.MEDIUM }), grain))
renderer.toneMappingExposure = 1.5

let dpr = Math.min(devicePixelRatio || 1, touch ? 1.25 : 1.6), W = 0, H = 0
if (Q.has('dpr')) dpr = +Q.get('dpr')
function resize() {
  W = innerWidth; H = innerHeight
  renderer.setPixelRatio(dpr); composer.setSize(W, H)
  camera.aspect = W / H
  camera.fov = orbit.on ? 38 : W > H ? 65 : 78
  if (Q.has('fov')) camera.fov = +Q.get('fov')
  camera.updateProjectionMatrix()
  mirror.setSize(W * dpr, H * dpr)
}
addEventListener('resize', resize)

// ------------------------------------------------------------------- loop
let zone = '', t0 = 0, frames = 0, acc = 0, placeT = 0, paused = false, time = 0
function visibility() {
  const z = zoneOf(player.x, player.y), show = new Set([z])
  sky.face(z)
  if (z === 'bridge') { show.add('corridor'); show.add('ready') }   // its door frame closes the gap beside the bronze doors
  if (z === 'corridor') show.add('bridge')
  for (const d of doors) if (d.open > 0.004) { const [a, b] = LINK[d.name]; if (show.has(a) || show.has(b)) { show.add(a); show.add(b) } }
  if (show.has('corridor')) show.add('bridge')
  // walking through a doorway: keep both sides
  for (const n in rooms) rooms[n].group.visible = n === 'captain' || show.has(n)
  // the ship itself through the windows, except while the lift is still down
  const at = z === 'deck' && !lift.level ? null : HULL_AT[z]
  hull.show(at ? at.parts : null, at?.at)
  for (const d of doors) d.g.visible = LINK[d.name].some((n) => show.has(n))
  for (const n of show) if (rooms[n] && !rooms[n].captured) capture(rooms[n])
  if (rooms.captain && rooms[z]?.rt && rooms.captain.from !== z) {
    rooms.captain.from = z
    for (const m of rooms.captain.lit) { m.envMap = rooms[z].rt.texture; m.needsUpdate = !m.userData.on; m.userData.on = 1 }
    for (const k in rooms.captain.env) if (k !== 'uShift' && k !== 'uCut') rooms.captain.env[k].value = rooms[z].env[k].value
  }
  if (z !== zone) {
    zone = z
    const r = ROOMS[z], p = $('place'); p.children[0].textContent = r.title; p.children[1].textContent = 'Agentic Excellence'; p.classList.add('on'); placeT = time + 3.2
  }
  if (placeT && time > placeT) { $('place').classList.remove('on'); placeT = 0 }
}
// ----------------------------------------------------------------- outside
const OUT = { bridge: [0, 0, 0], hangar: [0, 0, 0], deck: HULL_AT.deck.at.map((v) => -v) }   // rooms seen through the ship's windows
function outside(on = !orbit.on) {
  if (on === orbit.on || !hull.env) return
  orbit.on = on; orbit.t = 0; if (!on) sky.out(false)
  for (const n in OUT) {
    const r = rooms[n]; if (!r) continue
    const a = on ? OUT[n] : [0, 0, 0]
    r.group.position.copy(v3(a)); r.env.uShift.value.copy(r.group.position); r.env.uCut.value = on && n === 'bridge' ? 1 : 0
  }
  for (const k of ['ribs', 'cabin']) if (rooms.deck?.nodes[k]) rooms.deck.nodes[k].visible = !on
  player.enabled = !on && started; player.keys.clear()
  document.body.classList.toggle('out', on)
  $('outbtn').textContent = on ? 'An Bord (V)' : 'Außenansicht (V)'
  if (on) { document.exitPointerLock?.(); $('prompt').hidden = true; $('prompt').dataset.t = '' } else { camera.up.set(0, 1, 0); zone = ''; if (!touch && started) player.lock() }
  camera.near = on ? 0.6 : 0.04; camera.far = on ? 700 : 400
  resize()
}
function outsideTick(dt) {
  orbit.update(dt, camera, keysOut); camera.updateMatrixWorld()
  for (const n in rooms) rooms[n].group.visible = n in OUT
  for (const d of doors) d.g.visible = false
  hull.show('all'); sky.out(true, hull.u.uSunDir.value)
  for (const n in OUT) if (rooms[n] && !rooms[n].captured) capture(rooms[n])
  sky.update(time)
  renderer.info.reset(); shared.uReflOn.value = 0
  composer.render()
}
const keysOut = new Set()
addEventListener('keydown', (e) => orbit.on && keysOut.add(e.code)); addEventListener('keyup', (e) => keysOut.delete(e.code)); addEventListener('blur', () => keysOut.clear())

// The observation deck sits on the back of the ship, a lift ride above the corridor. The cabin never
// really moves: its two doors exclude each other, and what lies behind them changes in between.
const CABIN = [5.98, 8.5, -23.7, -21.1], RIDE = 2.6
const lift = { level: 0, t: 0, in: false }
function liftUpdate(dt) {
  const { x, y } = player, on = zoneOf(x, y) === 'deck', cab = on && x < CABIN[1]
  const well = cab && x > CABIN[0] + 0.45 && x < CABIN[1] - 0.4        // clear of both doors
  if (!cab) { lift.in = false; lift.t = 0; lift.level = on ? 1 : 0 }      // it waits where the captain is
  else if (well && !lift.in) { lift.in = true; lift.t = RIDE; if (player.enabled) sound.lift?.(RIDE) }
  if (lift.t > 0) { const was = lift.t; lift.t = Math.max(0, lift.t - dt); if (was > RIDE / 2 && lift.t <= RIDE / 2) lift.level ^= 1 }
  const bars = (lift.bars ??= liftBars())
  bars.visible = lift.t > 0 && lift.t < RIDE - 0.45
  if (bars.visible) bars.children.forEach((b, i) => { const k = (((lift.level ? 1 : -1) * lift.t * 1.3 + i / 3) % 1 + 1) % 1; b.position.y = 0.3 + 2.0 * k; b.material.opacity = Math.sin(k * Math.PI) * Math.sin((1 - lift.t / RIDE) * Math.PI) })
}
function liftBars() {                          // light running over the cabin walls during the ride
  const g = new THREE.Group()
  for (let i = 0; i < 3; i++) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.05, 2.47), new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 3.2, 1.6), transparent: true, depthWrite: false, side: THREE.BackSide }))
    m.position.set(7.2, 1, 22.4); g.add(m)
  }
  scene.add(g); return g
}
const held = (d) => lift.t > 0 || (d.name === 'deck' ? lift.level === 1 : d.name === 'lift' ? lift.level === 0 : false)
function doorsUpdate(dt) {
  for (const d of doors) {
    const px = player.x - d.x, py = player.y - d.y
    const along = Math.abs(px * d.dir[0] + py * d.dir[1]), off = Math.abs(px * d.dir[1] - py * d.dir[0])
    const own = d.name === 'deck' || d.name === 'lift', cabin = own && lift.in && !held(d)
    const want = !(own && held(d)) && ((off < (own ? 1.5 : 1.9) && along < 1.25) || cabin) ? 1 : 0
    if (want !== d.want) { d.want = want; if (player.enabled) sound.door(want) }
    d.open += Math.sign(want - d.open) * Math.min(Math.abs(want - d.open), dt * 2.3)
    const e = d.open * d.open * (3 - 2 * d.open) * d.w * 0.485
    d.l?.position.set(-d.dir[0] * e, 0, d.dir[1] * e); d.r?.position.set(d.dir[0] * e, 0, -d.dir[1] * e)
  }
}
let chairYaw = 0
function chairUpdate(dt) {
  if (!chair) return
  const target = player.sitting || player.seat > 0.02 ? player.bodyYaw : chairRest
  let d = target - chairYaw; d = Math.atan2(Math.sin(d), Math.cos(d))
  chairYaw += d * (1 - Math.exp(-dt * 5)); chair.rotation.y = -(chairYaw - Math.PI)
  const near = !player.sitting && Math.hypot(player.x, player.y) < 1.5, pr = $('prompt')
  const txt = player.sitting ? 'E: aufstehen' : near ? 'E: Platz nehmen' : ''
  if (pr.dataset.t !== txt) { pr.dataset.t = txt; pr.textContent = touch ? txt.slice(3).replace(/^./, (c) => c.toUpperCase()) : txt; pr.hidden = !txt }
}
let chairRest = Math.PI                        // as in the renders: facing the room
function sit() {
  if (player.sitting) { player.sitting = false; chairRest = chairYaw; player.x = Math.sin(player.bodyYaw) * 0.85; player.y = Math.cos(player.bodyYaw) * 0.85 }
  else if (Math.hypot(player.x, player.y) < 1.5) { player.sitting = true; player.x = 0; player.y = -0.02; player.yaw = chairYaw; player.bodyYaw = chairYaw; player.turn = 1; player.pitch = -0.03 }
}

function frame() {
  requestAnimationFrame(frame)
  const dt = Math.min(clock.getDelta(), 0.1)
  if (paused) return
  tick(dt)
  // adapt the resolution to the machine
  frames++; acc += dt
  if (acc > 2 && started && !Q.has('dpr')) {
    const fps = frames / acc; frames = acc = 0
    const cap = Math.min(devicePixelRatio || 1, touch ? 1.5 : 2)
    const next = fps < 42 ? Math.max(0.7, dpr * 0.85) : fps > 57 && dpr < cap && !frame.low ? Math.min(cap, dpr * 1.08) : dpr
    if (fps < 42) frame.low = 1
    if (Math.abs(next - dpr) > 0.02) { dpr = next; resize() }
  }
}
function tick(dt) {
  time += dt
  shared.uTime.value = time
  if (orbit.on) return outsideTick(dt)
  if (player.sitting && player.turn > 0) {     // the chair swings round to the bow window
    player.turn -= dt * 0.55
    const d = Math.atan2(Math.sin(-player.yaw), Math.cos(-player.yaw)) || 0
    player.yaw += d * (1 - Math.exp(-dt * 2.4))
  }
  player.update(dt); liftUpdate(dt); doorsUpdate(dt); chairUpdate(dt)
  player.camera(camera); player.animate(captain); camera.updateMatrixWorld()
  visibility(); sky.update(time)
  draw(dt)
}
let plane = 0, clarity = 1                     // level the mirror lies on; fades out and in when the captain changes level
function draw(dt = Infinity) {
  renderer.info.reset()
  const want = player.z > 0.24 ? 0.32 : 0
  if (want !== plane) { clarity -= dt * 7; if (clarity <= 0) { plane = want; clarity = 0 } }
  if (want === plane) clarity = Math.min(1, clarity + dt * 4)
  mirror.render(renderer, scene, camera, plane, clarity)
  composer.render()
}

// -------------------------------------------------------------- interface
let started = false
const mapEl = $('map'), plan = $('plan')
let hit = null, hover = ''
function paintMap() {
  const r = plan.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, 2)
  plan.width = r.width * k; plan.height = r.height * k
  const c = plan.getContext('2d'); c.setTransform(k, 0, 0, k, 0, 0)
  hit = drawPlan(c, r.width, r.height, { pos: [player.x, player.y], yaw: player.yaw, zone, hover })
}
function toggleMap(on = mapEl.hidden) {
  mapEl.hidden = !on; player.enabled = !on && started; player.keys.clear()
  if (on) { document.exitPointerLock?.(); paintMap() } else if (!touch) player.lock()
}
const roomAt = (e) => { const r = plan.getBoundingClientRect(), p = hit?.inv(e.clientX - r.left, e.clientY - r.top); return p && Object.keys(ROOMS).find((n) => inside(p, ROOMS[n].poly)) }
plan.addEventListener('pointermove', (e) => { const n = roomAt(e) ?? ''; if (n !== hover) { hover = n; paintMap() } })
plan.addEventListener('click', (e) => { const n = roomAt(e); if (n) { player.place(...ROOMS[n].spawn); toggleMap(false) } })
$('mapbtn').onclick = () => toggleMap(true)
$('mapclose').onclick = () => toggleMap(false)
$('prompt').onclick = sit
$('outbtn').onclick = () => outside()
addEventListener('keydown', (e) => {
  if (!started || e.repeat) return
  if (e.code === 'KeyV' && mapEl.hidden) outside()
  if (e.code === 'Escape' && orbit.on) outside(false)
  if (orbit.on) { if (e.code === 'KeyT') sound.toggle(); return }
  if (e.code === 'KeyM' || (e.code === 'Escape' && !mapEl.hidden)) toggleMap()
  if (e.code === 'KeyE' && mapEl.hidden) sit()
  if (e.code === 'KeyT') sound.toggle()
})
addEventListener('resize', () => !mapEl.hidden && paintMap())
document.addEventListener('visibilitychange', () => { paused = document.hidden; clock.getDelta() })
renderer.domElement.addEventListener('webglcontextlost', (e) => { e.preventDefault(); location.reload() })

function begin() {
  started = true; player.enabled = true
  $('start').classList.add('gone'); setTimeout(() => ($('start').hidden = true), 900)
  $('hud').hidden = false; zone = ''
  sound.start(); if (!touch) player.lock()
}
$('go').onclick = begin

/**
 * Display surfaces, for later content.
 *   bridge.setScreen('rear', source)   mission display on the aft bulkhead (2.89:1)
 *   bridge.setScreen('front', source)  overlay on the bow window (transparent images work)
 * source: canvas, image or video element, THREE.Texture, image URL, or null to reset.
 */
async function setScreen(which, source) {
  let t = source
  if (typeof source === 'string') t = await new THREE.TextureLoader().loadAsync(source)
  else if (source instanceof HTMLVideoElement) t = new THREE.VideoTexture(source)
  else if (source && !source.isTexture) t = source instanceof HTMLCanvasElement ? new THREE.CanvasTexture(source) : Object.assign(new THREE.Texture(source), { needsUpdate: true })
  if (t) t.colorSpace = THREE.SRGBColorSpace
  if (which === 'rear') { special.rear.uniforms.tContent.value = t; special.rear.uniforms.uContent.value = t ? 1 : 0 }
  else { special.front.uniforms.tContent.value = t; special.front.uniforms.uOpacity.value = t ? 1 : 0; special.frontMesh.visible = !!t }
  return t
}
window.bridge = {
  setScreen, player, rooms, doors, renderer, camera, scene, shared, tone, bloom, bc, grade, grain, THREE,
  go: (n) => player.place(...ROOMS[n].spawn),
  /** fixed camera for comparisons: ship coordinates, look-at target, vertical fov */
  shot(pos, target, fov = 45, { body = false, open = [] } = {}) {
    paused = true
    player.x = pos[0]; player.y = pos[1]; player.z = ship.floor(pos[0], pos[1])
    for (const d of doors) { d.want = d.open = open.includes(d.name) ? 1 : 0 }
    lift.t = 0
    if (zoneOf(pos[0], pos[1]) === 'deck') lift.level = 1
    doorsUpdate(0); chairUpdate(0.016)
    camera.fov = fov; camera.updateProjectionMatrix()
    camera.position.copy(v3(pos)); camera.lookAt(v3(target)); camera.updateMatrixWorld()
    visibility(); if (rooms.captain) rooms.captain.group.visible = body
    sky.update(time); draw(); draw()
    return renderer.info.render
  },
  /** the ship from outside: ship coordinates again */
  shotOut(pos, target, fov = 38) {
    outside(true); paused = true
    camera.fov = fov; camera.updateProjectionMatrix()
    const keep = orbit.update; orbit.update = () => { camera.position.copy(v3(pos)); camera.lookAt(v3(target)) }
    outsideTick(0); outsideTick(0); orbit.update = keep
    return renderer.info.render
  },
  hull, orbit, outside, lift, HULL_AT, sky,
  resume() { paused = false; resize() },
  tick,
}

// ------------------------------------------------------------------- boot
async function boot() {
  loadTextures(); resize()
  meta = await (await fetch('./ship/ship.json')).json()
  const names = ['bridge', 'corridor', 'captain', 'ready', 'mess', 'deck', 'engine', 'airlock', 'hangar'].filter((n) => meta[n])
  let done = 0
  const bar = $('bar').firstElementChild
  await Promise.all(names.map((n) => loadRoom(n).then(() => { bar.style.width = `${(++done / names.length) * 100}%`; if (ROOMS[n]) $('status').textContent = `${ROOMS[n].title} bereit` })))
  await hull.load(loader); hull.show(null); scene.add(hull.group)
  chair = rooms.bridge.nodes.chair
  chairYaw = Math.PI
  const C = rooms.captain
  if (C) { captain = { root: C.group, nodes: C.nodes }; C.group.traverse((o) => o.layers.set(1)); nest(C) }
  await new Promise((r) => { const m = THREE.DefaultLoadingManager; const f = () => r(); m.onLoad = f; setTimeout(f, 2500) })
  hull.prepare(scene, pmrem)
  player.place(...ROOMS[Q.get('room') in ROOMS ? Q.get('room') : 'bridge'].spawn)
  tick(0.016)
  $('status').textContent = 'Willkommen, Captain'
  $('start').classList.add('ready'); $('go').disabled = false; $('go').focus()
  window.ready = true
  frame()
  // warm the other rooms while the title is up
  for (const n of names) if (ROOMS[n] && !rooms[n].captured) { await new Promise((r) => setTimeout(r, 120)); if (!rooms[n].captured) capture(rooms[n]) }
  window.warm = true
}
// limb hierarchy: forearm on arm, shin on thigh, foot on shin
function nest(C) {
  for (const s of ['l', 'r']) for (const [c, p] of [[`fore_${s}`, `arm_${s}`], [`shin_${s}`, `thigh_${s}`], [`foot_${s}`, `shin_${s}`]]) {
    const a = C.nodes[c], b = C.nodes[p]; if (!a || !b) continue
    a.position.copy(a.userData.pivot).sub(b.userData.pivot); b.add(a)
  }
}
boot().catch((e) => { console.error(e); $('status').textContent = 'Start fehlgeschlagen: ' + e.message })
