// Synthesised ship ambience: hull hum, air handling, doors and footsteps.
export class Sound {
  start() {
    if (this.ctx) return
    const C = window.AudioContext || window.webkitAudioContext
    if (!C) return
    const c = (this.ctx = new C())
    this.out = c.createGain(); this.out.gain.value = 0; this.out.connect(c.destination)
    this.out.gain.linearRampToValueAtTime(0.5, c.currentTime + 4)
    const n = c.sampleRate * 4, b = c.createBuffer(1, n, c.sampleRate), d = b.getChannelData(0)
    let l = 0
    for (let i = 0; i < n; i++) { l = (l + 0.02 * (Math.random() * 2 - 1)) / 1.02; d[i] = l * 3.2 }
    for (let i = 0; i < 8000; i++) d[i] = d[i] * (i / 8000) + d[n - 8000 + i] * (1 - i / 8000)
    this.noise = b
    const src = c.createBufferSource(); src.buffer = b; src.loop = true; src.loopEnd = (n - 8000) / c.sampleRate
    const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 210
    const g = c.createGain(); g.gain.value = 0.34; src.connect(lp).connect(g).connect(this.out); src.start()
    for (const [f, v] of [[48, 0.045], [72.3, 0.022], [96.4, 0.012], [193, 0.0035]]) {
      const o = c.createOscillator(), a = c.createGain(), m = c.createOscillator(), mg = c.createGain()
      o.frequency.value = f; a.gain.value = v; m.frequency.value = 0.07 + f / 2000; mg.gain.value = v * 0.35
      m.connect(mg).connect(a.gain); o.connect(a).connect(this.out); o.start(); m.start()
    }
  }
  burst(f0, f1, dur, vol, q = 1, type = 'bandpass') {
    const c = this.ctx; if (!c) return
    const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(), t = c.currentTime
    s.buffer = this.noise; f.type = type; f.Q.value = q
    f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + dur)
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + dur * 0.18); g.gain.exponentialRampToValueAtTime(0.0001, t + dur)
    s.connect(f).connect(g).connect(this.out); s.start(t, Math.random() * 3, dur + 0.05)
  }
  door(open) { this.burst(open ? 420 : 1500, open ? 1700 : 380, 0.5, 1.5, 1.4) }
  lift(t) { this.burst(70, 190, t, 1.6, 1.1, 'lowpass'); this.burst(300, 520, t, 0.35, 5) }
  step(speed) { this.burst(900, 180, 0.09, 0.55 + Math.min(0.5, speed * 0.1), 0.8); this.burst(90, 55, 0.11, 0.9, 1, 'lowpass') }
  toggle() { if (!this.ctx) { this.start(); return true } const on = this.ctx.state !== 'suspended'; on ? this.ctx.suspend() : this.ctx.resume(); return !on }
}
