// Walks through the ship in an installed Chrome and checks where the captain ends up.
// usage: npm run dev, then: npm run playtest [-- url]
import { chromium } from 'playwright-core'
const url = process.argv[2] ?? 'http://localhost:5199/'
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } })
const errors = []
page.on('pageerror', (e) => errors.push(e.message))
page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
let failed = 0
const check = (name, ok, info = '') => { if (!ok) failed++; console.log(ok ? 'ok  ' : 'FAIL', name, info) }
await page.goto(url)
await page.waitForFunction('window.warm', null, { timeout: 60000 })
await page.click('#go')
const state = () => page.evaluate(() => { const p = window.bridge.player; return { x: p.x, y: p.y, z: p.z, room: document.querySelector('#place b').textContent } })
const walk = async (x, y, deg, ms) => {
  await page.evaluate((a) => window.bridge.player.place(...a), [x, y, deg])
  await page.waitForTimeout(800)                 // doors open
  await page.keyboard.down('KeyW'); await page.waitForTimeout(ms); await page.keyboard.up('KeyW')
  return state()
}
let s = await walk(0, -5.6, 0, 1300)
check('steps up to the bridge platform', s.z > 0.3, `z ${s.z.toFixed(2)}`)
s = await walk(5, -5.5, 90, 1500)
check('stops at the bridge wall', s.x < 5.85, `x ${s.x.toFixed(2)}`)
await page.evaluate(() => window.bridge.player.place(0, -1.1, 0))
await page.waitForTimeout(200); await page.keyboard.press('KeyE'); await page.waitForTimeout(3500)
check('sits in the chair facing the bow', await page.evaluate(() => { const p = window.bridge.player; return p.sitting && Math.cos(p.yaw) > 0.98 }))
await page.keyboard.press('KeyE')
for (const [room, ...way] of [['Bereitschaftsraum', -4.15, -5.6, 180, 2200], ['Messe', 4.15, -19, 270, 2400], ['Aussichtsdeck', 4.15, -22.4, 90, 2600],
  ['Maschinenraum', 4.15, -34.3, 270, 2800], ['Andockschleuse', 4.15, -37.7, 90, 2400], ['Shuttlehangar', 4.15, -46.5, 180, 2600], ['Hauptgang', 4.15, -5.6, 180, 2200]]) {
  s = await walk(...way); check(`walks into ${room}`, s.room === room, `${s.x.toFixed(1)} ${s.y.toFixed(1)}`)
}
s = await walk(4.15, -22.4, 90, 1700)
check('the lift waits with its upper door shut', s.x < 8.4, `x ${s.x.toFixed(2)}`)
await page.waitForTimeout(3600)
await page.keyboard.down('KeyW'); await page.waitForTimeout(1900); await page.keyboard.up('KeyW'); await page.waitForTimeout(700)
s = await state()
check('rides up and steps out on the observation deck', s.x > 9.3, `x ${s.x.toFixed(2)}`)
await page.keyboard.press('KeyV'); await page.waitForTimeout(900)
check('shows the ship from outside', await page.evaluate(() => window.bridge.orbit.on && window.bridge.hull.nodes.wing.visible && document.body.classList.contains('out')))
await page.mouse.move(600, 300); await page.mouse.down(); await page.mouse.move(760, 330, { steps: 6 }); await page.mouse.up()
await page.mouse.wheel(0, -400); await page.waitForTimeout(500)
check('zooms in', await page.evaluate(() => window.bridge.orbit.dist < 0.95))
await page.keyboard.press('KeyV'); await page.waitForTimeout(400)
const back = await state()
check('returns on board to the same spot', Math.abs(back.x - s.x) < 0.1 && await page.evaluate(() => !window.bridge.orbit.on))
await page.keyboard.press('KeyM')
check('opens the deck plan', await page.isVisible('#plan'))
await page.keyboard.press('KeyM')
check('no errors in the console', !errors.length, errors.slice(0, 3).join(' | '))
await browser.close()
process.exit(failed ? 1 : 0)
