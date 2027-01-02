// The ship from outside: painted skin with baked planet light, one sun with a shadow map,
// tinted glass, glowing coils and engine plumes. Everything lives in ship coordinates.
import * as THREE from 'three'
import { shared } from './materials.js'
import { consoleMaterial } from './screens.js'

const tex = (f) => { const t = new THREE.TextureLoader().load(`./tex/${f}`); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; t.flipY = false; return t }
const SUN = new THREE.Color(1, 0.84, 0.62)

// colour (linear), metalness, roughness
const SOLID = {
  hull: { c: [1, 1, 1], m: 0.30, r: 0.40, map: 1 },
  trim: { c: [0.90, 0.70, 0.46], m: 0.85, r: 0.36 },
  trimdark: { c: [0.055, 0.058, 0.055], m: 0.6, r: 0.42 },
  hullblack: { c: [0.012, 0.013, 0.013], m: 0.1, r: 0.35 },
  liner: { c: [0.040, 0.038, 0.034], m: 0, r: 0.8 },
  slat: { c: [0.16, 0.155, 0.14], m: 0.8, r: 0.38 },
  nozzle: { c: [0.20, 0.185, 0.165], m: 0.85, r: 0.36 },
  champagne: { c: [0.50, 0.45, 0.38], m: 0.9, r: 0.3 },
  leather: { c: [0.62, 0.49, 0.33], m: 0, r: 0.5 },
  decal: { c: [1, 1, 1], m: 0.15, r: 0.5, decal: 1 },
}
const LIGHTS = {
  coil: [0.16, 2.9, 3.0], coilback: [0.006, 0.17, 0.19], burn: [1.2, 9, 9.6], bowlight: [11, 5.6, 1.7],
  lampwarm: [9, 4.6, 1.4], tiplight: [0.5, 12, 4.2], glow: [7, 4.4, 2.1],
}

const VERT_HEAD = '#include <common>\nattribute vec4 aLight; varying vec3 vLight; varying vec3 vHPos; varying vec3 vHNor; uniform vec3 uHullAt;'
const VERT_BODY = `#include <project_vertex>
  vLight = aLight.rgb * aLight.rgb * 4.; vHPos = ( modelMatrix * vec4( transformed, 1. ) ).xyz - uHullAt;
  vHNor = normalize( mat3( modelMatrix ) * objectNormal );`
const FRAG_HEAD = /* glsl */`#include <common>
  varying vec3 vLight; varying vec3 vHPos; varying vec3 vHNor;
  uniform sampler2D tSun; uniform mat4 uSunMat; uniform vec3 uSunDir, uSunCol; uniform vec2 uSunPx; uniform float uFill;
  float hh( vec3 p ) { p = fract( p * .3183 + .1 ); p *= 17.; return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) ); }
  float hn( vec3 x ) { vec3 i = floor( x ), f = fract( x ); f = f * f * ( 3. - 2. * f );
    return mix( mix( mix( hh( i ), hh( i + vec3( 1, 0, 0 ) ), f.x ), mix( hh( i + vec3( 0, 1, 0 ) ), hh( i + vec3( 1, 1, 0 ) ), f.x ), f.y ),
      mix( mix( hh( i + vec3( 0, 0, 1 ) ), hh( i + vec3( 1, 0, 1 ) ), f.x ), mix( hh( i + vec3( 0, 1, 1 ) ), hh( i + vec3( 1, 1, 1 ) ), f.x ), f.y ), f.z ); }
  float sunLit( vec3 n ) {
    float nl = max( dot( n, uSunDir ), 0. );
    vec3 p = ( uSunMat * vec4( vHPos + n * ( .10 + .16 * ( 1. - nl ) ), 1. ) ).xyz;
    float s = 0., a = 6.2832 * hh( floor( vHPos * 40. ) );
    for ( int i = 0; i < 12; i ++ ) {
      float r = sqrt( ( float( i ) + .5 ) / 12. ) * 2.4, t = a + float( i ) * 2.39996;
      s += step( p.z - .0006, texture2D( tSun, p.xy + vec2( cos( t ), sin( t ) ) * r * uSunPx ).r );
    }
    return s / 12.;
  }`

export class Hull {
  constructor(renderer, sky, small) {
    this.renderer = renderer; this.sky = sky; this.small = small
    this.group = new THREE.Group(); this.nodes = {}
    this.at = new THREE.Vector3()                // where the hull stands relative to the rooms
    const n = small ? 2048 : 4096
    this.rt = new THREE.WebGLRenderTarget(n, n, { depthTexture: new THREE.DepthTexture(n, n, THREE.FloatType), minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter })
    this.cube = new THREE.WebGLCubeRenderTarget(512, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter })
    this.u = {
      uHullAt: { value: this.at }, tSun: { value: this.rt.depthTexture }, uSunMat: { value: new THREE.Matrix4() }, uSunDir: { value: new THREE.Vector3(-0.50, 0.60, -0.62).normalize() },
      uSunCol: { value: new THREE.Vector3(SUN.r, SUN.g, SUN.b).multiplyScalar(5.2) }, uSunPx: { value: new THREE.Vector2(1 / n, 1 / n) }, uFill: { value: 1 },
      uTime: shared.uTime, tSky: { value: this.cube.texture },
    }
    this.room = { name: 'hull', lit: [], env: { uBoxMin: { value: new THREE.Vector3(-900, -900, -900) }, uBoxMax: { value: new THREE.Vector3(900, 900, 900) }, uProbe: { value: new THREE.Vector3() }, uSlide: { value: 0 }, uShift: { value: this.at }, uCut: { value: 0 } } }
    this.mats = {}
  }
  material(name) {
    if (this.mats[name]) return this.mats[name]
    let m
    if (name === 'screen') m = consoleMaterial('screen', this.room)
    else if (name === 'hullglass') m = this.glass()
    else if (LIGHTS[name]) m = new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB(...LIGHTS[name]), side: THREE.DoubleSide })
    else {
      const d = SOLID[name]
      if (!d) console.warn('hull: no material', name)
      m = new THREE.MeshStandardMaterial({ color: new THREE.Color().setRGB(...(d?.c ?? [1, 0, 1])), metalness: d?.m ?? 0, roughness: d?.r ?? 0.5, side: THREE.DoubleSide })
      if (d?.map) { m.map = tex(this.small ? 'hull_s.webp' : 'hull.webp'); m.side = THREE.FrontSide }
      if (d?.decal) { m.map = tex('name.webp'); m.transparent = true; m.depthWrite = false; m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -2 }
      m.onBeforeCompile = (s) => {
        Object.assign(s.uniforms, this.u)
        s.vertexShader = s.vertexShader.replace('#include <common>', VERT_HEAD).replace('#include <project_vertex>', VERT_BODY)
        s.fragmentShader = s.fragmentShader.replace('#include <common>', FRAG_HEAD)
          .replace('#include <map_fragment>', d?.map ? /* glsl */`
            vec4 paint = texture2D( map, vMapUv ); float au = paint.a;
            diffuseColor.rgb *= paint.rgb;` : '#include <map_fragment>')
          .replace('#include <roughnessmap_fragment>', /* glsl */`float roughnessFactor = roughness;
            float wr = hn( vHPos * vec3( 2.2, 2.2, .35 ) ) * .6 + hn( vHPos * vec3( 9., 9., 1.3 ) ) * .4 - .5;
            roughnessFactor *= 1. + .45 * wr;
            vec3 nx = dFdx( vNormal ), ny = dFdy( vNormal );
            roughnessFactor = sqrt( sqrt( pow( roughnessFactor, 4. ) + min( .18, .35 * ( dot( nx, nx ) + dot( ny, ny ) ) ) ) );`)
          .replace('#include <metalnessmap_fragment>', `float metalnessFactor = metalness;${d?.map ? 'metalnessFactor = mix( metalness, .95, au ); roughnessFactor = mix( roughnessFactor, .3, au );' : ''}`)
          .replace('#include <lights_fragment_begin>', /* glsl */`#include <lights_fragment_begin>
            {
              vec3 wn = normalize( vHNor ) * ( gl_FrontFacing ? 1. : -1. );
              IncidentLight sunL; sunL.color = uSunCol * sunLit( wn ); sunL.direction = normalize( ( viewMatrix * vec4( uSunDir, 0. ) ).xyz ); sunL.visible = true;
              RE_Direct( sunL, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
            }`)
          .replace('#include <lights_fragment_maps>', /* glsl */`
            float open = clamp( dot( vLight, vec3( .3, .5, .2 ) ) / .10, .42, 1. );
            irradiance += ( vLight * vec3( 1.7, 1.5, 1.15 ) + vec3( .50, .47, .41 ) * open ) * uFill * PI;
            radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * open;`)
      }
      m.customProgramCacheKey = () => 'hull' + (d?.map ? 'M' : d?.decal ? 'D' : '')
      this.room.lit.push(m)
    }
    m.name = name
    return (this.mats[name] = m)
  }
  // smoky glass: what lies behind stays visible, sky and sun sit on top of it
  glass() {
    return new THREE.ShaderMaterial({
      uniforms: this.u, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      vertexShader: 'varying vec3 vN, vW; void main() { vN = mat3( modelMatrix ) * normal; vec4 w = modelMatrix * vec4( position, 1. ); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: /* glsl */`varying vec3 vN, vW; uniform samplerCube tSky; uniform vec3 uSunDir, uSunCol;
        void main() {
          vec3 v = normalize( vW - cameraPosition ), n = normalize( vN ); n *= - sign( dot( n, v ) );
          float f = .05 + .95 * pow( 1. - max( dot( n, - v ), 0. ), 5. );
          vec3 r = reflect( v, n );
          vec3 c = textureLod( tSky, r, 3. ).rgb * f * 1.3;
          float s = max( dot( r, uSunDir ), 0. );
          c += uSunCol * ( pow( s, 900. ) * 9. + pow( s, 60. ) * .10 ) * ( .3 + f );
          c += vec3( .020, .011, .005 );
          gl_FragColor = vec4( c, .30 + .6 * f );
        }`,
    })
  }
  async load(loader) {
    const g = await loader.loadAsync('./ship/hull.glb')
    g.scene.updateMatrixWorld(true)
    const list = []
    g.scene.traverse((o) => o.isMesh && list.push(o))
    for (const o of list) {
      let q = o; while (q && !q.name.startsWith('hull')) q = q.parent
      const part = (q?.name ?? '').replace(/^hull_/, '').replace(/[._]?\d+$/, '') || 'body', mn = o.material.name
      const geo = o.geometry
      if (geo.attributes.color) { geo.setAttribute('aLight', geo.attributes.color); geo.deleteAttribute('color') }
      if (mn === 'screen') geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(geo.attributes.position.count * 3).fill(1), 3))
      const mesh = new THREE.Mesh(geo, this.material(mn))
      mesh.matrixAutoUpdate = false; mesh.matrix.copy(o.matrixWorld)
      if (mn === 'hullglass') mesh.renderOrder = 30
      if (mn === 'decal') mesh.renderOrder = 2
      const n = (this.nodes[part] ??= new THREE.Group())
      if (!n.parent) this.group.add(n)
      n.add(mesh)
    }
    this.plumes(); this.lamps()
    return this
  }
  plumes() {
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime: shared.uTime }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec3 vN, vV; varying float vT; void main() { vT = uv.y; vec4 w = modelViewMatrix * vec4( position, 1. ); vV = - w.xyz; vN = normalMatrix * normal; gl_Position = projectionMatrix * w; }',
      fragmentShader: `varying vec3 vN, vV; varying float vT; uniform float uTime;
        void main() {
          float d = abs( dot( normalize( vN ), normalize( vV ) ) ), t = 1. - vT;
          float a = pow( d, 2.2 ) * exp( - t * 4.2 ) * ( 1. - smoothstep( .75, 1., t ) );
          a *= .93 + .07 * sin( t * 42. - uTime * 17. );
          gl_FragColor = vec4( mix( vec3( .02, .62, .74 ), vec3( .55, 1.5, 1.6 ), exp( - t * 9. ) * d ) * a * 1.5, 1. ); }`,
    })
    const n = (this.nodes.plume = new THREE.Group()); this.group.add(n)
    const add = (x, z, y, r, len) => {
      for (const [k, l] of [[1, 1], [0.55, 0.72]]) {
        const g = new THREE.CylinderGeometry(r * k, r * k * 0.30, len * l, 40, 24, true); g.translate(0, -len * l / 2, 0); g.rotateX(-Math.PI / 2)
        const m = new THREE.Mesh(g, mat); m.position.set(x, z, -y); m.renderOrder = 28; n.add(m)
      }
    }
    for (const s of [1, -1]) { add(11.6 * s, 3.4, -99.6, 2.35, 30); add(3.9 * s, 1.45, -97.3, 0.66, 7) }
  }
  lamps() {
    const c = document.createElement('canvas'); c.width = c.height = 128
    const k = c.getContext('2d'), g = k.createRadialGradient(64, 64, 0, 64, 64, 64)
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.12, 'rgba(255,255,255,.35)'); g.addColorStop(0.4, 'rgba(255,255,255,.07)'); g.addColorStop(1, 'rgba(255,255,255,0)')
    k.fillStyle = g; k.fillRect(0, 0, 128, 128)
    const t = new THREE.CanvasTexture(c)
    const glow = (x, y, z, col, s, node) => {
      const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, color: new THREE.Color().setRGB(...col), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }))
      m.position.set(x, z, -y); m.scale.setScalar(s); m.renderOrder = 29; m.layers.set(1); this.nodes[node].add(m)   // layer 1: no dot in the floor mirrors
    }
    for (const s of [1, -1]) { glow(59.2 * s, -104.9, 17.75, [0.05, 1.6, 0.5], 4.4, 'wing'); glow(11.6 * s, -103.4, 3.4, [0.03, 0.34, 0.4], 11, 'plume') }
    glow(0, -97.9, 33.7, [0.05, 1.6, 0.5], 4, 'body')
  }
  /** Sky reflections and the shadow map; both are still, so once is enough. */
  prepare(scene, pmrem) {
    const r = this.renderer, hidden = []
    for (const o of scene.children) if (o !== this.sky.mesh && o.visible) { o.visible = false; hidden.push(o) }
    // the metal needs something to mirror: a warm haze around the sun and a faint one overhead
    const soft = new THREE.Mesh(new THREE.SphereGeometry(200, 32, 24), new THREE.ShaderMaterial({
      side: THREE.BackSide, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, uniforms: { s: this.u.uSunDir },
      vertexShader: 'varying vec3 d; void main() { d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1. ); }',
      fragmentShader: 'varying vec3 d; uniform vec3 s; void main() { vec3 n = normalize( d ); float q = max( dot( n, s ), 0. ); gl_FragColor = vec4( vec3( 1., .70, .42 ) * ( .9 * pow( q, 3. ) + 2.5 * pow( q, 24. ) ) + vec3( .30, .27, .22 ) * smoothstep( -.1, .9, n.y ) + vec3( .10, .17, .26 ) * smoothstep( .1, -.5, n.y ), 1. ); }' }))
    soft.renderOrder = 99; scene.add(soft)
    this.sky.out(true, this.u.uSunDir.value)
    const cam = new THREE.CubeCamera(0.1, 500, this.cube); cam.update(r, scene)
    this.sky.out(false); scene.remove(soft)
    this.env = pmrem.fromCubemap(this.cube.texture)
    for (const m of this.room.lit) m.envMap = this.env.texture
    for (const o of hidden) o.visible = true
    // sun
    const S = this.u.uSunDir.value, mid = new THREE.Vector3(0, 8, 46), C = new THREE.OrthographicCamera(-66, 66, 66, -66, 1, 260)
    C.position.copy(mid).addScaledVector(S, 130); C.up.set(0, 0, -1); C.lookAt(mid); C.updateMatrixWorld()
    const S2 = new THREE.Scene(), old = this.group.parent, at = this.group.position.clone(), vis = this.group.visible
    S2.add(this.group); this.group.position.set(0, 0, 0); this.group.visible = true
    const off = []
    this.group.traverse((o) => { if (o.visible && (o.isSprite || (o.isMesh && (o.material.transparent || o.material.isMeshBasicMaterial)))) { o.visible = false; off.push(o) } })
    const nv = this.nodes.cover?.visible; if (this.nodes.cover) this.nodes.cover.visible = false
    S2.overrideMaterial = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, colorWrite: false })
    const t = r.getRenderTarget()
    r.setRenderTarget(this.rt); r.clear(); r.render(S2, C); r.setRenderTarget(t)
    for (const o of off) o.visible = true
    if (this.nodes.cover) this.nodes.cover.visible = nv
    old?.add(this.group); this.group.position.copy(at); this.group.visible = vis
    this.u.uSunMat.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(C.projectionMatrix).multiply(C.matrixWorldInverse)
  }
  /** which parts show, and where the hull stands relative to the room the captain is in */
  show(parts, at = [0, 0, 0]) {
    this.group.visible = !!parts
    if (!parts) return
    this.at.set(at[0], at[2], -at[1]); this.group.position.copy(this.at)
    for (const k in this.nodes) this.nodes[k].visible = parts === 'all' ? k !== 'cover' : parts.includes(k)
  }
}

/** Free camera around the ship: drag to turn, wheel or pinch for the distance. */
export class Orbit {
  constructor(dom) {
    this.on = false; this.yaw = 0.62; this.pitch = 0.27; this.dist = 1; this.vy = this.vp = 0; this.idle = 99; this.to = 1; this.t = 0
    const pts = new Map(); let gap = 0
    dom.addEventListener('pointerdown', (e) => { if (!this.on) return; pts.set(e.pointerId, [e.clientX, e.clientY]); dom.setPointerCapture?.(e.pointerId); gap = 0; this.idle = 0 })
    addEventListener('pointermove', (e) => {
      const p = this.on && pts.get(e.pointerId); if (!p) return
      const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; this.idle = 0
      if (pts.size === 2) {
        const [a, b] = [...pts.values()], g = Math.hypot(a[0] - b[0], a[1] - b[1])
        if (gap) this.zoom(gap / g); gap = g
      } else { this.vy = -dx * 0.0042; this.vp = dy * 0.0036; this.yaw += this.vy; this.pitch += this.vp }
    })
    const up = (e) => { pts.delete(e.pointerId); gap = 0 }
    addEventListener('pointerup', up); addEventListener('pointercancel', up)
    dom.addEventListener('wheel', (e) => { if (!this.on) return; e.preventDefault(); this.zoom(Math.exp(e.deltaY * 0.0012)); this.idle = 0 }, { passive: false })
    this.held = () => pts.size > 0
  }
  zoom(k) { this.to = Math.max(0.42, Math.min(2.1, this.to * k)) }
  key(dt, keys) {
    const a = (k, l) => (keys.has(k) || keys.has(l) ? 1 : 0), x = a('KeyD', 'ArrowRight') - a('KeyA', 'ArrowLeft'), y = a('KeyW', 'ArrowUp') - a('KeyS', 'ArrowDown')
    if (x || y) { this.idle = 0; this.yaw += x * dt * 0.9; this.zoom(1 - y * dt * 0.9) }
  }
  update(dt, cam, keys) {
    this.key(dt, keys)
    this.idle += dt; this.t += dt
    if (!this.held()) { this.yaw += this.vy; this.pitch += this.vp; const f = Math.exp(-dt * 4.5); this.vy *= f; this.vp *= f }
    this.yaw += dt * 0.05 * Math.min(1, Math.max(0, this.idle - 2.5) / 2)
    this.pitch = Math.max(-0.55, Math.min(1.35, this.pitch))
    this.dist += (this.to - this.dist) * (1 - Math.exp(-dt * 6))
    const wide = Math.max(1, 1.75 / cam.aspect), d = 118 * this.dist * wide * (1 + 0.5 * Math.exp(-this.t * 1.7))
    const c = Math.cos(this.pitch), near = Math.max(0, 1 - this.dist)
    cam.position.set(Math.sin(this.yaw) * c * d, 5 + Math.sin(this.pitch) * d, 46 - 16 * near - Math.cos(this.yaw) * c * d)
    cam.up.set(0, 1, 0); cam.lookAt(0, 5, 46 - 16 * near)
  }
}
