// Everything outside the windows, drawn analytically on one dome:
// stars, dust lane, a spiral galaxy and the planet with clouds and air glow.
import * as THREE from 'three'

export function makeSky() {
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
  const p = [[-20, 4.5], [0, 10.5], [24, 14.5]].map(([a, e]) => dir(a * D, e * D))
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
  const earth = load('earth.webp', true)
  const uniforms = {
    uC: { value: c }, uR: { value: R }, uSun: { value: sun }, uTime: { value: 0 },
    tEarth: { value: earth }, tClouds: { value: load('clouds.webp') }, tWater: { value: load('water.webp') },
    uRot: { value: new THREE.Matrix3() }, uGal: { value: dir(78 * D, 33 * D) },
  }
  const mat = new THREE.ShaderMaterial({
    uniforms, side: THREE.BackSide, depthWrite: false,
    vertexShader: /* glsl */`
      varying vec3 vD;
      void main() {
        vD = position;
        vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1. );
        gl_Position = p.xyww;
        gl_Position.z = p.w * .999999;
      }`,
    fragmentShader: /* glsl */`
      varying vec3 vD;
      uniform vec3 uC, uSun, uGal; uniform float uR, uTime; uniform mat3 uRot;
      uniform sampler2D tEarth, tClouds, tWater;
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
        q = mat2( .82, .57, -.57, .82 ) * q; q.y *= 1.75;
        float r = length( q ) / .36, th = atan( q.y, q.x );
        if ( r > 1.6 ) return vec3( 0. );
        float w = fbm( vec3( q * 13., 3. ) ), f = fbm( vec3( q * 44., 9. ) );
        float ph = th * 2. + log( r + .03 ) * 5.4 + ( w - .5 ) * 2.4;
        float arm = pow( max( .5 + .5 * cos( ph ), 0. ), 2.4 );
        float dust = smoothstep( .35, .75, fbm( vec3( q * 24., 21. ) ) * ( .6 + .6 * pow( max( .5 + .5 * cos( ph + .9 ), 0. ), 3. ) ) );
        float disk = exp( - r * 3.0 ) * 1.0 + .02 * exp( - r * 1.4 );
        vec3 col = mix( vec3( .42, .60, 1. ), vec3( .95, .75, .62 ), exp( - r * 3.6 ) ) * disk * ( .16 + 2.2 * arm * ( .3 + 1.3 * f ) ) * ( 1. - .75 * dust );
        col += vec3( 1., .35, .45 ) * pow( f, 5. ) * arm * disk * 5.;
        col += vec3( 1., .80, .55 ) * ( 1.5 * exp( - r * r * 260. ) + .55 * exp( - r * 11. ) );
        return col * 1.25 * smoothstep( 1.5, .7, r );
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
          float lit = .35 + .65 * smoothstep( -.3, .5, dot( normalize( d * cR - uC ), uSun ) );
          float a = max( ang, 0. );
          col += lit * ( vec3( .10, .42, 1. ) * 3.4 * exp( - a / .0060 ) + vec3( .03, .16, .75 ) * .42 * exp( - a / .030 ) );
        }
        if ( edge > 0. ) {
          float t = b - sqrt( max( disc, 0. ) );
          vec3 n = normalize( d * t - uC );
          vec3 m = uRot * n;
          vec2 uv = vec2( atan( m.x, m.z ) / 6.2831853 + .5, asin( clamp( m.y, -1., 1. ) ) / 3.14159265 + .5 );
          vec2 gx = dFdx( uv ), gy = dFdy( uv ); gx.x -= floor( gx.x + .5 ); gy.x -= floor( gy.x + .5 );
          gx = clamp( gx, -.01, .01 ); gy = clamp( gy, -.01, .01 );
          vec3 land = textureGrad( tEarth, uv, gx, gy ).rgb;
          float water = textureGrad( tWater, uv, gx, gy ).r;
          float dn = fbm( m * 90. ), dn2 = fbm( m * 310. );
          vec2 cuv = uv + vec2( uTime * 2e-5 + .11, 0. ) + ( vec2( dn, dn2 ) - .5 ) * .0045;
          float cl = textureGrad( tClouds, cuv, gx, gy ).r;
          vec3 ls = uRot * uSun;
          float sh = textureGrad( tClouds, cuv + vec2( ls.x, ls.y ) * .0028, gx, gy ).r;
          cl = smoothstep( .14, .80, cl * ( .35 + 1.25 * dn2 ) );
          float nl = dot( n, uSun ), day = smoothstep( -.06, .35, nl );
          float mu = max( dot( n, - d ), 0. );
          vec3 sea = mix( vec3( .003, .018, .075 ), vec3( .010, .050, .16 ), dn * .8 );
          land = land * vec3( .85, 1.15, .80 ) * ( .65 + .7 * dn );
          vec3 s = mix( land, sea + land * .35, smoothstep( .3, .7, water ) );
          vec3 hv = normalize( uSun - d );
          float gl = pow( max( dot( n, hv ), 0. ), 420. ) * 1.5 + pow( max( dot( n, hv ), 0. ), 45. ) * .5;
          gl *= water * smoothstep( .25, .75, dn2 * .7 + dn * .5 ) * 1.4;
          s = s * day * ( 1. - .55 * sh ) * 1.5 + vec3( 1., .62, .28 ) * gl * day * ( 1. - cl );
          vec3 cc = mix( vec3( .55, .68, .95 ), vec3( 1., .97, .92 ), smoothstep( .1, .7, nl ) ) * ( .55 + .65 * dn2 ) * ( 1. - .35 * sh );
          cc += vec3( 1., .62, .30 ) * pow( max( dot( n, hv ), 0. ), 60. ) * .9;
          s = mix( s, cc * day * 1.15, cl * .92 );
          float hz = pow( 1. - mu, 5.5 );
          s = mix( s, vec3( .02, .16, .72 ) * ( .25 + .9 * day ), clamp( hz * .9, 0., .92 ) );
          s += vec3( .16, .55, 1. ) * 2.2 * pow( 1. - mu, 26. ) * ( .3 + day );
          col = mix( col, s, edge );
        }
        gl_FragColor = vec4( col, 1. );
      }`,
  })
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 48), mat)
  mesh.frustumCulled = false
  mesh.renderOrder = 10
  const q = new THREE.Quaternion(), m4 = new THREE.Matrix4()
  // turn a pleasing region (Atlantic, Europe, Africa) towards the bow windows
  const front = dir(8 * D, 2 * D), fb = front.dot(c), ft = fb - Math.sqrt(Math.max(0, fb * fb - 1 + R * R))
  const nf = front.clone().multiplyScalar(ft).sub(c).normalize()
  const lon = -28 * D, lat = 40 * D
  const target = new THREE.Vector3(Math.sin(lon) * Math.cos(lat), Math.sin(lat), Math.cos(lon) * Math.cos(lat))
  const base = new THREE.Quaternion().setFromUnitVectors(nf, target)
  return {
    mesh, earth, sun, uniforms,
    update(time) {
      uniforms.uTime.value = time
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), time * 0.00045).multiply(base)
      uniforms.uRot.value.setFromMatrix4(m4.makeRotationFromQuaternion(q))
    },
  }
}
