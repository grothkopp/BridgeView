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
  T.brR = tex('brushed_r.webp', 1 / 0.8); T.brN = tex('brushed_n.webp', 1 / 0.8)
  T.peR = tex('pearl_r.webp', 1 / 1.6)
  T.leN = tex('leather_n.webp', 1 / 0.16)
  T.weN = tex('weave_n.webp', 1 / 0.045); T.caN = tex('weave_n.webp', 1 / 0.35)
  T.wood = tex('wood.webp', 1 / 1.1)
}

// colour (linear), metalness, roughness, extras. The roughness maps are centred on .5.
const WARM = [1.0, 0.66, 0.35]
const table = () => ({
  ivory: { c: [0.60, 0.54, 0.475], m: 0.68, r: 0.30, rm: T.peR },
  pearl: { c: [0.74, 0.71, 0.66], m: 0.0, r: 0.20, coat: 0.6, rm: T.peR },
  champagne: { c: [0.73, 0.635, 0.52], m: 1, r: 0.24, rm: T.brR, nm: T.brN, ns: 0.35 },
  steel: { c: [0.55, 0.52, 0.49], m: 1, r: 0.33, rm: T.brR, nm: T.brN, ns: 0.4 },
  darkmetal: { c: [0.25, 0.225, 0.205], m: 1, r: 0.36, rm: T.brR, nm: T.brN, ns: 0.4 },
  gold: { c: [0.92, 0.65, 0.31], m: 1, r: 0.22, rm: T.brR },
  stone: { c: [0.235, 0.222, 0.215], m: 0, r: 0.15, map: T.stone, rm: T.stoneR, planar: 1 },
  deck: { c: [0.22, 0.205, 0.19], m: 0, r: 0.17, map: T.deck, rm: T.deckR, planar: 1 },
  marble: { c: [0.88, 0.77, 0.65], m: 0, r: 0.22, map: T.marble, rm: T.stoneR, planar: 1 },
  grate: { c: [0.20, 0.175, 0.15], m: 1, r: 0.46, rm: T.brR, nm: T.brN, ns: 0.6 },
  leather: { c: [0.66, 0.585, 0.47], m: 0, r: 0.40, nm: T.leN, ns: 0.10 },
  leatherdark: { c: [0.035, 0.032, 0.03], m: 0, r: 0.38, nm: T.leN, ns: 0.12 },
  uniform: { c: [1.5, 0.82, 1.35], m: 0, r: 0.84, nm: T.weN, ns: 0.55, vc: 1 },
  carpet: { c: [0.055, 0.075, 0.06], m: 0, r: 0.95, nm: T.caN, ns: 0.9 },
  blackglass: { c: [0.012, 0.013, 0.015], m: 0, r: 0.05 },
  counter: { c: [0.045, 0.042, 0.042], m: 0, r: 0.10 },
  wood: { c: [0.21, 0.108, 0.062], m: 0, r: 0.30, map: T.wood, coat: 0.5 },
  rubber: { c: [0.03, 0.03, 0.03], m: 0, r: 0.7 },
  boot: { c: [1, 1, 1], m: 0, r: 0.22, vc: 1 },
  skin: { c: [0.88, 1.0, 1.3], m: 0, r: 0.5, vc: 1 },
  paint: { c: [0.8, 0.8, 0.8], m: 0, r: 0.55, vc: 1 },
  gloss: { c: [0.8, 0.8, 0.8], m: 0, r: 0.16, vc: 1 },
  hullgreen: { c: [0.022, 0.07, 0.045], m: 0, r: 0.18, coat: 0.6 },
  leaf: { c: [0.22, 0.52, 0.08], m: 0, r: 0.42, ds: 1, e: [0.012, 0.034, 0.004] },
  marking: { c: [0.62, 0.45, 0.20], m: 0, r: 0.4 },
  glow: { e: [1, 0.47, 0.155], s: 2.0, k: 5.7 },
  glowsoft: { e: [1, 0.47, 0.13], s: 1.9, k: 2 },
  spot: { e: [1, 0.74, 0.45], s: 20 },
  shade: { e: [1, 0.55, 0.19], s: 3.0 },
  cyan: { e: [0.10, 0.85, 0.80], s: 5 },
  red: { e: [1, 0.05, 0.03], s: 6 },
  glowamber: { e: [1, 0.42, 0.07], s: 5 },
  blueglow: { e: [0.1, 0.38, 1], s: 6 },
})

export const shared = {
  uTime: { value: 0 },
  uRefl: { value: null },
  uReflMat: { value: new THREE.Matrix4() },
  uReflY: { value: 0 },
  uReflOn: { value: 1 },
}

const ENV_FN = /* glsl */`
uniform vec3 uBoxMin; uniform vec3 uBoxMax; uniform vec3 uProbe; uniform float uSlide;
varying vec3 vWPos;
vec3 boxProject( vec3 d ) {
  vec3 mn = uBoxMin, mx = uBoxMax, pr = uProbe;
  if ( uSlide > .5 ) { mn.z += vWPos.z - pr.z; mx.z += vWPos.z - pr.z; pr.z = vWPos.z; }
  d += vec3( 1e-5 );
  vec3 a = ( mx - vWPos ) / d, b = ( mn - vWPos ) / d;
  vec3 f = max( a, b );
  float t = max( min( min( f.x, f.y ), f.z ), .05 );
  return normalize( mix( d, vWPos + d * t - pr, step( .0001, t ) ) );
}`

const LIGHT = /* glsl */`
#ifdef USE_LIGHTMAP
  vec3 lm = texture2D( lightMap, vLightMapUv ).rgb * ${LM_RANGE.toFixed(1)};
  lm = max( mix( vec3( dot( lm, vec3( .3, .5, .2 ) ) ), lm, WARMTH ), 0. );
  // pools of light instead of an even wash
  lm *= pow( clamp( dot( lm, vec3( .3, .5, .2 ) ) / .55, .02, 1.5 ), .38 );
  // roll off right beside the light strips, where the bake is brighter than the strip looks
  float lmL = max( max( lm.r, lm.g ), max( lm.b, .001 ) );
  lm *= min( 1., ( 1.3 + .10 * ( lmL - 1.3 ) ) / lmL );
  irradiance += lm * PI * vec3( 1.05, .965, .985 );
#endif
#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_PMREM )
  vec3 envIrr = getIBLIrradiance( geometryNormal );
  #ifndef USE_LIGHTMAP
    irradiance += mix( vec3( dot( envIrr, vec3( .3, .5, .2 ) ) ), envIrr, WARMTH - .1 );
  #endif
  vec3 ibl = getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );
  float occ = 1.;
  #ifdef USE_LIGHTMAP
    // rescale the room probe by how much light really arrives here
    occ = clamp( dot( lm, vec3( .3, .5, .2 ) ) / max( dot( envIrr, vec3( .3, .5, .2 ) ) / PI, .02 ), 0., 1.25 );
    occ = mix( 1., occ, .25 + .65 * smoothstep( .05, .5, material.roughness ) );
  #endif
  ibl *= occ;
  #ifdef PLANAR
    vec4 rp = uReflMat * vec4( vWPos, 1. );
    vec2 ruv = rp.xy / rp.w;
    float rr = material.roughness;
    float lod = clamp( 1.0 + rr * 9., 0., 6. );
    vec3 acc = vec3( 0. ); float ws = 0.;
    float jit = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( .06711056, .00583715 ) ) ) ) - .5;
    for ( int i = -4; i <= 4; i ++ ) {
      float k = ( float( i ) + jit ) / 4.;
      float w = exp( - 2.2 * k * k );
      acc += min( textureLod( uRefl, ruv + vec2( 0., k * rr * .20 ), lod ).rgb, vec3( 14. ) ) * w; ws += w;
    }
    vec3 plan = acc / ws;
    float on = uReflOn * ( 1. - smoothstep( .03, .07, abs( vWPos.y - uReflY ) ) );
    ibl = mix( ibl, plan, on );
  #endif
  radiance += mix( vec3( dot( ibl, vec3( .3, .5, .2 ) ) ), ibl, REFL_WARMTH ) * vec3( 1.04, .97, .99 );
  #ifdef USE_CLEARCOAT
    clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness ) * mix( 1., occ, .5 );
  #endif
#endif`

export function patch(mat, room, { planar = false, before } = {}) {
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, room.env, { uTime: shared.uTime })
    if (planar) Object.assign(s.uniforms, { uRefl: shared.uRefl, uReflMat: shared.uReflMat, uReflY: shared.uReflY, uReflOn: shared.uReflOn })
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWPos;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvWPos = ( modelMatrix * vec4( transformed, 1. ) ).xyz;')
    const env = THREE.ShaderChunk.envmap_physical_pars_fragment.replace(
      'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );',
      'reflectVec = boxProject( transformDirectionByInverseViewMatrix( reflectVec, viewMatrix ) );')
    s.fragmentShader = (planar ? '#define PLANAR\nuniform sampler2D uRefl; uniform mat4 uReflMat; uniform float uReflY; uniform float uReflOn;\n' : '')
      + s.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uTime;\n#ifdef PLANAR\n#define WARMTH .42\n#define REFL_WARMTH .95\n#else\n#define WARMTH .62\n#define REFL_WARMTH .76\n#endif\n' + ENV_FN)
        .replace('#include <envmap_physical_pars_fragment>', env)
        .replace('#include <roughnessmap_fragment>', `float roughnessFactor = roughness;
          #ifdef USE_ROUGHNESSMAP
            roughnessFactor *= 2. * texture2D( roughnessMap, vRoughnessMapUv ).g;
          #endif`)
        .replace('#include <lights_fragment_maps>', LIGHT)
    before?.(s)
  }
  mat.customProgramCacheKey = () => `ship${planar ? 'P' : ''}${before ? before.key : ''}`
  return mat
}

// Light strips: golden to the eye, but at their true strength in every reflection.
const glows = []
export const glowInReflection = (on) => { for (const g of glows) g.m.color.copy(on ? g.b : g.a) }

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
    if (d.k) glows.push({ m, a: m.color.clone(), b: new THREE.Color().setRGB(...WARM.map((v) => v * d.s * d.k)) })
  } else {
    const o = {
      color: new THREE.Color().setRGB(...d.c), metalness: d.m, roughness: d.r, vertexColors: true,
      side: THREE.DoubleSide, lightMap: lightMap ?? null, envMapIntensity: 1,
    }
    if (d.map) o.map = d.map
    if (d.rm) o.roughnessMap = d.rm
    if (d.nm) { o.normalMap = d.nm; o.normalScale = new THREE.Vector2(d.ns, d.ns) }
    if (d.e) o.emissive = new THREE.Color().setRGB(...d.e)
    if (d.coat) { o.clearcoat = d.coat; o.clearcoatRoughness = 0.16; m = new THREE.MeshPhysicalMaterial(o) }
    else m = new THREE.MeshStandardMaterial(o)
    patch(m, room, { planar: !!d.planar })
    room.lit.push(m)
  }
  m.name = name
  cache.set(key, m)
  return m
}
