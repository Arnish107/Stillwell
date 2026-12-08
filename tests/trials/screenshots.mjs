// Final presentation screenshots (2x resolution). Synthetic microphone + synthetic drawing only.
//   node screenshots.mjs <fixtures_dir> <out_dir> <base_url>
import { chromium } from 'playwright-core'
import fs from 'node:fs'
const [dir, out, BASE] = process.argv.slice(2)
fs.mkdirSync(out, { recursive: true })
const exe = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const ARGS = ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-audio-capture=${dir}\\mic.wav`]
const BANNER = 'DEMONSTRATION: synthetic test voice and computer-generated drawing. Not a real person. Not a medical result.'
const stamp = (page) => page.evaluate((t) => {
  const d = document.createElement('div'); d.textContent = t
  d.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:99999;background:#111;color:#fff;font:600 14px/1.3 system-ui;padding:8px 12px;text-align:center'
  document.body.appendChild(d)
}, BANNER)
const settle = (p, ms = 1200) => p.waitForTimeout(ms)

async function session(ctxOpts, prefix, mobile) {
  const b = await chromium.launch({ executablePath: exe, args: ARGS })
  const c = await b.newContext({ ...ctxOpts, permissions: ['microphone'] }); const p = await c.newPage()
  const shot = async (n, full = true, demo = false) => { await settle(p); if (demo) await stamp(p); await p.screenshot({ path: `${out}/${prefix}${n}.png`, fullPage: full }) }
  await p.goto(BASE + '/'); await shot('01-homepage', mobile)
  await p.goto(BASE + '/assessment'); await shot('02-assessment-intro')
  await p.getByRole('checkbox').check(); await p.getByRole('button', { name: 'Continue to voice assessment' }).click()
  await p.getByRole('button', { name: 'Prepare microphone' }).waitFor(); await shot('03-microphone-preparation')
  await p.getByRole('button', { name: 'Prepare microphone' }).click(); await p.getByRole('button', { name: 'Begin recording' }).waitFor()
  await p.getByRole('button', { name: 'Begin recording' }).click(); await p.waitForTimeout(900); await shot('04-countdown', false)
  await p.getByText('Keep saying').waitFor(); await p.waitForTimeout(5200); await shot('05-active-recording', false)
  await p.getByRole('button', { name: 'Record again' }).waitFor({ timeout: 15000 }); await shot('06-recording-complete-playback', false)
  await p.getByRole('button', { name: 'Continue' }).click(); await p.getByRole('heading', { name: 'Hand movement assessment' }).waitFor()
  await shot('07-drawing-instructions')
  await p.locator('input[type=file]').nth(1).setInputFiles(`${dir}\\${mobile ? 'phone_photo_large.jpg' : 'drawing_blue_on_white.png'}`)
  await p.getByAltText('Preview of your drawing').waitFor({ timeout: 60000 })
  for (const l of ['I used plain white paper.', 'I used a blue colored pencil or blue crayon.', 'My entire drawing is clearly visible.']) await p.getByLabel(l).check()
  await shot('08-upload-and-preview', true, true)
  await p.getByRole('button', { name: 'Use this drawing' }).click(); await p.getByRole('heading', { name: 'Review' }).waitFor()
  await p.getByRole('button', { name: 'Analyze my submission' }).click(); await p.getByRole('button', { name: 'See your results' }).waitFor({ timeout: 120000 })
  await p.getByRole('button', { name: 'See your results' }).click(); await p.getByRole('heading', { name: 'Your results' }).waitFor()
  await settle(p, 2500); await shot('09-results-DEMONSTRATION', true, true)
  if (!mobile) {
    await p.goto(BASE + '/resources'); await shot('10-educational-resources')
    await p.goto(BASE + '/research'); await shot('11-research-and-limitations')
  }
  await b.close()
}
await session({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2 }, 'desktop-', false)
await session({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true }, 'mobile-emulated-', true)
console.log('done')
