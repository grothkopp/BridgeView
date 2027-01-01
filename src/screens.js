// Console graphics and the two big display surfaces.
import * as THREE from 'three'
import { patch, shared } from './materials.js'

const CW = 640, CH = 384

// The atlas stores intensities, not colours: R cyan, G amber, B animation phase.
function atlas() {
  const cv = document.createElement('canvas')
  cv.width = CW * 4; cv.height = CH * 4
  const c = cv.getContext('2d')
  c.fillStyle = '#000'; c.fillRect(0, 0, cv.width, cv.height)
  let seed = 7
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const cy = (a, ph = 0) => `rgb(${(a * 255) | 0},0,${(ph * 255) | 0})`
  const am = (a, ph = 0) => `rgb(0,${(a * 255) | 0},${(ph * 255) | 0})`
  const ell = (x, y, rx, ry, rot = 0, a0 = 0, a1 = 7) => { c.beginPath(); c.ellipse(x, y, rx, ry, rot, a0, a1); c.stroke() }
  const line = (...p) => { c.beginPath(); for (let i = 0; i < p.length; i += 2) c.lineTo(p[i], p[i + 1]); c.stroke() }
  const dashRow = (x, y, w, col, h = 7, n = 8) => {
    const s = w / n
    for (let i = 0; i < n; i++) if (rnd() > 0.18) { c.fillStyle = col(0.45 + 0.55 * rnd(), rnd() > 0.7 ? 0.1 + rnd() * 0.85 : 0); c.fillRect(x + i * s, y, s * 0.78, h) }
  }
  const glyphs = (x, y, w, h, col) => {
    for (let j = 0; j * 11 < h; j++) {
      let u = 0
      while (u < w) { const l = 4 + rnd() * 15; if (rnd() > 0.25) { c.fillStyle = col(0.3 + 0.5 * rnd(), rnd() > 0.85 ? rnd() : 0); c.fillRect(x + u, y + j * 11, Math.min(l, w - u), 4) } u += l + 4 }
    }
  }
  const bars = (x, y, w, h, n, col) => {
    for (let i = 0; i < n; i++) { const v = 0.2 + 0.8 * rnd(); c.fillStyle = col(0.55 + 0.45 * rnd(), rnd() > 0.5 ? rnd() : 0); c.fillRect(x + (i * w) / n, y + h * (1 - v), (w / n) * 0.62, h * v) }
  }
  const globe = (x, y, r, tilt = 0.35) => {
    c.save(); c.translate(x, y); c.rotate(tilt)
    const g = c.createRadialGradient(0, 0, 0, 0, 0, r)
    g.addColorStop(0, 'rgba(70,0,0,1)'); g.addColorStop(1, 'rgba(22,0,0,1)')
    c.fillStyle = g; c.beginPath(); c.arc(0, 0, r, 0, 7); c.fill()
    c.lineWidth = 1.6; c.strokeStyle = cy(0.62)
    for (let i = 1; i < 5; i++) ell(0, 0, r * Math.sin((i * Math.PI) / 10), r)
    for (let i = -3; i <= 3; i++) { const h = (i / 4) * r; ell(0, h, Math.sqrt(r * r - h * h), Math.sqrt(r * r - h * h) * 0.16) }
    c.lineWidth = 3.2; c.strokeStyle = cy(1); ell(0, 0, r, r); line(0, -r * 1.35, 0, r * 1.35)
    c.restore()
  }
  const dot = (x, y, r, col) => { c.fillStyle = col; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill() }
  const orbits = (x, y, r, n = 3) => {
    for (let i = 0; i < n; i++) {
      const rx = r * (1.7 + i * 0.62), ry = rx * 0.38, rot = -0.12 + i * 0.09
      c.lineWidth = 1.6; c.strokeStyle = cy(0.42); ell(x, y, rx, ry, rot)
      for (let k = 0; k < 2; k++) { const a = rnd() * 6.28, X = rx * Math.cos(a), Y = ry * Math.sin(a); dot(x + X * Math.cos(rot) - Y * Math.sin(rot), y + X * Math.sin(rot) + Y * Math.cos(rot), 4 + rnd() * 5, cy(0.95, rnd() > 0.5 ? rnd() : 0)) }
    }
  }
  const reticle = (x, y, r, col = cy) => {
    c.strokeStyle = col(0.75); c.lineWidth = 2; ell(x, y, r, r); ell(x, y, r * 0.66, r * 0.66); c.lineWidth = 1.4; ell(x, y, r * 0.3, r * 0.3)
    line(x - r * 1.2, y, x + r * 1.2, y); line(x, y - r * 1.2, x, y + r * 1.2)
    c.lineWidth = 5; c.strokeStyle = am(0.8, 0.4); ell(x, y, r * 0.84, r * 0.84, 0, 0.4, 1.5)
    dot(x, y, 3.5, col(1))
  }
  const curve = (x, y, w, h, col, k = 3) => {
    for (let j = 0; j < k; j++) { c.strokeStyle = col(0.9 - j * 0.25); c.lineWidth = 2.4 - j * 0.5; c.beginPath(); const p = rnd() * 6, f = 2 + rnd() * 5; for (let i = 0; i <= 60; i++) c.lineTo(x + (w * i) / 60, y + h * (0.5 + 0.22 * Math.sin(p + (f * i) / 9) + 0.16 * Math.sin(p * 2 + i / 2.7))); c.stroke() }
  }
  const frame = (x, y, w, h, a = 0.25) => { c.strokeStyle = am(a); c.lineWidth = 1.5; c.strokeRect(x, y, w, h) }
  const head = () => { dashRow(16, 14, 150, am); dashRow(CW - 236, 14, 220, cy, 9, 10); dashRow(16, CH - 22, 200, cy, 8, 10); dashRow(CW - 176, CH - 22, 160, am, 9, 7) }
  const cells = [
    () => { globe(320, 195, 88); orbits(320, 195, 88); glyphs(18, 50, 90, 120, am); bars(520, 280, 100, 70, 8, am); glyphs(545, 60, 78, 90, cy) },
    () => { globe(320, 190, 74, 0.2); orbits(320, 190, 80, 4); frame(18, 46, 96, 150); bars(26, 120, 80, 70, 7, am); glyphs(24, 54, 80, 50, cy); glyphs(530, 230, 90, 110, am) },
    () => { reticle(150, 190, 92); globe(420, 190, 66); orbits(420, 190, 50, 2); glyphs(560, 60, 64, 120, am) },
    () => { globe(200, 190, 92, 0.1); reticle(430, 130, 46); reticle(540, 250, 38); line(290, 190, 600, 190); glyphs(380, 230, 90, 100, am) },
    () => { frame(20, 44, 290, 150, 0.35); curve(24, 50, 282, 138, cy); frame(330, 44, 290, 150, 0.35); bars(340, 60, 270, 126, 18, am); glyphs(20, 214, 180, 120, cy); globe(400, 278, 58); reticle(550, 278, 44) },
    () => { reticle(320, 195, 120); for (let i = 0; i < 9; i++) dot(320 + (rnd() - 0.5) * 190, 195 + (rnd() - 0.5) * 190, 3 + rnd() * 4, rnd() > 0.5 ? am(1, rnd()) : cy(1, rnd())); glyphs(20, 60, 120, 260, cy); glyphs(510, 60, 110, 120, am); bars(510, 220, 110, 110, 9, cy) },
    () => { for (let i = 0; i < 5; i++) { frame(24 + i * 120, 50, 104, 280, 0.3); bars(32 + i * 120, 180, 88, 140, 5, i % 2 ? cy : am); glyphs(32 + i * 120, 62, 86, 100, i % 2 ? am : cy) } },
    () => { curve(20, 50, 420, 130, am, 2); curve(20, 200, 420, 130, cy, 3); frame(20, 50, 420, 130); frame(20, 200, 420, 130); reticle(545, 120, 60); glyphs(470, 215, 150, 120, cy) },
    () => { orbits(320, 195, 70, 5); dot(320, 195, 16, am(1, 0.3)); glyphs(18, 50, 90, 90, cy); glyphs(18, 250, 90, 80, am); bars(530, 60, 90, 80, 8, cy) },
    () => {   // deck plan silhouette
      c.strokeStyle = cy(0.8); c.lineWidth = 3; c.beginPath(); c.ellipse(120, 195, 70, 80, 0, 0, 7); c.stroke()
      c.strokeRect(188, 182, 260, 26); c.strokeRect(448, 120, 140, 150); c.strokeRect(238, 210, 76, 62); ell(272, 138, 42, 42); ell(388, 258, 46, 46); c.strokeRect(372, 140, 40, 40)
      c.fillStyle = am(1, 0.35); dot(120, 195, 8, am(1, 0.35)); glyphs(20, 300, 220, 40, am); glyphs(470, 300, 150, 40, cy); reticle(120, 195, 40)
    },
    () => { globe(140, 190, 78, -0.2); globe(330, 190, 60, 0.5); globe(500, 190, 46, 0.1); line(30, 190, 610, 190); glyphs(560, 60, 60, 80, am); glyphs(20, 310, 120, 30, am) },
    () => { frame(18, 44, 390, 300, 0.35); for (let i = 0; i < 12; i++) { c.strokeStyle = cy(0.22); line(18 + i * 32.5, 44, 18 + i * 32.5, 344); line(18, 44 + i * 27, 408, 44 + i * 27) } curve(18, 70, 390, 240, cy, 3); dot(262, 170, 8, am(1, 0.5)); reticle(262, 170, 24, am); bars(430, 60, 190, 120, 12, am); glyphs(430, 205, 190, 130, cy) },
  ]
  for (let i = 0; i < 16; i++) {
    c.save(); c.beginPath(); c.rect((i % 4) * CW, Math.floor(i / 4) * CH, CW, CH); c.clip(); c.translate((i % 4) * CW, Math.floor(i / 4) * CH)
    if (i < 12) { cells[i](); head() }
    else {      // worktop: fine tick marks, touch fields
      c.lineWidth = 2
      for (let k = 0; k < 3; k++) { const x = 110 + k * 200, y = 200 + (k % 2) * 30; for (let a = 0; a < 40; a++) { c.strokeStyle = (a % 5 ? cy : am)(a % 5 ? 0.35 : 0.6); const q = (a / 40) * 6.283; line(x + 72 * Math.cos(q), y + 72 * Math.sin(q), x + 82 * Math.cos(q), y + 82 * Math.sin(q)) } }
      frame(18, 24, 280, 90, 0.35); frame(330, 24, 290, 90, 0.35); dashRow(30, 40, 250, cy, 9, 12); dashRow(342, 40, 260, am, 9, 12); glyphs(30, 66, 250, 34, cy); glyphs(342, 66, 260, 34, am); dashRow(20, 340, 600, cy, 8, 26)
    }
    c.restore()
  }
  const t = new THREE.CanvasTexture(cv)
  t.flipY = false; t.anisotropy = 8; t.generateMipmaps = true
  return t
}

let ATL
const consoleGlow = (gain) => {
  const f = (s) => {
    s.uniforms.tAtlas = { value: (ATL ??= atlas()) }
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vA;').replace('#include <uv_vertex>', '#include <uv_vertex>\nvA = uv;')
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vA; uniform sampler2D tAtlas;')
      .replace('#include <emissivemap_fragment>', /* glsl */`
        vec3 a = texture2D( tAtlas, vA ).rgb;
        vec2 cl = floor( vA * 4. ); vec2 q = fract( vA * 4. );
        float ph = a.b, act = 1.;
        if ( ph > .06 ) act = .35 + .85 * step( .45, fract( ph * 7.3 + uTime * ( .12 + ph * .55 ) ) );
        float sw = exp( - abs( fract( uTime * .07 + cl.x * .23 + cl.y * .41 ) * 1.3 - .15 - q.x ) * 30. );
        vec3 e = vec3( .05, .92, .86 ) * a.r * act + vec3( 1., .50, .10 ) * a.g * act;
        totalEmissiveRadiance += e * ${gain} * ( 1. + .5 * sw ) + vec3( .0015, .009, .010 ) * ( 1. + 2. * sw );`)
  }
  f.key = 'scr' + gain
  return f
}

export function consoleMaterial(name, room) {
  const m = new THREE.MeshStandardMaterial({ color: new THREE.Color().setRGB(0.006, 0.007, 0.008), roughness: 0.09, metalness: 0, envMapIntensity: 0.4, side: THREE.DoubleSide })
  patch(m, room, { before: consoleGlow(name === 'desk' ? '0.55' : '2.1') })
  room.lit.push(m)
  return m
}

// Aft mission display: orbital chart by default, or any texture handed in later.
export function rearMaterial(room, sky) {
  const uniforms = {
    tEarth: { value: sky.earth }, tClouds: { value: sky.clouds }, uTime: shared.uTime,
    tContent: { value: null }, uContent: { value: 0 }, uAspect: { value: 4.74 / 1.64 },
  }
  const m = new THREE.ShaderMaterial({
    uniforms, side: THREE.DoubleSide,
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1. ); }',
    fragmentShader: /* glsl */`
      varying vec2 vUv; uniform sampler2D tEarth, tClouds, tContent; uniform float uTime, uContent, uAspect;
      float ln( float d, float w ) { float a = fwidth( d ) * 1.1 + 1e-5; return smoothstep( w + a, w - a * .2, abs( d ) ); }
      float ring( vec2 p, vec2 r, float rot, float w ) { float c = cos( rot ), s = sin( rot ); p = mat2( c, -s, s, c ) * p; float k = length( p / r ); float g = length( vec2( dFdx( k ), dFdy( k ) ) ); float px = length( fwidth( p ) ); return smoothstep( 1.6, .4, abs( k - 1. ) / max( g, 1e-5 ) / max( 1., w / max( px, 1e-5 ) ) ); }
      vec2 on( vec2 r, float rot, float a ) { vec2 q = r * vec2( cos( a ), sin( a ) ); float c = cos( rot ), s = sin( rot ); return mat2( c, s, -s, c ) * q; }
      void main() {
        vec2 uv = vUv; vec2 p = ( uv - .5 ) * vec2( uAspect, 1. );
        vec3 cy = vec3( .06, .80, .80 );
        vec3 col = vec3( .0015, .006, .009 ) + vec3( .0, .012, .018 ) * exp( - dot( p, p ) * 1.4 );
        vec2 g = abs( fract( p * 9. ) - .5 ); float px = fwidth( p.x ) * 9.;
        col += cy * .035 * smoothstep( px * 1.5, 0., min( .5 - g.x, .5 - g.y ) );
        for ( int i = 0; i < 6; i ++ ) { float r = .42 + float( i ) * .20; col += cy * .055 * ring( p, vec2( r * 1.15, r * .82 ), .0, .001 ); }
        vec2 r1 = vec2( 1.12, .20 ), r2 = vec2( .86, .43 ), r3 = vec2( .60, .52 );
        col += cy * .95 * ring( p, r1, -.10, .0035 ) + cy * .5 * ring( p, r2, .16, .0025 ) + cy * .35 * ring( p, r3, -.3, .002 );
        col += cy * .30 * ln( p.y, .0012 ) * step( .34, abs( p.x ) ) + cy * .18 * ln( p.x, .0012 );
        for ( int i = 0; i < 6; i ++ ) {
          float f = float( i ); vec2 r = i < 2 ? r1 : i < 4 ? r2 : r3; float ro = i < 2 ? -.10 : i < 4 ? .16 : -.3;
          vec2 q = on( r, - ro, uTime * ( .03 + .011 * f ) + f * 2.2 ); float d = length( p - q );
          col += cy * ( 1.8 * smoothstep( .014, .008, d ) + .8 * smoothstep( .004, .0, abs( d - .022 ) ) + .10 * exp( - d * 40. ) );
        }
        vec2 w = vec2( .86, .19 ); float dw = length( p - w ), pu = .5 + .5 * sin( uTime * 2.2 );
        vec3 am = vec3( 1., .45, .07 );
        col += am * ( 2.6 * smoothstep( .018, .010, dw ) + 1.4 * smoothstep( .004, 0., abs( dw - .034 ) ) + .9 * smoothstep( .003, 0., abs( dw - .05 - .02 * pu ) ) + .35 * exp( - dw * 22. ) );
        col += am * .8 * ln( dot( p - w, normalize( vec2( .06, 1. ) ) ), .0015 ) * step( p.x, w.x ) * step( .36, p.x );
        float R = .34, d = length( p );
        float z = sqrt( max( R * R - d * d, 0. ) ) / R;
        if ( d < R ) {
          vec3 n = vec3( p / R, z ); float ti = .22; n.xy = mat2( cos( ti ), -sin( ti ), sin( ti ), cos( ti ) ) * n.xy;
          float lo = atan( n.x, n.z ) + uTime * .05 - 1.35, la = asin( clamp( n.y, -1., 1. ) );
          vec2 e = vec2( lo / 6.2831853 + .5, la / 3.14159265 + .5 );
          vec2 gx = dFdx( e ), gy = dFdy( e ); gx.x -= floor( gx.x + .5 ); gy.x -= floor( gy.x + .5 );
          vec3 t = textureGrad( tEarth, e, clamp( gx, -.02, .02 ), clamp( gy, -.02, .02 ) ).rgb * vec3( .95, 1.2, 1.15 );
          float cl = textureGrad( tClouds, e + vec2( uTime * .0004, 0. ), clamp( gx, -.02, .02 ), clamp( gy, -.02, .02 ) ).r;
          t = mix( t * 1.5 + vec3( .0, .02, .07 ), vec3( .85, .93, 1. ), cl * .75 );
          float li = .30 + .85 * max( dot( vec3( p / R, z ), normalize( vec3( -.35, .4, .85 ) ) ), 0. );
          vec3 pl = t * li + vec3( .05, .35, 1. ) * pow( 1. - z, 2.6 ) * 1.6;
          col = mix( col, pl, smoothstep( 0., fwidth( d ) * 1.5, R - d ) );
        } 
        float o = max( d - R, 0. ); col += step( R, d ) * vec3( .06, .42, 1. ) * ( 1.9 * exp( - o / .010 ) + .30 * exp( - o / .06 ) );
        if ( uContent > .5 ) col = texture2D( tContent, vec2( uv.x, uv.y ) ).rgb * 1.15;
        vec2 q = abs( uv - .5 ) * 2.; col *= 1. - .25 * pow( max( q.x, q.y ), 6. );
        gl_FragColor = vec4( col * 1.05, 1. );
      }`,
  })
  return m
}

// Overlay on the bow window. Invisible until content is set.
export function frontMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { tContent: { value: null }, uOpacity: { value: 0 } },
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1. ); }',
    fragmentShader: `varying vec2 vUv; uniform sampler2D tContent; uniform float uOpacity;
      void main() { vec4 c = texture2D( tContent, vUv ); gl_FragColor = vec4( c.rgb * 1.2, c.a * uOpacity ); }`,
  })
}

export function coreMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { uTime: shared.uTime }, side: THREE.DoubleSide,
    vertexShader: 'varying vec3 vP; varying vec3 vN; varying vec3 vV; void main() { vec4 w = modelMatrix * vec4( position, 1. ); vP = w.xyz; vN = normalize( mat3( modelMatrix ) * normal ); vV = cameraPosition - w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: /* glsl */`
      varying vec3 vP, vN, vV; uniform float uTime;
      float h( vec2 p ) { return fract( sin( dot( p, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ); }
      float n( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3. - 2. * f ); return mix( mix( h( i ), h( i + vec2( 1, 0 ) ), f.x ), mix( h( i + vec2( 0, 1 ) ), h( i + 1. ), f.x ), f.y ); }
      void main() {
        vec3 o = vec3( vP.x + 5.6, vP.y, vP.z - 34.3 ), d = - normalize( vV );
        float f = clamp( abs( dot( normalize( vN ), - d ) ), 0., 1. );
        vec3 deep = vec3( .006, .115, .088 ), teal = vec3( .025, .92, .70 ), hot = vec3( .42, 1.30, 1.12 );
        vec3 col = deep * ( .35 + .5 * f );
        // nested shells of plasma: follow the ray through the glass so they shift against each other
        float px = length( fwidth( vP ) ), A = max( dot( d.xz, d.xz ), 1e-4 ), B = dot( o.xz, d.xz );
        for ( int i = 0; i < 4; i ++ ) {
          float R = .97 - .21 * float( i ), D = B * B - A * ( dot( o.xz, o.xz ) - R * R );
          if ( D < 0. ) continue;
          for ( int s = 0; s < 2; s ++ ) {
            vec3 p = o + d * ( - B + ( s == 0 ? - 1. : 1. ) * sqrt( max( D, 0. ) ) ) / A;
            float a = atan( p.x, p.z ) / 6.28318, k = a * ( 46. - 8. * float( i ) ), id = floor( k ) + 31. * float( i ), x = fract( k ) - .5;
            float w = px * ( 46. - 8. * float( i ) ) / ( 6.28318 * R );
            float sp = 1.1 + 1.6 * h( vec2( id, 3. ) ), br = h( vec2( id, 9. ) );
            float run = n( vec2( id * 7.3, p.y * 2.2 - uTime * sp ) ), fine = n( vec2( id * 3.7, p.y * 15. - uTime * sp * 3. ) );
            float line = smoothstep( .20 + w, .05, abs( x ) ) * ( .15 + br * br * 1.5 );
            float ring = pow( clamp( .5 + .5 * cos( p.y * 6.28318 * ( 2.1 + .55 * float( i ) ) + float( i ) * 1.7 ), 1e-3, 1. ), 46. );
            float wq = ( fract( p.y * .16 - uTime * .11 + float( i ) * .21 ) - .5 ) / .035, wave = exp( - wq * wq );
            float fade = ( s == 0 ? 1. : .5 ) * ( 1. - .12 * float( i ) );
            col += fade * ( teal * line * ( .04 + 1.35 * run * run * run + .55 * fine * run ) + teal * ring * .20 + mix( teal, hot, .5 ) * wave * ( .25 + .5 * run ) );
          }
        }
        // the beam on the axis, seen at its closest approach to the ray
        float miss = abs( o.x * d.z - o.z * d.x ) / sqrt( A );
        float flick = .8 + .35 * n( vec2( 4., vP.y * 2.6 - uTime * 4. ) );
        col += ( hot * 3.0 * exp( - miss * miss / .003 ) + teal * 1.5 * exp( - miss / .16 ) + teal * .10 * exp( - miss / .5 ) ) * flick;
        // glass: a lit edge and two soft vertical highlights
        col += teal * .35 * pow( max( 1. - f, 1e-4 ), 2.5 );
        float ga = atan( o.x, o.z ); col += vec3( .9, .8, .62 ) * .16 * pow( clamp( .5 + .5 * cos( ga * 6. + .8 ), 1e-3, 1. ), 60. );
        gl_FragColor = vec4( clamp( col, 0., 12. ), 1. );
      }`,
  })
}

export function forcefieldMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { uTime: shared.uTime }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1. ); }',
    fragmentShader: `varying vec2 vUv; uniform float uTime;
      void main() {
        float w = pow( .5 + .5 * sin( vUv.y * 60. + sin( vUv.x * 13. + uTime * .6 ) * 2. - uTime * 1.3 ), 14. );
        gl_FragColor = vec4( vec3( .08, .32, 1. ) * ( .005 + .010 * w ), 1. ); }`,
  })
}

// Glowing air around the reactor: brightness follows how close the line of sight passes the axis.
export function hazeMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { uTime: shared.uTime }, transparent: true, depthWrite: false, side: THREE.BackSide, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec3 vP; void main() { vec4 w = modelMatrix * vec4( position, 1. ); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: `varying vec3 vP; uniform float uTime;
      void main() {
        vec3 d = normalize( vP - cameraPosition ); vec2 o = cameraPosition.xz - vec2( -5.6, 34.3 );
        float A = max( dot( d.xz, d.xz ), 1e-4 ), m = abs( o.x * d.z - o.y * d.x ) / sqrt( A );
        float y = cameraPosition.y - d.y * dot( o, d.xz ) / A;
        float e = smoothstep( 3.2, .9, m ); e *= e;
        e *= smoothstep( -.2, 2.2, y ) * smoothstep( 9.6, 6.5, y );
        gl_FragColor = vec4( vec3( .012, .24, .19 ) * e * ( .9 + .1 * sin( uTime * 1.7 ) ), 1. ); }`,
  })
}
