// Deck plan: room outlines in ship metres (x starboard, y towards the bow).
export const CX = 4.15
const arc = (cx, cy, r, a0, a1, n = 48) => Array.from({ length: n + 1 }, (_, i) => {
  const a = ((a0 + ((a1 - a0) * i) / n) * Math.PI) / 180
  return [cx + r * Math.sin(a), cy + r * Math.cos(a)]
})
export const ROOMS = {
  bridge: { title: 'Brücke', en: 'Bridge', spawn: [0, -6.15, 0], poly: [...arc(0, 0, 5.4, -74, 74), [5.8, -1.6], [5.85, -6.4], [5.1, -7.15], [-5.1, -7.15], [-5.85, -6.4], [-5.8, -1.6]] },
  corridor: { title: 'Hauptgang', en: 'Main corridor', spawn: [CX, -8.8, 180], poly: [[2.8, -7.4], [5.5, -7.4], [5.5, -48], [2.8, -48]] },
  ready: { title: 'Bereitschaftsraum', split: ['Bereitschafts-', 'raum'], en: 'Ready room', spawn: [-2.6, -8.7, 200], poly: [[-7.7, -7.75], [0.3, -7.75], [0.4, -13.9], [-7.6, -14], [-8.6, -13], [-8.6, -8.7]] },
  mess: { title: 'Messe', en: 'Mess', spawn: [1.5, -19.2, 265], poly: [[-7.8, -15.6], [2.35, -15.6], [2.35, -23.6], [-7.8, -23.6], [-9.2, -22.2], [-9.2, -17]] },
  deck: { title: 'Aussichtsdeck', split: ['Aussichtsdeck', '(oben, mit Lift)'], en: 'Observation deck', spawn: [9.5, -22.4, 78], poly: arc(14, -22.4, 5.9, 0, 360) },
  engine: { title: 'Maschinenraum', en: 'Engineering', spawn: [0.8, -34.3, 270], poly: arc(-5.6, -34.3, 7.4, 0, 360) },
  airlock: { title: 'Andockschleuse', split: ['Andock-', 'schleuse'], en: 'Docking airlock', spawn: [6.7, -37.7, 90], poly: [[5.92, -35.8], [11.5, -35.8], [11.5, -39.6], [5.92, -39.6]] },
  hangar: { title: 'Shuttlehangar', en: 'Shuttle hangar', spawn: [CX, -49.6, 200], poly: [[-12.5, -48.4], [12.5, -48.4], [12.5, -72], [-12.5, -72]] },
}
export const VESTIBULES = [[[2.38, -33.05], [1.7, -33.05], [1.7, -35.55], [2.38, -35.55]], [[5.92, -21.1], [8.5, -21.1], [8.5, -23.7], [5.92, -23.7]]]

export function inside(p, poly) {
  let r = false
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [ax, ay] = poly[i], [bx, by] = poly[j]
    if (ay > p[1] !== by > p[1] && p[0] < ((bx - ax) * (p[1] - ay)) / (by - ay) + ax) r = !r
  }
  return r
}

// which compartment is the point in (vestibules count to their room)
export function zoneOf(x, y) {
  if (y > -7.42) return 'bridge'
  if (y > -14.3 && x < 1.4) return 'ready'
  if (y < -48.2) return 'hangar'
  if (x > 2.6 && x < 5.68) return 'corridor'
  if (x >= 5.68) return y > -30 ? 'deck' : 'airlock'
  return y > -25 ? 'mess' : 'engine'
}

// outline of the hull seen from above, starboard half from the bow to the stern
const OUT = [[0, 13], [4.5, 12], [7.6, 9.4], [9.4, 5.5], [10.2, 0], [10.9, -6], [12.2, -14], [13.8, -22], [14.9, -30], [16.2, -40], [17.6, -45], [20, -50], [24, -56.5], [31, -65.5], [34, -69], [34, -79]]
const HULL = (t) => { const k = t * (OUT.length - 1), i = Math.min(OUT.length - 2, k | 0), f = k - i; return [0, 1].map((j) => OUT[i][j] + (OUT[i + 1][j] - OUT[i][j]) * f) }

// Draws the plan with the bow up. Returns the transform for hit tests.
export function drawPlan(c, w, h, { pos, yaw, hover, zone, labels = true } = {}) {
  const x0 = -18, x1 = 20.5, y0 = -75, y1 = 14
  const land = w > h
  // bow to the left on wide screens, up on tall ones
  const s = land ? Math.min(w / (y1 - y0), h / (x1 - x0)) : Math.min(w / (x1 - x0), h / (y1 - y0))
  const mx = w / 2, my = h / 2, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2
  const f = land ? ([x, y]) => [mx - (y - cy) * s, my - (x - cx) * s] : ([x, y]) => [mx + (x - cx) * s, my - (y - cy) * s]
  const inv = land ? (px, py) => [cx - (py - my) / s, cy - (px - mx) / s] : (px, py) => [cx + (px - mx) / s, cy - (py - my) / s]
  const path = (p) => { c.beginPath(); p.forEach((q, i) => c[i ? 'lineTo' : 'moveTo'](...f(q))); c.closePath() }
  c.clearRect(0, 0, w, h)
  // hull
  const hull = []
  for (let i = 0; i <= 80; i++) hull.push(HULL(i / 80))
  const port = hull.map(([x, y]) => [-x, y]).reverse()
  c.lineJoin = 'round'
  c.save(); c.beginPath(); c.rect(0, 0, w, h); c.clip(); path([...hull, ...port]); c.fillStyle = 'rgba(20,34,38,.55)'; c.fill(); c.strokeStyle = 'rgba(214,176,120,.65)'; c.lineWidth = 1.6; c.stroke(); c.restore()
  c.setLineDash([5, 6]); c.strokeStyle = 'rgba(90,220,210,.18)'; c.lineWidth = 1; c.beginPath(); c.moveTo(...f([0, 12])); c.lineTo(...f([0, -75])); c.stroke(); c.setLineDash([])
  for (const v of VESTIBULES) { path(v); c.fillStyle = 'rgba(70,200,190,.12)'; c.fill() }
  for (const [k, r] of Object.entries(ROOMS)) {
    path(r.poly)
    c.fillStyle = k === zone ? 'rgba(255,186,92,.24)' : k === hover ? 'rgba(90,235,225,.26)' : 'rgba(70,200,190,.12)'; c.fill()
    c.strokeStyle = k === zone ? 'rgba(255,196,110,.95)' : 'rgba(110,235,225,.8)'; c.lineWidth = 1.6; c.stroke()
  }
  // furniture hints
  c.strokeStyle = 'rgba(110,235,225,.45)'; c.lineWidth = 1.1
  const L = (p, close) => { c.beginPath(); p.forEach((q, i) => c[i ? 'lineTo' : 'moveTo'](...f(q))); if (close) c.closePath(); c.stroke() }
  L(arc(0, 0, 4.1, -64, 64)); L(arc(0, 0, 4.1, 74, 122)); L(arc(0, 0, 4.1, -122, -74)); L(arc(0, 0, 0.45, 0, 360)); L([[-2.4, -7], [2.4, -7]])
  L(arc(-4.3, -14.6, 3.35, -34, 34)); L([[-3.6, -17.35], [1, -17.35], [1, -16.65], [-3.6, -16.65]], 1); L(arc(-6, -19.6, 2.7, -28, -152)); L(arc(14, -22.4, 1.6, 0, 360))
  L(arc(-5.6, -34.3, 1.5, 0, 360)); L(arc(-5.6, -34.3, 4, 0, 360))
  const t = (24 * Math.PI) / 180, sh = [[-4.4, -0.8], [-3.4, -1.9], [0.8, -1.7], [2.8, -1.4], [4.9, 0], [2.8, 1.4], [0.8, 1.7], [-3.4, 1.9], [-4.4, 0.8]]
  L(sh.map(([a, b]) => [-1 + a * Math.cos(t) - b * Math.sin(t), -60.6 + a * Math.sin(t) + b * Math.cos(t)]), 1)
  if (labels) {
    const fs = Math.max(10, Math.min(15, s * 1.25))
    c.textAlign = 'center'; c.textBaseline = 'middle'
    const at = land ? { bridge: [2.4, -4.3], corridor: [CX, -28.5], ready: [-6.6, -10.7], mess: [-5.2, -19.6], deck: [17.2, -22.4], engine: [-10, -34.3], airlock: [8.7, -37.7], hangar: [6, -68.6] } : { bridge: [0, -4.6], corridor: [CX, -28.5], ready: [-3.9, -9.6], mess: [-3, -20.2], deck: [14, -26.3], engine: [-5.6, -39.6], airlock: [8.7, -37.7], hangar: [2, -68] }
    for (const [k, r] of Object.entries(ROOMS)) {
      const [x, y] = f(at[k])
      c.save(); c.translate(x, y); if (k === 'corridor' && !land) c.rotate(-Math.PI / 2)
      c.font = `600 ${fs}px ui-sans-serif, system-ui, sans-serif`
      c.lineWidth = 4; c.strokeStyle = 'rgba(6,12,14,.8)'; c.fillStyle = k === zone ? '#ffd9a0' : '#d8fffb'
      const ls = r.split && (k !== 'ready' || land) ? r.split : [r.title]
      ls.forEach((t, i) => { const v = (i - (ls.length - 1) / 2) * fs * 1.2; c.strokeText(t, 0, v); c.fillText(t, 0, v) }); c.restore()
    }
    c.font = `500 ${fs * 0.85}px ui-sans-serif, system-ui, sans-serif`; c.fillStyle = 'rgba(214,176,120,.9)'
    c.fillText('Bug', ...f([0, land ? 10.2 : 9.2])); c.fillText('Heck', ...f([0, land ? -73.6 : -73.6]))
  }
  if (pos) {
    const [x, y] = f(pos)
    c.save(); c.translate(x, y); c.rotate(land ? yaw - Math.PI / 2 : yaw)
    c.fillStyle = '#ffb347'; c.shadowColor = '#ffb347'; c.shadowBlur = 14; c.beginPath(); c.moveTo(0, -9); c.lineTo(6.5, 7); c.lineTo(0, 3.5); c.lineTo(-6.5, 7); c.closePath(); c.fill(); c.restore()
  }
  return { inv }
}
