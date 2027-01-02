// Material table and the shader patches that give the ship its look:
// baked light, box-projected room reflections, planar floor reflections.
import * as THREE from 'three'

export const LM_RANGE = 8
const tl = new THREE.TextureLoader()
const tex = (f, rep = 1, srgb = false) => {
  const t = tl.load(`./tex/${f}`)
  t.wrapS = t.wrapT = THREE.RepeatWrapping
  t.repeat.setScalar(rep)
  t.anisotropy = 8
  if (srgb) t.colorSpace = THREE.SRGBColorSpace
  return t
}

const T = {}
export function loadTextures() {
  T.stone = tex('stone.webp', 1 / 2.6); T.stoneR = tex('stone_r.webp', 1 / 2.6)
  T.deck = tex('deck.webp', 1 / 2.4); T.deckR = tex('deck_r.webp', 1 / 2.4)
  T.marble = tex('marble.webp', 1 / 2.2)
  T.brR = tex('brushed_r.webp', 1 / 1.6); T.brN = tex('brushed_n.webp', 1 / 1.6)
  T.peR = tex('pearl_r.webp', 1 / 1.6)
  T.leN = tex('leather_n.webp', 1 / 0.16)
  T.weN = tex('weave_n.webp', 1 / 0.045); T.caN = tex('weave_n.webp', 1 / 0.35)
  T.wood = tex('wood.webp', 1 / 1.1)
}

// colour (linear), metalness, roughness, extras. The roughness maps are centred on .5.
const table = () => ({
  ivory: { c: [0.72, 0.71, 0.69], m: 0.72, r: 0.38 },
  pearl: { c: [0.74, 0.71, 0.66], m: 0.0, r: 0.20, coat: 0.6, rm: T.peR },
  champagne: { c: [0.56, 0.56, 0.555], m: 1, r: 0.21, rm: T.brR, nm: T.brN, ns: 0.10 },
  steel: { c: [0.44, 0.50, 0.585], m: 1, r: 0.24, rm: T.brR, nm: T.brN, ns: 0.12 },
  darkmetal: { c: [0.15, 0.16, 0.17], m: 1, r: 0.36, rm: T.brR, nm: T.brN, ns: 0.12 },
  bronze: { c: [0.25, 0.262, 0.275], m: 1, r: 0.27, rm: T.brR, nm: T.brN, ns: 0.14 },
  gold: { c: [0.92, 0.65, 0.31], m: 1, r: 0.22, rm: T.brR },
  brass: { c: [0.56, 0.40, 0.205], m: 1, r: 0.30, rm: T.brR, nm: T.brN, ns: 0.20 },
  stone: { c: [0.40, 0.39, 0.385], m: 0, r: 0.12, map: T.stone, rm: T.stoneR, planar: 1 },
  deck: { c: [0.44, 0.42, 0.40], m: 0, r: 0.14, map: T.deck, rm: T.deckR, planar: 1 },
  marble: { c: [0.88, 0.77, 0.65], m: 0, r: 0.22, map: T.marble, rm: T.stoneR, planar: 1 },
  grate: { c: [0.17, 0.175, 0.18], m: 1, r: 0.46, rm: T.brR, nm: T.brN, ns: 0.6 },
  leather: { c: [0.70, 0.625, 0.515], m: 0, r: 0.36, nm: T.leN, ns: 0.34 },
  leatherdark: { c: [0.080, 0.066, 0.056], m: 0, r: 0.42, nm: T.leN, ns: 0.12 },
  uniform: { c: [1.5, 0.82, 1.35], m: 0, r: 0.84, nm: T.weN, ns: 0.55, vc: 1 },
  carpet: { c: [0.13, 0.175, 0.135], m: 0, r: 0.95, nm: T.caN, ns: 0.9 },
  fabric: { c: [1.15, 1.1, 1.0], m: 0, r: 0.95, nm: T.caN, ns: 0.8, vc: 1 },
  wax: { c: [0.80, 0.62, 0.42], m: 0, r: 0.5, e: [0.30, 0.13, 0.035] },
  flame: { e: [1, 0.62, 0.24], s: 14 },
  blackglass: { c: [0.012, 0.013, 0.015], m: 0, r: 0.05 },
  liner: { c: [0.10, 0.092, 0.085], m: 0, r: 0.6, fs: 1, env: 0.3 },
  cockglass: { c: [0.006, 0.008, 0.010], m: 0, r: 0.10, op: 0.62 },
  counter: { c: [0.030, 0.030, 0.033], m: 0, r: 0.07, map: T.stone, env: 0.42 },
  wood: { c: [0.20, 0.090, 0.046], m: 0, r: 0.36, map: T.wood, coat: 0.35 },
  tint: { e: [0, 0, 0], s: 1 },
  clear: { e: [0.16, 0.14, 0.12], s: 1 },
  rubber: { c: [0.03, 0.03, 0.03], m: 0, r: 0.7 },
  boot: { c: [1, 1, 1], m: 0, r: 0.22, vc: 1 },
  skin: { c: [0.88, 1.0, 1.3], m: 0, r: 0.5, vc: 1 },
  paint: { c: [0.8, 0.8, 0.8], m: 0, r: 0.55, vc: 1 },
  gloss: { c: [0.8, 0.8, 0.8], m: 0, r: 0.16, vc: 1 },
  hullgreen: { c: [0.035, 0.135, 0.085], m: 0, r: 0.18, coat: 0.6 },
  leaf: { c: [0.34, 0.80, 0.13], m: 0, r: 0.42, ds: 1, e: [0.020, 0.056, 0.007] },
  marking: { c: [0.80, 0.50, 0.12], m: 0, r: 0.35 },
  glow: { e: [1, 0.66, 0.33], s: 6, strip: 1 },
  glowsoft: { e: [1, 0.64, 0.31], s: 1.9, strip: 1 },
  spot: { e: [1, 0.70, 0.40], s: 17 },
  shade: { e: [1, 0.62, 0.28], s: 4 },
  cyan: { e: [0.08, 0.85, 0.80], s: 2.6 },
  red: { e: [1, 0.012, 0.010], s: 1.5 },
  glowamber: { e: [1, 0.42, 0.07], s: 5 },
  blueglow: { e: [0.1, 0.38, 1], s: 6 },
})

export const shared = {
  uTime: { value: 0 },
  uRefl: { value: null }, uRefl2: { value: null },
  uReflMat: { value: new THREE.Matrix4() },
  uReflY: { value: 0 },
  uReflOn: { value: 1 },
  uMood: { value: new THREE.Vector4(0.95, 0.36, 0.30, 0) },   // evening light: brightness, how fast it falls off into shadow, how golden
  uNear: { value: 0 },                          // lifts light strips off their frames in the mirror, whose depth is coarse
}

const ENV_FN = /* glsl */`
uniform vec4 uMood; uniform float uCut; uniform vec3 uBoxMin; uniform vec3 uBoxMax; uniform vec3 uProbe; uniform float uSlide;
varying vec3 vWPos; float gNear = 1.;
float wearHash( vec3 p ) { p = fract( p * .3183 + .1 ); p *= 17.; return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) ); }
float wearNoise( vec3 x ) {
  vec3 i = floor( x ), f = fract( x ); f = f * f * ( 3. - 2. * f );
  return mix( mix( mix( wearHash( i ), wearHash( i + vec3( 1, 0, 0 ) ), f.x ), mix( wearHash( i + vec3( 0, 1, 0 ) ), wearHash( i + vec3( 1, 1, 0 ) ), f.x ), f.y ),
              mix( mix( wearHash( i + vec3( 0, 0, 1 ) ), wearHash( i + vec3( 1, 0, 1 ) ), f.x ), mix( wearHash( i + vec3( 0, 1, 1 ) ), wearHash( i + vec3( 1, 1, 1 ) ), f.x ), f.y ), f.z );
}
vec3 boxProject( vec3 d ) {
  vec3 mn = uBoxMin, mx = uBoxMax, pr = uProbe;
  if ( uSlide > .5 ) { mn.z += vWPos.z - pr.z; mx.z += vWPos.z - pr.z; pr.z = vWPos.z; }
  d += vec3( 1e-5 );
  vec3 a = ( mx - vWPos ) / d, b = ( mn - vWPos ) / d;
  vec3 f = max( a, b );
  float far = min( min( f.x, f.y ), f.z );
  if ( far <= 0. ) return normalize( d * 1.6 + vec3( 0., vWPos.y - 1.5, 0. ) );            // a door leaf seen from the neighbouring room
  float t = max( far, .05 );
  gNear = t / max( length( vWPos + d * t - pr ), .1 );
  return normalize( mix( d, vWPos + d * t - pr, step( .0001, t ) ) );
}`

const LIGHT = /* glsl */`
#ifdef USE_LIGHTMAP
  vec3 lm = texture2D( lightMap, vLightMapUv ).rgb;
  {   // deband: average jittered neighbours where they differ by no more than the 8-bit steps
    vec2 ts = 1. / vec2( textureSize( lightMap, 0 ) );
    float ja = 6.2832 * fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( .06711056, .00583715 ) ) ) );
    vec3 acc = lm; float ws = 1., l0 = sqrt( dot( lm, vec3( .333 ) ) );
    for ( int i = 0; i < 6; i ++ ) {
      float a = ja + float( i ) * 1.0472, r = 2.5 + 5.5 * fract( ja * .7 + float( i ) * .618 );
      vec3 q = texture2D( lightMap, vLightMapUv + vec2( cos( a ), sin( a ) ) * r * ts ).rgb;
      float w = 1. - smoothstep( .05, .11, abs( sqrt( dot( q, vec3( .333 ) ) ) - l0 ) / max( l0, .02 ) );
      acc += q * w; ws += w;
    }
    lm = acc / ws * ${LM_RANGE.toFixed(1)};
    float ll = dot( lm, vec3( .3, .59, .11 ) );
    lm *= uMood.x * clamp( pow( ll / .8 + 1e-4, uMood.y ), .22, 1.5 );
    lm *= mix( vec3( 1. ), mix( vec3( 1.10, .96, .66 ), vec3( 1.04, .98, .84 ), smoothstep( .2, 1.6, ll ) ), uMood.z );
  }
  irradiance += lm * PI;
#endif
#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_PMREM )
  vec3 envIrr = getIBLIrradiance( geometryNormal );
  #ifndef USE_LIGHTMAP
    irradiance += envIrr;
  #endif
  // a wall far nearer than the probe comes with the wrong parallax: blur it instead of ghosting
  boxProject( normalize( transformDirectionByInverseViewMatrix( reflect( - geometryViewDir, geometryNormal ), viewMatrix ) ) );
  vec3 ibl = getIBLRadiance( geometryViewDir, geometryNormal, max( material.roughness, mix( .62, 0., smoothstep( .10, .75, gNear ) ) ) );
  float occ = 1.;
  #ifdef USE_LIGHTMAP
    // rescale the room probe by how much light really arrives here
    occ = clamp( dot( lm, vec3( .3, .5, .2 ) ) / max( dot( envIrr, vec3( .3, .5, .2 ) ) / PI, .02 ), 0., 1.25 );
    occ = mix( 1., occ, .25 + .65 * smoothstep( .05, .5, roughness ) );
  #endif
  ibl *= occ;
  #ifdef PLANAR
    vec4 rp = uReflMat * vec4( vWPos, 1. );
    vec2 ruv = rp.xy / rp.w;
    float rr = mix( roughness, material.roughness, .4 );
    // both copies are blurred beforehand, so nothing here can shimmer while the captain moves
    vec3 plan = mix( texture2D( uRefl, ruv ).rgb, texture2D( uRefl2, ruv ).rgb, smoothstep( .07, .26, rr ) );
    float on = uReflOn * ( 1. - smoothstep( .03, .07, abs( vWPos.y - uReflY ) ) );
    ibl = mix( ibl, plan, on );
  #endif
  radiance += ibl;
  #ifdef USE_CLEARCOAT
    clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness ) * mix( 1., occ, .5 );
  #endif
#endif`

export function patch(mat, room, { planar = false, before } = {}) {
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, room.env, { uTime: shared.uTime, uMood: shared.uMood })
    if (planar) Object.assign(s.uniforms, { uRefl: shared.uRefl, uRefl2: shared.uRefl2, uReflMat: shared.uReflMat, uReflY: shared.uReflY, uReflOn: shared.uReflOn })
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWPos; uniform vec3 uShift;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvWPos = ( modelMatrix * vec4( transformed, 1. ) ).xyz - uShift;')
    const env = THREE.ShaderChunk.envmap_physical_pars_fragment.replace(
      'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );',
      'reflectVec = boxProject( transformDirectionByInverseViewMatrix( reflectVec, viewMatrix ) );')
    s.fragmentShader = (planar ? '#define PLANAR\nuniform sampler2D uRefl, uRefl2; uniform mat4 uReflMat; uniform float uReflY; uniform float uReflOn;\n' : '')
      + s.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uTime;\n' + ENV_FN)
        .replace('#include <envmap_physical_pars_fragment>', env)
        // from outside the bridge is seen through the hull's own window: its bow wall and ceiling step aside
        .replace('#include <map_fragment>', 'if ( uCut > .5 && ( vWPos.y > 3.9 || ( length( vWPos.xz ) > 5.5 && vWPos.z < 4. ) ) ) discard;\n#include <map_fragment>')
        .replace('#include <roughnessmap_fragment>', `float roughnessFactor = roughness;
          #ifdef USE_ROUGHNESSMAP
            roughnessFactor *= 2. * texture2D( roughnessMap, vRoughnessMapUv ).g;
          #endif
          // years of use: soft clouds of handling and polish in the surface
          float wear = wearNoise( vWPos * 1.7 ) * .6 + wearNoise( vWPos * 5.3 + 7. ) * .4 - .5;
          diffuseColor.rgb *= 1. + .18 * wear;
          roughnessFactor *= 1. + .28 * wear;
          // tight bevels: widen the lobe by the normal's change inside the pixel
          vec3 nx = dFdx( vNormal ), ny = dFdy( vNormal );
          roughnessFactor = sqrt( sqrt( pow( roughnessFactor, 4. ) + min( .18, .35 * ( dot( nx, nx ) + dot( ny, ny ) ) ) ) );`)
        .replace('#include <lights_fragment_maps>', LIGHT)
    before?.(s)
  }
  mat.customProgramCacheKey = () => `ship${planar ? 'P' : ''}${before ? before.key : ''}`
  return mat
}

// Light strips: a white-hot centre line in an amber diffuser.
const stripLook = (m) => {
  m.onBeforeCompile = (s) => {
    s.uniforms.uNear = shared.uNear
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uNear; varying float vX; varying float vFar;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvX = uv.y;')
      // same spot on screen, slightly nearer: far strips no longer fight with their frames
      .replace('#include <project_vertex>', '#include <project_vertex>\ngl_Position = projectionMatrix * vec4( mvPosition.xyz * ( .9993 - uNear - .0030 * smoothstep( 4., 18., - mvPosition.z ) ), 1. );\nvFar = - mvPosition.z;')
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vX; varying float vFar;')
      .replace('#include <color_fragment>', `
        float x = abs( vX ), w = fwidth( vX );
        float core = exp( - pow( x / .52, 3. ) );
        vec3 prof = mix( vec3( .70, .31, .06 ), vec3( 1.42, 1.29, 1.02 ), core );
        diffuseColor.rgb *= mix( prof, vec3( 1.02, .82, .60 ), smoothstep( .7, 2.5, w ) );
        diffuseColor.rgb *= mix( 1., .4, smoothstep( .8, 3., w ) );       // thinner than a pixel: calm it down
        diffuseColor.rgb *= mix( 1., .30, smoothstep( 9., 32., vFar ) );`)
  }
}

// Walkway grating: punched slots with a lit edge, fading to their average in the distance.
const grateLook = (s) => {
  s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
    vec2 gp = vWPos.xz * vec2( 26., 13. ); gp.y += .5 * mod( floor( gp.x ), 2. );
    vec2 gq = abs( fract( gp ) - .5 ); vec2 gw = fwidth( vWPos.xz * vec2( 26., 13. ) );
    float gd = max( gq.x - .27, gq.y - .36 ), ga = max( gw.x, gw.y );
    float slot = 1. - smoothstep( - ga * .7, ga * .7, gd );
    slot = mix( slot, .39, smoothstep( .35, .9, ga ) );
    diffuseColor.rgb *= mix( 2.3, .10, slot );`)
}
grateLook.key = 'grate'

const cache = new Map()
let defs
export function material(name, room, lightMap) {
  defs ??= table()
  const key = room.name + '/' + name
  if (cache.has(key)) return cache.get(key)
  const d = defs[name]
  let m
  if (!d) { console.warn('no material', name); m = new THREE.MeshBasicMaterial({ color: 0xff00ff }) }
  else if (d.s) {
    m = new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB(...d.e.map((v) => v * d.s)) })
    if (d.strip) stripLook(m)
    if (name === 'clear') { m.transparent = true; m.opacity = 0.22; m.depthWrite = false }
    if (name === 'tint') { m.transparent = true; m.opacity = 0.78; m.depthWrite = false }
  } else {
    const o = {
      color: new THREE.Color().setRGB(...d.c), metalness: d.m, roughness: d.r, vertexColors: true,
      side: THREE.DoubleSide, lightMap: lightMap ?? null, envMapIntensity: d.env ?? 1,
    }
    if (d.map) o.map = d.map
    if (d.fs) o.side = THREE.FrontSide
    if (d.op) { o.transparent = true; o.opacity = d.op; o.depthWrite = false }
    if (d.rm) o.roughnessMap = d.rm
    if (d.nm) { o.normalMap = d.nm; o.normalScale = new THREE.Vector2(d.ns, d.ns) }
    if (d.e) o.emissive = new THREE.Color().setRGB(...d.e)
    if (d.coat) { o.clearcoat = d.coat; o.clearcoatRoughness = 0.16; m = new THREE.MeshPhysicalMaterial(o) }
    else m = new THREE.MeshStandardMaterial(o)
    patch(m, room, { planar: !!d.planar, before: name === 'grate' ? grateLook : undefined })
    room.lit.push(m)
  }
  m.name = name
  cache.set(key, m)
  return m
}
