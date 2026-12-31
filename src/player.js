// Walking, looking, collision, sitting, and the visible body of the captain.
import * as THREE from 'three'

const R = 0.27, EYE = 1.68

export class Player {
  constructor(ship, dom) {
    this.ship = ship; this.dom = dom
    this.x = 0; this.y = -5.6; this.z = 0          // ship plan coordinates
    this.yaw = 0; this.pitch = -0.02                // yaw: 0 = bow, clockwise positive
    this.v = new THREE.Vector2(); this.phase = 0; this.amp = 0; this.seat = 0; this.sitting = false
    this.bodyYaw = 0; this.keys = new Set(); this.move = { x: 0, y: 0 }; this.enabled = false
    this.stepCb = null; this.bind()
  }
  bind() {
    addEventListener('keydown', (e) => { if (this.enabled) { this.keys.add(e.code); if (/^(Arrow|Space)/.test(e.code)) e.preventDefault() } })
    addEventListener('keyup', (e) => this.keys.delete(e.code))
    addEventListener('blur', () => this.keys.clear())
    const look = (dx, dy, k) => { this.yaw += dx * k; this.pitch = Math.max(-1.45, Math.min(1.35, this.pitch - dy * k)) }
    this.look = look
    let drag = null, stick = null
    const ui = document.getElementById('stick')
    this.dom.addEventListener('pointerdown', (e) => {
      if (!this.enabled) return
      if (e.pointerType === 'mouse') { if (!document.pointerLockElement) this.lock(); drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; return }
      this.dom.setPointerCapture(e.pointerId)
      if (e.clientX < innerWidth * 0.42 && !stick) { stick = { id: e.pointerId, x: e.clientX, y: e.clientY }; ui.hidden = false; ui.style.left = e.clientX + 'px'; ui.style.top = e.clientY + 'px' }
      else if (!drag) drag = { id: e.pointerId, x: e.clientX, y: e.clientY }
    })
    addEventListener('pointermove', (e) => {
      if (!this.enabled) return
      if (document.pointerLockElement) { look(e.movementX, e.movementY, 0.0021); return }
      if (stick?.id === e.pointerId) {
        let dx = (e.clientX - stick.x) / 52, dy = (e.clientY - stick.y) / 52; const l = Math.hypot(dx, dy); if (l > 1) { dx /= l; dy /= l }
        this.move.x = dx; this.move.y = -dy; ui.firstElementChild.style.transform = `translate(${dx * 42}px,${dy * 42}px)`
      } else if (drag?.id === e.pointerId) { look(e.clientX - drag.x, e.clientY - drag.y, e.pointerType === 'mouse' ? 0.004 : 0.0052); drag.x = e.clientX; drag.y = e.clientY }
    })
    const up = (e) => { if (stick?.id === e.pointerId) { stick = null; this.move.x = this.move.y = 0; ui.hidden = true; ui.firstElementChild.style.transform = '' } if (drag?.id === e.pointerId) drag = null }
    addEventListener('pointerup', up); addEventListener('pointercancel', up)
  }
  lock() { try { const p = this.dom.requestPointerLock?.(); p?.catch?.(() => {}) } catch { /* dragging still works */ } }
  place(x, y, deg) { this.x = x; this.y = y; this.yaw = this.bodyYaw = (deg * Math.PI) / 180; this.pitch = -0.02; this.sitting = false; this.seat = 0; this.v.set(0, 0); this.z = this.ship.floor(x, y) }

  collide() {
    const w = this.ship.walls(this.x, this.y)
    for (let it = 0; it < 4; it++) {
      let hit = false
      for (const [ax, ay, bx, by] of w.segs) {
        const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy || 1e-9
        const t = Math.max(0, Math.min(1, ((this.x - ax) * dx + (this.y - ay) * dy) / l2))
        const px = this.x - ax - dx * t, py = this.y - ay - dy * t, d = Math.hypot(px, py)
        if (d < R && d > 1e-6) { this.x += (px / d) * (R - d); this.y += (py / d) * (R - d); hit = true }
      }
      for (const [cx, cy, r] of w.discs) {
        const px = this.x - cx, py = this.y - cy, d = Math.hypot(px, py), m = r + R
        if (d < m && d > 1e-6) { this.x += (px / d) * (m - d); this.y += (py / d) * (m - d); hit = true }
      }
      if (!hit) break
    }
  }
  update(dt) {
    const k = this.keys, on = this.enabled && !this.sitting
    let fx = this.move.x + (k.has('KeyD') ? 1 : 0) - (k.has('KeyA') ? 1 : 0)
    let fy = this.move.y + (k.has('KeyW') || k.has('ArrowUp') ? 1 : 0) - (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0)
    if (this.enabled) this.yaw += ((k.has('ArrowRight') ? 1 : 0) - (k.has('ArrowLeft') ? 1 : 0)) * dt * 1.8
    const l = Math.hypot(fx, fy); if (l > 1) { fx /= l; fy /= l }
    const sp = on ? (k.has('ShiftLeft') || k.has('ShiftRight') ? 4.4 : 2.05) : 0
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw)
    const e = 1 - Math.exp(-dt * 9)
    this.v.x += ((s * fy + c * fx) * sp - this.v.x) * e
    this.v.y += ((c * fy - s * fx) * sp - this.v.y) * e
    const speed0 = this.v.length()
    if (!this.sitting && speed0 > 1e-3) {
      const n = Math.max(1, Math.ceil((speed0 * dt) / 0.08)), ox = this.x, oy = this.y
      for (let i = 0; i < n; i++) { this.x += (this.v.x * dt) / n; this.y += (this.v.y * dt) / n; this.collide() }
      if (dt > 0) this.speed = Math.hypot(this.x - ox, this.y - oy) / dt
    } else this.speed = 0
    const fz = this.ship.floor(this.x, this.y)
    this.z += (fz - this.z) * (1 - Math.exp(-dt * 12))
    const a = Math.min(1, this.speed / 2)
    this.amp += (a - this.amp) * (1 - Math.exp(-dt * 7))
    const ph = this.phase; this.phase += dt * (this.speed * 2.55 + 0.0001)
    if (this.amp > 0.25 && Math.floor(ph / Math.PI) !== Math.floor(this.phase / Math.PI)) this.stepCb?.(this.speed)
    this.seat += ((this.sitting ? 1 : 0) - this.seat) * (1 - Math.exp(-dt * 4))
    // the body trails the head a little, the feet follow the walking direction
    let d = this.yaw - this.bodyYaw; d = Math.atan2(Math.sin(d), Math.cos(d))
    this.bodyYaw += d * (1 - Math.exp(-dt * (this.sitting ? 2.5 : Math.abs(d) > 0.7 || this.speed > 0.2 ? 9 : 2)))
    if (Math.abs(d) > 1.0 && !this.sitting) this.bodyYaw += d - Math.sign(d) * 1.0
  }
  camera(cam) {
    const bob = Math.sin(this.phase * 2) * 0.014 * this.amp, sway = Math.cos(this.phase) * 0.009 * this.amp
    const eye = EYE - this.seat * 0.36, fwd = Math.max(0, -this.pitch) * 0.10
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw)
    cam.position.set(this.x + s * fwd + c * sway, this.z + eye + bob, -(this.y + c * fwd - s * sway))
    cam.rotation.set(this.pitch, -this.yaw, -sway * 0.12, 'YXZ')
  }
  animate(body) {
    if (!body) return
    const s = Math.sin(this.bodyYaw), c = Math.cos(this.bodyYaw), back = 0.02 + Math.max(0, -this.pitch) * 0.02
    const g = body.root, q = this.seat, a = this.amp * (1 - q), p = this.phase
    g.position.set(this.x - s * back, this.z - q * 0.375, -(this.y - c * back)); g.rotation.y = -this.bodyYaw
    const br = Math.sin(performance.now() / 1700) * 0.004
    const N = body.nodes, set = (n, x, z = 0) => N[n] && N[n].rotation.set(x, 0, z)
    for (const [sd, o] of [['l', 0], ['r', Math.PI]]) {
      const w = Math.sin(p + o), lift = Math.max(0, Math.cos(p + o)), z = sd === 'l' ? -1 : 1
      set('thigh_' + sd, w * 0.46 * a + q * 1.48, z * q * 0.10)
      set('shin_' + sd, -(0.10 + lift * 0.85) * a - q * 1.42)
      set('foot_' + sd, (lift * 0.25 - w * 0.12) * a - q * 0.06)
      set('arm_' + sd, -w * 0.40 * a + 0.04 + q * 0.40, z * (0.035 + q * 0.16))
      set('fore_' + sd, 0.20 + Math.max(0, -w) * 0.32 * a + q * 0.95)
    }
    if (N.torso) { N.torso.rotation.set(-0.02 * a, Math.sin(p) * 0.045 * a, 0); N.torso.position.y = br }
  }
}
