// Runs a complete real assessment (fake microphone playing a supplied recording + a supplied drawing) in Chrome on desktop and phone-size
// viewports, then compares the percentage on the results page with the number the backend returned, and saves screenshots.
//   node score_demo_check.mjs <voice.mp3> <drawing.jpg> <out_dir> [base_url]
import { chromium } from 'playwright-core'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
const [audio, photo, out, base = 'http://127.0.0.1:7861'] = process.argv.slice(2)
fs.mkdirSync(out, { recursive: true })
const wav = path.join(out, 'mic.wav')
execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 'lavfi', '-t', '5.27', '-i', 'anullsrc=r=44100:cl=mono', '-i', audio, '-filter_complex', '[0:a][1:a]concat=n=2:v=0:a=1', '-c:a', 'pcm_s16le', wav])
const VIEWS = { desktop: { viewport: { width: 1366, height: 860 } }, mobile: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } }
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-audio-capture=${wav}`] })
let failed = 0
for (const [name, v] of Object.entries(VIEWS)) {
  const ctx = await browser.newContext({ ...v, permissions: ['microphone'] })
  const page = await ctx.newPage()
  let data = null
  page.on('response', async (r) => { if (r.url().endsWith('/api/analyze') && r.request().method() === 'POST') data = await r.json().catch(() => null) })
  await page.goto(base + '/assessment')
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: 'Continue to voice assessment' }).click()
  await page.getByRole('button', { name: 'Prepare microphone' }).click()
  await page.getByRole('button', { name: 'Begin recording' }).click()
  await page.getByRole('button', { name: 'Record again' }).waitFor({ timeout: 40000 })
  await page.getByRole('button', { name: 'Continue' }).click()
  await page.locator('input[type=file]').nth(1).setInputFiles(photo)
  await page.getByAltText('Preview of your drawing').waitFor({ timeout: 90000 })
  for (const l of ['I used plain white paper.', 'I used a blue colored pencil or blue crayon.', 'My entire drawing is clearly visible.']) await page.getByLabel(l).check()
  await page.getByRole('button', { name: 'Use this drawing' }).click()
  await page.getByRole('button', { name: 'Analyze my submission' }).click()
  await page.getByRole('button', { name: 'See your result' }).click({ timeout: 120000 })
  await page.getByTestId('fused-score').waitFor()
  await page.waitForTimeout(600)
  const raw = data.fused.scores.parkinson_associated
  const shown = (await page.getByTestId('fused-score').textContent()).trim()
  const expected = (raw * 100).toFixed(2) + '%'
  const label = (await page.getByTestId('score-block').locator('.label').textContent()).trim()
  const cls = (await page.locator('#step-heading').textContent()).trim()
  const box = await page.getByTestId('fused-score').boundingBox()
  const ok = shown === expected && box.x >= 0 && box.x + box.width <= v.viewport.width && await page.getByTestId('fused-score').isVisible()
  if (!ok) failed++
  console.log(`${name}: backend fused.scores.parkinson_associated=${raw} (comparison_class=${data.fused.scores.comparison_class}); label="${label}"; shown="${shown}"; expected="${expected}"; class="${cls}"; visible=${ok ? 'yes' : 'NO'}`)
  await page.screenshot({ path: path.join(out, `result-${name}.png`) })
  await ctx.close()
}
await browser.close()
process.exit(failed ? 1 : 0)
