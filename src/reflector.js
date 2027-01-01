// Mirrored view of the floor plane the captain stands on, blurred the way a honed floor does it.
// The blur happens here in fixed steps, not per floor pixel: that keeps it calm in motion.
import * as THREE from 'three'
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js'
import { shared } from './materials.js'

export const BLACK = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1)
BLACK.needsUpdate = true

const H = 384, WIDER = 1.1                     // lines of the blurred copies; margin of the mirrored view around the screen
const target = (o) => new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType, depthBuffer: false, ...o })
const blurMat = () => new THREE.ShaderMaterial({
  uniforms: { t: { value: null }, uStep: { value: new THREE.Vector2() }, uSigma: { value: 1 }, uLod: { value: 0 } },
  depthTest: false, depthWrite: false, blending: THREE.NoBlending,
  vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0., 1. ); }',
  fragmentShader: /* glsl */`
    varying vec2 vUv; uniform sampler2D t; uniform vec2 uStep; uniform float uSigma, uLod;
    void main() {
      vec3 a = vec3( 0. ); float s = 0.;
      for ( int i = -12; i <= 12; i ++ ) {
        float x = float( i ), w = exp( - .5 * x * x / ( uSigma * uSigma ) );
        a += min( textureLod( t, vUv + uStep * x, uLod ).rgb, vec3( 14. ) ) * w; s += w;
      }
      gl_FragColor = vec4( a / s, 1. );
    }`,
})

export class FloorMirror {
  constructor() {
    this.rt = new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType, minFilter: THREE.LinearMipmapLinearFilter, generateMipmaps: true, samples: 4 })
    this.cam = new THREE.PerspectiveCamera()
    this.scale = 0.5
    this.tmp = target(); this.soft = target(); this.wide = target()
    this.quad = new FullScreenQuad(blurMat())
  }
  setSize(w, h) {
    this.rt.setSize(Math.max(2, w * this.scale | 0), Math.max(2, h * this.scale | 0))
    const W = Math.max(2, Math.round(H * w / h))
    for (const t of [this.tmp, this.soft, this.wide]) t.setSize(W, H)
  }
  // gaussian with a spread of sh across and sv down, in lines of the copies
  blur(renderer, from, to, sh, sv, lod = 0) {
    const U = this.quad.material.uniforms, W = to.width
    for (const [a, b, s, x, y, l] of [[from, this.tmp, sh, 1 / W, 0, lod], [this.tmp, to, sv, 0, 1 / H, 0]]) {
      const k = Math.max(1, s / 4.5)            // wide spreads step over lines, bilinear fills in
      U.t.value = a.texture; U.uSigma.value = s / k; U.uStep.value.set(x * k, y * k); U.uLod.value = l
      renderer.setRenderTarget(b); this.quad.render(renderer)
    }
  }
  render(renderer, scene, camera, y, strength = 1) {
    const c = this.cam
    // mirror about the plane by flipping world y in the view matrix
    const S = new THREE.Matrix4().set(1, 0, 0, 0, 0, -1, 0, 2 * y, 0, 0, 1, 0, 0, 0, 0, 1)
    c.projectionMatrix.copy(camera.projectionMatrix)
    c.projectionMatrix.elements[0] /= WIDER; c.projectionMatrix.elements[5] /= WIDER
    // negate x as well: keeps triangle winding, undone when sampling
    const F = new THREE.Matrix4().makeScale(-1, 1, 1)
    c.matrixAutoUpdate = false
    c.matrixWorldInverse.copy(F).multiply(camera.matrixWorldInverse).multiply(S)
    c.matrixWorld.copy(c.matrixWorldInverse).invert()
    c.matrix.copy(c.matrixWorld)
    c.matrixWorldAutoUpdate = false
    c.layers.mask = 1
    // oblique near plane: clip everything under the floor
    const pl = new THREE.Plane(new THREE.Vector3(0, 1, 0), -(y + 0.004)).applyMatrix4(c.matrixWorldInverse)
    const q = new THREE.Vector4(), P = c.projectionMatrix, e = P.elements
    const cp = new THREE.Vector4(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant)
    q.set((Math.sign(cp.x) + e[8]) / e[0], (Math.sign(cp.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14])
    cp.multiplyScalar(2 / cp.dot(q))
    // the sampling matrix must use the undistorted projection
    const U = shared.uReflMat.value
    U.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse)
    e[2] = cp.x; e[6] = cp.y; e[10] = cp.z + 1; e[14] = cp.w
    c.projectionMatrixInverse.copy(P).invert()
    shared.uReflY.value = y
    shared.uNear.value = .012
    shared.uReflOn.value = 0; shared.uRefl.value = shared.uRefl2.value = BLACK
    const old = renderer.getRenderTarget()
    renderer.setRenderTarget(this.rt)
    renderer.clear()
    renderer.render(scene, c)
    this.blur(renderer, this.rt, this.soft, 2.2, 5.5, Math.max(0, Math.log2(this.rt.height / H)))
    this.blur(renderer, this.soft, this.wide, 4, 11)
    renderer.setRenderTarget(old)
    shared.uNear.value = 0
    shared.uReflOn.value = strength; shared.uRefl.value = this.soft.texture; shared.uRefl2.value = this.wide.texture
  }
}
