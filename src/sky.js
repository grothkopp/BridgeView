// Everything outside the windows, drawn analytically on one dome:
// stars, dust lane, a spiral galaxy and the planet with clouds and air glow.
import * as THREE from 'three'

// The strip of planet below the ship, painted once at start-up: R,G,B ground colour with
// water in alpha, and a second sheet with cloud density (R), relief (G) and shadow (B).
const PAINT = /* glsl */`
  varying vec2 vQ; uniform float uPass; uniform vec2 uL;
  float hh( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * .1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z ); }
  float vn( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * f * ( f * ( f * 6. - 15. ) + 10. );
    return mix( mix( hh( i ), hh( i + vec2( 1, 0 ) ), f.x ), mix( hh( i + vec2( 0, 1 ) ), hh( i + 1. ), f.x ), f.y ); }
  const mat2 M = mat2( 1.62, 1.18, -1.18, 1.62 );
  float fb( vec2 p, int n, float g ) { float s = 0., a = .5, t = 0.; for ( int i = 0; i < 11; i ++ ) { if ( i >= n ) break; s += a * vn( p ); t += a; p = M * p + 13.7; a *= g; } return s / t; }
  float height( vec2 q ) {
    vec2 w = vec2( fb( q * 2.1 + 3.1, 6, .52 ), fb( q * 2.1 + 17.3, 6, .52 ) ) - .5;
    return fb( q * 1.75 + w * .7 + vec2( 5.3, 1.9 ), 11, .56 );
  }
  vec2 swirl( vec2 q, vec2 c, float r, float k ) { vec2 d = q - c; float a = k * exp( - dot( d, d ) / ( r * r ) ); return c + mat2( cos( a ), sin( a ), - sin( a ), cos( a ) ) * d; }
  float cloud( vec2 q ) {
    q = swirl( q, vec2( .42, .60 ), .20, 2.6 ); q = swirl( q, vec2( -.35, .40 ), .16, -2.2 ); q = swirl( q, vec2( .02, .82 ), .12, 2.0 );
    vec2 w = vec2( fb( q * 5. + 8.2, 7, .55 ), fb( q * 5. + 31.7, 7, .55 ) ) - .5;
    float big = fb( q * vec2( 2.6, 3.8 ) + w * .55 + 4.4, 9, .56 );
    float puff = fb( q * vec2( 34., 46. ) + w * 5., 9, .66 );
    float cover = smoothstep( .44, .62, fb( q * 2.7 + 51.3, 5, .5 ) );
    float wisp = fb( q * vec2( 14., 40. ) + w * 9. + 3., 8, .60 );
    float field = smoothstep( .545, .715, big * .46 + puff * .32 + wisp * .22 + ( cover - .5 ) * .13 );
    float pop = smoothstep( .60, .74, fb( q * 85. + w * 6., 6, .6 ) ) * smoothstep( .47, .58, big ) * .8;
    return max( field, pop );
  }
  void main() {
    vec2 q = vQ;
    if ( uPass < .5 ) {
      float e = .0012, h = height( q ), hx = height( q + vec2( e, 0. ) ), hy = height( q + vec2( 0., e ) );
      float sea = .572, land = smoothstep( sea - .0015, sea + .0015, h );
      float up = clamp( ( h - sea ) / .16, 0., 1. ), wet = fb( q * 4.1 + 77., 7, .55 );
      vec3 g = mix( vec3( .150, .115, .055 ), vec3( .030, .068, .018 ), smoothstep( .40, .56, wet ) );
      g = mix( g, vec3( .135, .105, .070 ), smoothstep( .35, .8, up ) ); g = mix( g, vec3( .75 ), smoothstep( .80, .96, up + .3 * ( wet - .5 ) ) );
      g *= .75 + .5 * fb( q * 90., 5, .6 );
      g *= clamp( 1. - dot( vec2( hx - h, hy - h ) / e, uL ) * .16, .35, 1.9 );
      float dep = clamp( ( sea - h ) / .055, 0., 1. );
      vec3 w = mix( vec3( .006, .085, .135 ), vec3( .0012, .0170, .080 ), pow( dep, .45 ) );
      w *= .85 + .3 * fb( q * 7. + 9., 6, .55 );
      gl_FragColor = vec4( sqrt( mix( w, g, land ) ), 1. - land );
    } else {
      float e = .0022, c = cloud( q );
      float s1 = cloud( q + uL * e ), s2 = cloud( q + uL * e * 3. ), s3 = cloud( q + uL * .012 );
      gl_FragColor = vec4( c, clamp( .5 + ( c - s1 ) * .55 + ( c - s2 ) * .45, 0., 1. ), s3, 1. );
    }
  }`

function paintPlanet(renderer, size, L) {
  const mat = new THREE.ShaderMaterial({ uniforms: { uPass: { value: 0 }, uL: { value: L } }, depthTest: false, depthWrite: false,
    vertexShader: 'varying vec2 vQ; void main() { vQ = position.xy * 1.25; gl_Position = vec4( position.xy, 0., 1. ); }', fragmentShader: PAINT })
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat), cam = new THREE.Camera(), old = renderer.getRenderTarget()
  quad.frustumCulled = false
  const r = [0, 1].map((k) => {
    const rt = new THREE.WebGLRenderTarget(size, size, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, anisotropy: 16, depthBuffer: false })
    mat.uniforms.uPass.value = k
    renderer.setRenderTarget(rt); renderer.render(quad, cam)
    return rt.texture
  })
  renderer.setRenderTarget(old); mat.dispose(); quad.geometry.dispose()
  return r
}

const HANGAR_YAW = Math.PI * 1.03

export function makeSky(renderer, size = 4096) {
  const tl = new THREE.TextureLoader()
  const load = (f, srgb) => {
    const t = tl.load(`./tex/${f}`)
    t.wrapS = THREE.RepeatWrapping; t.anisotropy = 8
    if (srgb) t.colorSpace = THREE.SRGBColorSpace
    return t
  }
  const dir = (az, el) => new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el))
  const D = Math.PI / 180
  // fit the limb through three directions read off the bridge panorama
  const p = [[-22, 3.5], [0, 11.5], [24, 14.5]].map(([a, e]) => dir(a * D, e * D))
  const M = new THREE.Matrix3().set(...p[0].toArray(), ...p[1].toArray(), ...p[2].toArray()).invert()
  const c = new THREE.Vector3(1, 1, 1).applyMatrix3(M)
  const cosR = 1 / c.length(); c.normalize()
  if (cosR < 0) c.negate()
  const rho = Math.acos(Math.min(1, Math.abs(cosR)))
  const R = Math.sin(rho)
  // place the sun so that its glint sits right of centre in the main window
  const g = dir(20 * D, 8.5 * D)
  const b = g.dot(c), t = b - Math.sqrt(Math.max(0, b * b - 1 + R * R))
  const n = g.clone().multiplyScalar(t).sub(c).normalize()
  const sun = g.clone().addScaledVector(n, -2 * g.dot(n)).normalize()
  const earth = load('earth.webp', true), clouds = load('clouds.webp')
  // frame of the visible cap: t1 to starboard, t2 towards the limb ahead
  const cap = Math.sqrt(1 - R * R) * 1.0, up = c.clone().negate()
  const t1 = new THREE.Vector3(1, 0, 0).addScaledVector(up, -up.x).normalize(), t2 = new THREE.Vector3().crossVectors(up, t1)
  if (t2.z > 0) t2.negate()
  const L = new THREE.Vector2(sun.dot(t1), sun.dot(t2)).normalize()
  const [tGround, tCloud] = paintPlanet(renderer, size, L)
  const uniforms = {
    tGround: { value: tGround }, tCloud: { value: tCloud }, uT1: { value: t1.divideScalar(cap) }, uT2: { value: t2.divideScalar(cap) }, uGlint: { value: g },
    uC: { value: c }, uR: { value: R }, uSun: { value: sun }, uTime: { value: 0 }, uYaw: { value: 0 }, uOut: { value: 0 }, uLamp: { value: new THREE.Vector3(0, 1, 0) }, uTilt: { value: new THREE.Matrix3() },
    uGal: { value: dir(78 * D, 33 * D) }, uPl: { value: dir(-86 * D, 3.2 * D) },
  }
  const mat = new THREE.ShaderMaterial({
    uniforms, side: THREE.BackSide, depthWrite: false,
    vertexShader: /* glsl */`
      varying vec3 vD; uniform float uYaw; uniform mat3 uTilt;
      void main() {
        float c = cos( uYaw ), s = sin( uYaw );
        vD = vec3( c * position.x + s * position.z, position.y, c * position.z - s * position.x ); vD = uTilt * vD;
        vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1. );
        gl_Position = p.xyww;
        gl_Position.z = p.w * .999999;
      }`,
    fragmentShader: /* glsl */`
      varying vec3 vD;
      uniform vec3 uC, uSun, uGal, uPl, uLamp; uniform float uR, uTime, uOut; 
      uniform sampler2D tGround, tCloud; uniform vec3 uT1, uT2, uGlint;
      float h1( vec3 p ) { p = fract( p * .3183099 + .1 ); p *= 17.; return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) ); }
      vec3 h3( vec3 p ) { return vec3( h1( p ), h1( p + 19.7 ), h1( p + 41.3 ) ); }
      float ns( vec3 x ) {
        vec3 i = floor( x ), f = fract( x ); f = f * f * ( 3. - 2. * f );
        return mix( mix( mix( h1( i ), h1( i + vec3( 1, 0, 0 ) ), f.x ), mix( h1( i + vec3( 0, 1, 0 ) ), h1( i + vec3( 1, 1, 0 ) ), f.x ), f.y ),
          mix( mix( h1( i + vec3( 0, 0, 1 ) ), h1( i + vec3( 1, 0, 1 ) ), f.x ), mix( h1( i + vec3( 0, 1, 1 ) ), h1( i + vec3( 1 ) ), f.x ), f.y ), f.z );
      }
      float fbm( vec3 p ) { float s = 0., a = .5; for ( int i = 0; i < 5; i ++ ) { s += a * ns( p ); p = p * 2.07 + 7.1; a *= .5; } return s; }
      vec3 stars( vec3 d, float px ) {
        vec3 col = vec3( 0. );
        for ( int k = 0; k < 3; k ++ ) {
          float N = k == 0 ? 38. : k == 1 ? 90. : 170.;
          vec3 q = d * N, id = floor( q );
          vec3 r = h3( id + float( k ) * 71. );
          if ( r.x > ( k == 0 ? .22 : k == 1 ? .30 : .42 ) ) continue;
          vec3 s = normalize( id + .25 + .5 * h3( id + 5.5 ) );
          float a = length( d - s );
          float m = pow( r.y, k == 0 ? 9. : 6. );
          float w = px * ( .60 + .7 * m );
          float I = ( k == 0 ? .25 + 4. * m : k == 1 ? .12 + 1.3 * m : .06 + .5 * m );
          vec3 tint = mix( vec3( 1., .72, .45 ), vec3( .62, .78, 1. ), smoothstep( .1, .6, r.z ) );
          col += tint * I * exp( - a * a / ( w * w ) );
        }
        return col;
      }
      vec3 galaxy( vec3 d ) {
        float c = dot( d, uGal ); if ( c < .75 ) return vec3( 0. );
        vec3 u = normalize( cross( vec3( .35, 1., .1 ), uGal ) ), v = cross( uGal, u );
        vec2 q = vec2( dot( d, u ), dot( d, v ) ) / c;
        q = mat2( .80, .60, -.60, .80 ) * q; q.y *= 2.1;
        float r = length( q ) / .42, th = atan( q.y, q.x );
        if ( r > 1.7 ) return vec3( 0. );
        float w = fbm( vec3( q * 11., 3. ) ), f = fbm( vec3( q * 52., 9. ) ), g = fbm( vec3( q * 120., 5. ) );
        float ph = th * 2. + log( r + .035 ) * 5.0 + ( w - .5 ) * 2.6 + ( f - .5 ) * .9;
        float arm = pow( max( .5 + .5 * cos( ph ), 0. ), 2.2 );
        float lane = pow( max( .5 + .5 * cos( ph + 1.15 + ( f - .5 ) * 1.4 ), 0. ), 4. );
        float disk = exp( - r * 2.5 ) + .05 * exp( - r * 1.2 );
        disk *= smoothstep( 1.7, .9, r );
        float core = exp( - r * r * 90. ), bulge = exp( - r * 11. );
        vec3 warm = vec3( 1., .55, .24 ), cool = vec3( .40, .52, 1. );
        vec3 col = mix( warm, cool, smoothstep( .08, .55, r ) ) * disk * ( .16 + 1.7 * arm * ( .25 + 1.5 * f * f * 1.6 ) );
        col += vec3( 1., .22, .42 ) * arm * disk * pow( smoothstep( .52, .80, g ), 2. ) * 4. * smoothstep( .1, .3, r );
        col += vec3( .75, .86, 1. ) * arm * disk * pow( smoothstep( .60, .85, fbm( vec3( q * 210., 2. ) ) ), 2. ) * 7.;
        col *= 1. - .86 * lane * smoothstep( .04, .14, r ) * smoothstep( .30, .62, f + .15 );
        col += vec3( 1., .62, .30 ) * ( bulge * .9 + core * 2.6 );
        return col * 1.15;
      }
      // a ringed gas giant abeam to port, seen from the ready room and the mess
      vec4 ringed( vec3 d, float px ) {
        float b = dot( d, uPl ); if ( b < .93 ) return vec4( 0. );
        const float R = .112; vec3 N = normalize( vec3( .34, .90, .27 ) ), S = normalize( vec3( .52, .42, .74 ) );
        float q = length( cross( d, uPl ) ), body = clamp( .5 + ( R - q ) / px, 0., 1. );
        float t = b - sqrt( max( b * b - 1. + R * R, 0. ) );
        vec3 n = normalize( d * t - uPl ); float la = dot( n, N );
        float w = fbm( vec3( la * 9., n.xz * 2.2 ) ) - .5;
        float bd = .5 + .5 * sin( la * 21. + w * 5. ), fine = ns( vec3( la * 46. + w * 7., 1., 4. ) );
        vec3 c = mix( vec3( .46, .25, .12 ), vec3( .95, .74, .50 ), bd ); c = mix( c, vec3( .80, .50, .28 ), fine * .55 );
        float dl = dot( n, S ), tr = dot( uPl, N ) / dot( d, N );
        c *= smoothstep( -.10, .55, dl ) * 1.05 + .006;
        c += vec3( .9, .55, .28 ) * .35 * pow( 1. - max( dot( n, - d ), 0. ), 3. ) * smoothstep( -.1, .5, dl );
        vec3 h = n * R; float sh = - dot( h, N ) / dot( S, N ); float rs = length( h + S * sh ) / R;       // ring shadow on the globe
        if ( sh > 0. ) c *= 1. - .6 * smoothstep( 1.25, 1.35, rs ) * smoothstep( 2.3, 2.2, rs );
        vec4 o = vec4( c * body, body );
        vec3 p = d * tr - uPl; float r = length( p ) / R;
        float den = smoothstep( 1.28, 1.36, r ) * smoothstep( 2.35, 2.28, r ) * ( .35 + .65 * ns( vec3( r * 34., 2., 7. ) ) ) * ( .55 + .45 * ns( vec3( r * 90., 5., 1. ) ) );
        den *= 1. - .93 * smoothstep( .035, .012, abs( r - 1.93 ) );
        float ax = dot( p, S ); float off = length( p - S * ax );
        float lit = ax < 0. ? smoothstep( R * .96, R * 1.04, off ) : 1.;
        vec4 g = vec4( mix( vec3( .85, .66, .46 ), vec3( .70, .66, .62 ), smoothstep( 1.4, 2.2, r ) ) * ( .02 + .85 * lit ) * den, den * .85 );
        bool front = tr < t || body < .5;
        return front ? g + o * ( 1. - g.a ) : o + g * ( 1. - o.a );
      }
      void main() {
        vec3 d = normalize( vD );
        float px = max( length( fwidth( d ) ) * .62, 4e-4 );
        float b = dot( d, uC ), disc = b * b - 1. + uR * uR;
        float h = sqrt( max( 0., 1. - b * b ) );
        float cR = sqrt( 1. - uR * uR );
        float ang = ( b > 0. ? asin( min( h, 1. ) ) : 3.14159265 - asin( min( h, 1. ) ) ) - asin( uR );      // radians above the limb
        float edge = clamp( .5 - ang / max( fwidth( ang ), 1e-5 ), 0., 1. );
        vec3 col = vec3( 0. );
        if ( edge < 1. ) {
          vec3 bn = normalize( vec3( .45, .52, .72 ) );
          float band = exp( - pow( dot( d, bn ) * 3.2, 2. ) );
          float neb = fbm( d * 5.5 );
          col = vec3( .0012, .0018, .0038 ) + band * neb * neb * vec3( .035, .035, .055 );
          col += stars( d, px ) * ( .8 + band ) + galaxy( d );
          vec4 rg = ringed( d, px * 1.6 ); col = col * ( 1. - rg.a ) + rg.rgb;
          float lit = .35 + .65 * smoothstep( -.3, .5, dot( normalize( d * cR - uC ), uSun ) );
          float a = max( ang, 0. );
          col += lit * ( vec3( .10, .42, 1. ) * 3.4 * exp( - a / .0042 ) + vec3( .03, .16, .75 ) * .34 * exp( - a / .022 ) );
        }
        if ( edge > 0. ) {
          float t = b - sqrt( max( disc, 0. ) );
          vec3 n = normalize( d * t - uC );
          vec2 q = vec2( dot( n, uT1 ), dot( n, uT2 ) ) * .4 + .5, dr = vec2( uTime * 8e-6, 0. );
          vec4 gr = texture2D( tGround, q + dr ); vec3 cd = texture2D( tCloud, q + dr * 1.7 ).rgb;
          vec3 land = gr.rgb * gr.rgb; float water = gr.a, cl = cd.r;
          float nl = dot( n, uSun ), day = smoothstep( -.06, .35, nl );
          float mu = max( dot( n, - d ), 0. );
          float ga = acos( clamp( dot( d, uGlint ), -1., 1. ) );
          float gl = exp( - ga * ga / .0030 ) + .05 * exp( - ga * ga / .020 );
          vec3 s = land * day * ( 1. - .62 * cd.b * ( 1. - cl ) ) * 1.7;
          s += vec3( 1., .62, .27 ) * gl * ( .05 + .95 * water ) * 1.0 * ( 1. - .5 * cd.b );
          vec3 cc = mix( vec3( .46, .60, .90 ), vec3( 1., .96, .90 ), smoothstep( .15, .8, cd.g ) ) * ( .30 + 1.05 * cd.g );
          cc = cc * ( .35 + .65 * day ) * .95 + vec3( 1., .58, .24 ) * gl * ( .25 + 1.1 * cd.g );
          s = mix( s, cc, smoothstep( .02, .85, cl ) * .95 );
          float hz = pow( 1. - mu, 7. );
          s = mix( s, vec3( .025, .17, .66 ) * ( .25 + .9 * day ), clamp( hz * .62, 0., .8 ) );
          s = mix( s, vec3( .085, .15, .25 ) * ( .15 + day ) + mix( vec3( dot( s, vec3( .3, .5, .2 ) ) ), s, .6 ) * .5, uOut * ( .42 + .35 * hz ) );         // more air between: seen from outside the ground is further off
          s += vec3( .16, .52, 1. ) * 1.7 * pow( 1. - mu, 34. ) * ( .3 + day );
          col = mix( col, s, edge );
        }
        if ( uOut > 0. ) {   // the sun itself, only seen from outside
          float q = max( dot( d, uLamp ), 0. );
          col += uOut * ( 1. - edge ) * ( vec3( 1., .80, .52 ) * ( 60. * smoothstep( .99988, .99994, q ) + 1.6 * pow( q, 2600. ) ) + vec3( 1., .52, .22 ) * ( .30 * pow( q, 90. ) + .075 * pow( q, 9. ) ) );
        }
        gl_FragColor = vec4( col, 1. );
      }`,
  })
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 48), mat)
  mesh.frustumCulled = false
  mesh.renderOrder = 10
  return {
    mesh, earth, clouds, sun, uniforms,
    // the shuttle bay looks out on the planet too: the sky is turned for that room only
    // outside the planet lies straight below, so that its limb runs all the way round the ship
    out(on, lamp) {
      uniforms.uOut.value = on ? 1 : 0; uniforms.uTilt.value.identity()
      if (!on) return
      uniforms.uYaw.value = 0
      const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), c), m = new THREE.Matrix4().makeRotationFromQuaternion(q)
      const turn = new THREE.Matrix4().makeRotationY(2.2)
      uniforms.uTilt.value.setFromMatrix4(m.multiply(turn)); uniforms.uLamp.value.copy(lamp).applyMatrix3(uniforms.uTilt.value)
    },
    face(room) { uniforms.uYaw.value = room === 'hangar' ? HANGAR_YAW : 0 },
    update(time) {
      uniforms.uTime.value = time
    },
  }
}
