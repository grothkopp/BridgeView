// Half-resolution mirrored view of the floor plane the captain stands on.
import * as THREE from 'three'
import { shared } from './materials.js'

export const BLACK = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1)
BLACK.needsUpdate = true

export class FloorMirror {
  constructor() {
    this.rt = new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType, minFilter: THREE.LinearMipmapLinearFilter, generateMipmaps: true, samples: matchMedia('(pointer: coarse)').matches ? 0 : 4 })
    this.cam = new THREE.PerspectiveCamera()
    this.scale = 0.5
    shared.uRefl.value = this.rt.texture
  }
  setSize(w, h) { this.rt.setSize(Math.max(2, w * this.scale | 0), Math.max(2, h * this.scale | 0)) }
  render(renderer, scene, camera, y) {
    const c = this.cam
    // mirror about the plane by flipping world y in the view matrix
    const S = new THREE.Matrix4().set(1, 0, 0, 0, 0, -1, 0, 2 * y, 0, 0, 1, 0, 0, 0, 0, 1)
    c.projectionMatrix.copy(camera.projectionMatrix)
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
    U.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(camera.projectionMatrix).multiply(c.matrixWorldInverse)
    e[2] = cp.x; e[6] = cp.y; e[10] = cp.z + 1; e[14] = cp.w
    c.projectionMatrixInverse.copy(P).invert()
    shared.uReflY.value = y
    shared.uNear.value = .012
    shared.uReflOn.value = 0; shared.uRefl.value = BLACK
    const old = renderer.getRenderTarget()
    renderer.setRenderTarget(this.rt)
    renderer.clear()
    renderer.render(scene, c)
    renderer.setRenderTarget(old)
    shared.uNear.value = 0
    shared.uReflOn.value = 1; shared.uRefl.value = this.rt.texture
  }
}
